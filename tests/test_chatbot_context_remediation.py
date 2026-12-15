import json
import os
from unittest.mock import Mock

import pytest

from test_chatbot_context import relation_result
from test_chatbot_context_live import observed
from test_chatbot_understanding import adapter
from vnbizgraph.chatbot.config import Settings
from vnbizgraph.chatbot.context_budget import BoundedContextManager
from vnbizgraph.chatbot.database import GraphConnection
from vnbizgraph.chatbot.orchestrator import GraphRAGOrchestrator
from vnbizgraph.chatbot.schema import SchemaManager


SMALL = "Mạng doanh nghiệp có đặc tính thế giới nhỏ không?"
SEQUENCE = [
    (SMALL, "network_metrics", "small_world"),
    ("Ai là tổng giám đốc của FPT hiện nay?", "direct_relationship", None),
    ("Đồ thị này có phải là một mạng small-world không?", "network_metrics", "small_world"),
    ("Khoảng cách trung bình giữa các nút trong mạng là bao nhiêu?", "network_metrics", "average_path_length"),
    ("Xếp hạng top 3 nút theo PageRank cao nhất.", "ranking", "pagerank"),
    ("Ai sáng lập công ty mẹ của VinFast?", "multi_hop", None),
    ("Phát hiện cộng đồng trên đồ thị doanh nhân.", "community", "community"),
    ("Phân rã k-core của mạng doanh nghiệp.", "network_core", "k_core"),
]


@pytest.mark.parametrize("question,intent,metric", [row for row in SEQUENCE if row[2]])
def test_metric_and_relation_draft_conflict(question, intent, metric):
    interpreter, _ = adapter(SchemaManager.load(), intent="direct_relationship", hops=None)
    parsed = interpreter.interpret(question)
    assert parsed.intent == intent and parsed.analytics == [metric] and parsed.hops is None
    assert not parsed.asks_existence and not parsed.clarification


@pytest.mark.parametrize("question,intent,names,hints", [
    ("Ai sáng lập công ty Thế Giới Nhỏ?", "direct_relationship", ["Thế Giới Nhỏ"], ["FOUNDED"]),
    ("Ai là chủ tịch của Cộng Đồng?", "direct_relationship", ["Cộng Đồng"], ["CHAIRPERSON_OF"]),
    ("Tìm đường nối ABC và “PageRank” trong mạng.", "path_search", ["ABC", "PageRank"], []),
    ("Dịch cụm từ small-world network sang tiếng Việt.", "out_of_scope", [], []),
])
def test_negative_controls(question, intent, names, hints):
    interpreter, _ = adapter(SchemaManager.load(), intent=intent, mentions=[{"text": n} for n in names],
                             hops=1 if hints else None, relationship_hints=hints)
    result = interpreter.interpret(question)
    assert result.intent == intent and not result.analytics


def test_native_failure_repacks_under_conservative_bound():
    r = relation_result(text="thành lập 東京 " * 150)
    tokenizer = Mock()
    tokenizer.count.side_effect = OSError("runner unloaded")
    result = BoundedContextManager(Settings(), tokenizer).prepare(r)
    assert result.messages() == BoundedContextManager(Settings()).prepare(r).messages()
    assert result.diagnostics.exact_input_tokens is None


live = pytest.mark.skipif(os.getenv("CHATBOT_LIVE_TESTS") != "1", reason="requires local Qwen and Neo4j")


@pytest.fixture(scope="module")
def app():
    settings = Settings.load().model_copy(update={"model_context_length": 4096})
    with GraphConnection(settings) as graph:
        yield GraphRAGOrchestrator(graph, settings)


@live
def test_live_mixed_analytics_stability(app):
    for q, intent, metric in SEQUENCE + [SEQUENCE[2], SEQUENCE[1], SEQUENCE[0]]:
        request = app.understanding.interpret(q)
        assert request.intent == intent and request.analytics == ([metric] if metric else []), (q, request)
        if metric:
            plan = app.planner.plan(request, q)
            assert app.compiler.execute(app.graph, plan).status == "deferred_analytics", (q, plan)


@live
@pytest.mark.parametrize("case,q", [
    ("BHD", "Những ai là nhà sáng lập của BHD?"),
    ("parent", "Những ai đã sáng lập công ty mẹ của Bách Hóa Xanh?"),
    ("connection", "Bách Hóa Xanh và Nguyễn Đức Tài có liên hệ gì với nhau trong đồ thị?"),
    ("current", "Hiện nay ai là tổng giám đốc của TNI King Coffee?"),
    ("count", "Hãy đếm số đường đi từ Bách Hóa Xanh tới Nguyễn Đức Tài trong tối đa 3 bước."),
])
def test_live_native_accounting_and_coverage(app, case, q):
    r = app.run(q)
    ctx, bundle = r.context, r.evidence
    d, doc = ctx.diagnostics, json.loads(ctx.text)
    measured = observed(ctx, app.settings)
    assert d.exact_input_tokens == measured == ctx.token_count
    assert measured + d.reserved_output_tokens + d.safety_margin + d.remaining_tokens == 4096
    resolve = doc.get("id_refs", {})
    def ids(values):
        return tuple(resolve.get(v, v) for v in values)
    assert len(d.retained_paths) + len(d.omitted_paths) == d.retrieved_paths == len(bundle.paths)
    for path, index in zip(doc.get("paths", []), d.retained_paths, strict=True):
        original = bundle.paths[index]
        assert ids(path["edges"]) == original.relationship_ids and ids(path["nodes"]) == original.node_ids
        assert path["temporal"] == original.temporal and path["graph_uncertain"] == original.graph_uncertain
        for eid in original.relationship_ids:
            e, = [e for e in bundle.edges if e.relationship_id == eid]
            assert ids([doc["edges"][eid]["source"], doc["edges"][eid]["target"]]) == (e.source_id, e.target_id)
            assert any(ids([c["edge"]]) == (eid,) and c["url"] for c in doc["citations"].values())
    if case == "count":
        assert doc["exact_count"]["value"] == r.retrieval.aggregation["count"] and doc["exact_count"]["unit"] == "path"
    elif case == "current":
        assert doc["paths"][0]["temporal"] == "uncertain" and d.supported_paths == 0
    else:
        assert d.retained_paths and d.supported_paths > 0
    if case in ("parent", "BHD"):
        expected = {p.node_ids[-1] for p in bundle.paths if p.temporal == "supported" and not p.graph_uncertain}
        kept = {bundle.paths[i].node_ids[-1] for i in d.retained_paths}
        assert set(d.omitted_answer_entity_ids) == expected - kept
        assert doc["list_coverage"] == dict(supported_entities=len(expected), omitted_entities=len(expected-kept))
    print(f"NATIVE {case} byte={d.packed_input_estimate} measured={measured} "
          f"retrieved/supported/kept/omitted={d.retrieved_paths}/{d.supported_paths}/{len(d.retained_paths)}/{len(d.omitted_paths)} "
          f"citations={d.packed_evidence_count}/{d.selected_evidence_count} ms={d.elapsed_ms:.2f}")
