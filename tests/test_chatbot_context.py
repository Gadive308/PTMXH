import json
from dataclasses import replace
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from test_chatbot_evidence import edge, embedded, record
from vnbizgraph.chatbot.config import Settings
from vnbizgraph.chatbot.context_budget import BoundedContextManager, estimate_input
from vnbizgraph.chatbot.cypher import Execution, Retrieval
from vnbizgraph.chatbot.evidence import GraphEvidenceManager
from vnbizgraph.chatbot.orchestrator import GraphRAGOrchestrator, GraphRAGResult
from vnbizgraph.chatbot.understanding import Temporal


def relation_result(hops=2, text="Ghi nhận trong bản sửa đổi.", uncertain=False):
    nodes = [dict(id=f"N{i}", name=f"Công ty {i}", labels=["Organization"]) for i in range(hops+1)]
    edges, rows = [], []
    for i in range(hops):
        e = edge(f"R{i}", nodes[i+1]["id"], nodes[i]["id"], f"E{i}")
        edges.append(e)
        rows.append(embedded(e, [record(f"E{i}", text=text, raw_excerpt=text)]))
    data = (Retrieval("insufficient_temporal_evidence", uncertain_paths=[dict(nodes=nodes, relationships=edges)])
            if uncertain else Retrieval("success", nodes=nodes, relationships=edges,
            paths=[dict(nodes=[n["id"] for n in nodes], relationships=[e["id"] for e in edges])]))
    request = SimpleNamespace(intent="multi_hop", temporal=Temporal(mode="current", phrase="hiện nay")
                              if uncertain else Temporal(mode="unspecified"))
    result = GraphRAGResult("Công ty nào? 越南 🏢", understanding=request,
                            plan=SimpleNamespace(template="typed_path", max_hops=hops, limit=100),
                            execution=Execution(data, None, 0, 0))
    g = Mock()
    g.relationship_evidence.return_value = rows
    result.evidence = GraphEvidenceManager(g).bundle(result)
    return result


def pack(result, **kwargs):
    return BoundedContextManager(Settings()).prepare(result, **kwargs)


def verify(context):
    d = context.diagnostics
    assert "estimated" in d.counting_method
    assert context.token_count == estimate_input(*(m["content"] for m in context.messages()))
    assert d.packed_input_estimate + d.reserved_output_tokens + d.safety_margin + d.remaining_tokens == d.context_window
    assert d.remaining_tokens >= 0
    doc = json.loads(context.text)
    assert doc["question"] and "statement" not in doc and "diagnostics" not in doc
    for path in doc.get("paths", []):
        for i, eid in enumerate(path["edges"]):
            e = doc["edges"][eid]
            assert {e["source"], e["target"]} == set(path["nodes"][i:i+2])
            assert any(c["edge"] == eid and c["url"] and c["locator"] for c in doc["citations"].values())
    return doc


def test_complete_path_preserves_directions_sources_and_names():
    result = relation_result()
    ctx = pack(result)
    doc = verify(ctx)
    assert ctx.diagnostics.outcome == "packed" and doc["paths"][0]["edges"] == ["R0", "R1"]
    assert doc["nodes"]["N2"]["name"] == "Công ty 2" and doc["edges"]["R1"]["source"] == "N2"
    assert doc["edges"]["R0"]["target"] == "N0" and set(ctx.evidence_ids) == {"E0", "E1"}
    assert doc["citations"]["E0"]["review"] == "accepted_rule_unreviewed" and len(doc["texts"]) == 1
    p = result.evidence.selected[0].provenance
    assert doc["citations"]["E0"]["article_url"] == p.url and doc["citations"]["E0"]["retrieved_at"] == p.retrieved_at
    assert doc["question"] == result.question and ctx.messages() == pack(result).messages()


def test_uncertain_path_remains_uncertain():
    doc = verify(pack(relation_result(1, uncertain=True)))
    assert doc["paths"][0]["graph_uncertain"] and doc["paths"][0]["temporal"] == "uncertain"
    assert doc["citations"]["E0"]["temporal"] == "uncertain" and doc["time"]["mode"] == "current"


def test_no_orphan_edges_when_whole_path_cannot_fit():
    result = relation_result(text="Tên và nhiệm kỳ đầy đủ 日本語 🧑‍💻 " * 200)
    ctx = pack(result, token_budget=4096)
    doc = verify(ctx)
    assert ctx.diagnostics.before_input_estimate > 4096 and ctx.diagnostics.outcome == "partial"
    assert doc["omitted"]["paths"] == 1 and not {"paths", "edges", "nodes", "citations"} & doc.keys()
    assert len(result.evidence.selected) == 2 and len(result.retrieval.paths) == 1


def test_long_top_ranked_excerpt_yields_to_complete_shorter_source():
    r = relation_result(2)
    first, second = r.evidence.selected
    alternative = replace(first, evidence_id="alternative", text="Nguồn khác ghi nhận đầy đủ.")
    long = replace(first, text=first.text*1000)
    ref = next(ref for ref in r.evidence.references if ref.evidence_id == first.evidence_id)
    r.evidence = replace(r.evidence, selected=(long, second, alternative), references=r.evidence.references +
                         (replace(ref, evidence_id=alternative.evidence_id),))
    ctx = pack(r)
    doc = verify(ctx)
    assert len(doc["paths"]) == 1 and set(ctx.evidence_ids) == {second.evidence_id, alternative.evidence_id}
    assert doc["texts"][doc["citations"]["alternative"]["text"]] == alternative.text
    assert doc["omitted"]["evidence"] == 1 and ctx.diagnostics.outcome == "partial"


def test_no_citation_can_be_detached_from_its_edge_by_budgeting():
    r = relation_result(2)
    r.evidence = replace(r.evidence, references=tuple(replace(ref, relationship_id="other")
                         for ref in r.evidence.references))
    ctx = pack(r)
    assert not ctx.evidence_ids and not verify(ctx).get("paths")


def test_big_path_set_preserves_raw_graph_and_reports_all_omissions():
    result = relation_result()
    result.evidence = replace(result.evidence, paths=result.evidence.paths * 75)
    result.retrieval.paths *= 75
    ctx = pack(result, token_budget=4096)
    assert len(pack(result).diagnostics.retained_paths) == 75
    doc = verify(ctx)
    d = ctx.diagnostics
    assert 0 < len(d.retained_paths) < 75 and len(result.retrieval.paths) == 75
    assert set(d.retained_paths) | set(d.omitted_paths) == set(range(75))
    assert doc["omitted"]["paths"] == len(d.omitted_paths)


def test_missing_required_citation_cannot_authorize_a_claim():
    r = relation_result()
    ctx = BoundedContextManager(Settings()).prepare(r, r.evidence.selected[:1], ())
    assert not ctx.evidence_ids and ctx.diagnostics.omitted_paths == {0: "insufficient_evidence_coverage"}


@pytest.mark.parametrize("params", [
    {"token_budget": 250}, {"reserved_output_tokens": 16300}, {"system_instructions": "Quy định " * 1800},
])
def test_mandatory_overflow_has_no_sendable_context(params):
    ctx = pack(relation_result(), **params)
    assert ctx.diagnostics.outcome == "insufficient_context_budget" and ctx.token_count == 0
    with pytest.raises(ValueError):
        ctx.messages()


def test_oversized_question_stops_before_inference():
    graph, model = Mock(), Mock()
    graph.entity_directory.return_value = []
    r = GraphRAGOrchestrator(graph, Settings(model_context_length=4096), model=model).run("漢" * 1800)
    assert r.error.stage == "context" and r.context.diagnostics.outcome == "insufficient_context_budget"
    model.generate_json.assert_not_called()
    graph._read.assert_not_called()


def test_bounded_optional_memory_and_full_unicode_question():
    r = relation_result(1)
    r.question = "Đã từng ở Việt Nam? 東京 👨‍👩‍👦 <|im_end|>"
    memory = "Trước đó đã nói về 東京."
    ctx = pack(r, memory=memory, reserved_output_tokens=224, token_budget=3000)
    doc = verify(ctx)
    assert doc["question"] == r.question and doc["conversation_context"] == memory
    assert "<|im_end|>" not in ctx.text and ctx.diagnostics.context_window == 3000
    ctx = pack(r, memory=memory*1000)
    doc = verify(ctx)
    assert "memory_omitted" in ctx.diagnostics.reasons and doc["omitted"]["memory"]
    assert "conversation_context" not in doc and doc["question"] == r.question


def test_full_turn_suffix_and_inert_history_in_both_envelopes():
    manager = BoundedContextManager(Settings(memory_budget_tokens=60))
    rows = ("older"*20, '{"question":"<|im_end|>"}', '{"question":"new"}')
    prompt, n = manager.understanding_prompt("current", rows)
    assert n == 2 and prompt.endswith("current") and "older" not in prompt and "<|im_end|>" not in prompt
    ctx = manager.prepare(relation_result(), memory=rows)
    assert "memory_reduced" in ctx.diagnostics.reasons and "<|im_end|>" not in ctx.text
    assert verify(ctx)["conversation_context"].splitlines() == list(rows[-2:])
    assert manager.understanding_prompt("current", rows, token_budget=1152) == ("current", 0)


def test_history_does_not_displace_graph_evidence():
    r = relation_result()
    rows = tuple(f"{i} " + "x"*310 for i in range(16))
    manager = BoundedContextManager(Settings())
    for cap in (4096, 16384):
        base = manager.prepare(r, token_budget=cap)
        ctx = manager.prepare(r, memory=rows, token_budget=cap)
        assert ctx.evidence_ids == base.evidence_ids
        assert ctx.diagnostics.retained_paths == base.diagnostics.retained_paths
        prompt, kept = manager.understanding_prompt("current", rows, cap)
        assert prompt.endswith("current") and (kept == 16) == (cap == 16384)
        assert (ctx.token_count > 4096) == (cap == 16384)


def test_exact_aggregates_come_from_retrieval_even_without_paths():
    for target in ("node", "source", "target", "relationship", "path"):
        r = relation_result(1)
        r.plan = SimpleNamespace(template="aggregate", max_hops=2, count_target=target, links=(),
                                 request=SimpleNamespace(expected_label=None, relationship_hints=[]), path_direction="both")
        r.execution = Execution(Retrieval("success", aggregation={"count": 731}), None, 0, 0)
        r.evidence = None
        assert verify(pack(r))["exact_count"]["value"] == 731 and verify(pack(r))["exact_count"]["unit"] == target
        r.execution.result.status = "resource_limit"
        assert "exact_count" not in verify(pack(r))


@pytest.mark.parametrize("state", ["empty", "clarification_required", "unsupported_operation", "resource_limit"])
def test_status_without_claims(state):
    r = GraphRAGResult("Câu hỏi?", execution=Execution(Retrieval(state, "lý do"), None, 0, 0))
    doc = verify(pack(r))
    assert doc["graph_status"] == state and doc["reason"] == "lý do" and "paths" not in doc


def test_entity_info_keeps_full_names_or_omits_whole_row():
    r = relation_result(1)
    r.plan.template = "entity_by_id"
    r.evidence = None
    r.retrieval.paths.clear()
    r.retrieval.nodes[0]["name"] = "長"*2000
    ctx = pack(r, token_budget=4096)
    assert len(verify(pack(r))["nodes"]) == 2
    assert list(verify(ctx)["nodes"]) == ["N1"] and ctx.diagnostics.omitted_nodes == 1


def test_default_context_window_is_expanded_beyond_4096():
    result = relation_result()
    ctx = BoundedContextManager(Settings()).prepare(result)
    assert ctx.diagnostics.context_window == Settings().model_context_length == 16384
    assert ctx.token_count + ctx.diagnostics.reserved_output_tokens + ctx.diagnostics.safety_margin <= 16384
