"""Check the actual two-message Ollama envelope; discard the single diagnostic output token."""
import json
import os
import pytest
import requests

from vnbizgraph.chatbot.config import Settings
from vnbizgraph.chatbot.context_budget import BoundedContextManager
from vnbizgraph.chatbot.database import GraphConnection
from vnbizgraph.chatbot.orchestrator import GraphRAGOrchestrator


pytestmark = pytest.mark.skipif(os.getenv("CHATBOT_LIVE_TESTS") != "1", reason="requires Neo4j and Ollama")


@pytest.fixture(scope="module")
def app():
    settings = Settings.load()
    with GraphConnection(settings) as graph:
        app = GraphRAGOrchestrator(graph, settings)
        # Exercise the original byte-budget contract even on a host with the native tokenizer.
        app.context_manager = BoundedContextManager(settings)
        yield app


def observed(context, settings):
    response = requests.post(settings.ollama_base_url.rstrip("/") + "/api/chat", json={
        "model": settings.model_name, "messages": context.messages(), "stream": False,
        "options": {"num_ctx": settings.model_context_length, "num_predict": 1, "temperature": 0}},
        timeout=settings.model_timeout_seconds)
    response.raise_for_status()
    body = response.json()
    assert body["done"] and body["eval_count"] <= 1
    count = body["prompt_eval_count"]
    assert 0 < count <= context.token_count
    return count


@pytest.mark.parametrize("case,question", [
    ("direct", "Những ai là nhà sáng lập của BHD?"),
    ("multi", "Những ai đã sáng lập công ty mẹ của Bách Hóa Xanh?"),
    ("implicit", "Bách Hóa Xanh và Nguyễn Đức Tài có liên hệ gì với nhau trong đồ thị?"),
    ("current", "Hiện nay ai là tổng giám đốc của TNI King Coffee?"),
    ("path_count", "Hãy đếm số đường đi từ Bách Hóa Xanh tới Nguyễn Đức Tài trong tối đa 3 bước."),
])
def test_live_context(app, case, question):
    result = app.run(question)
    ctx = result.context
    d = ctx.diagnostics
    assert d.outcome != "insufficient_context_budget" and d.remaining_tokens >= 0
    assert ctx.messages() == app.context_manager.prepare(result).messages()
    doc = json.loads(ctx.text)
    assert doc["question"] == question and d.context_window == app.settings.model_context_length
    assert d.packed_input_estimate + d.remaining_tokens + d.safety_margin + d.reserved_output_tokens == d.context_window
    assert len(d.retained_paths) + len(d.omitted_paths) == len(result.evidence.paths)
    if case == "path_count":
        assert doc["exact_count"]["value"] == result.retrieval.aggregation["count"]
        assert doc["exact_count"]["unit"] == "path" and result.status == "success"
    else:
        assert result.evidence.paths
        assert doc.get("paths") or d.omitted_paths
    for path, index in zip(doc.get("paths", []), d.retained_paths, strict=True):
        original = result.evidence.paths[index]
        assert path["edges"] == list(original.relationship_ids) and path["nodes"] == list(original.node_ids)
        assert path["temporal"] == original.temporal and path["graph_uncertain"] == original.graph_uncertain
        for eid in path["edges"]:
            original_edge, = [e for e in result.evidence.edges if e.relationship_id == eid]
            assert doc["edges"][eid]["source"] == original_edge.source_id
            assert doc["edges"][eid]["target"] == original_edge.target_id
            assert any(c["edge"] == eid and c["url"] for c in doc["citations"].values())
    if case == "current":
        assert doc["graph_status"] == "insufficient_temporal_evidence" and doc["paths"][0]["temporal"] == "uncertain"
    runtime = None
    if case == "multi":
        small = app.context_manager.prepare(result, token_budget=4096).diagnostics
        assert small.retained_paths and small.omitted_paths and d.before_input_estimate > 4096
        assert len(d.retained_paths) >= len(small.retained_paths)
        runtime = observed(ctx, app.settings)
    if case == "path_count":
        # Exercise the full input allowance without modifying any original user constraint.
        extra = "Quy ước 🧑‍💻 Việt Nam / 日本語. "
        extra *= (d.remaining_tokens - 4) // len(extra.encode("utf-8"))
        near = app.context_manager.prepare(result, system_instructions=extra)
        assert 0 <= near.diagnostics.remaining_tokens < 100
        print(f"near_limit estimated={near.token_count} runtime={observed(near, app.settings)} "
              f"remaining={near.diagnostics.remaining_tokens}")
    print(f"{case} before={d.before_input_estimate} after={ctx.token_count} runtime={runtime} "
          f"catalogue/selected/packed={d.original_evidence_count}/{d.selected_evidence_count}/{d.packed_evidence_count} "
          f"kept/omitted={len(d.retained_paths)}/{len(d.omitted_paths)} coverage={d.coverage} ms={d.elapsed_ms:.2f}")
