from unittest.mock import Mock

import pytest

from vnbizgraph.chatbot.config import Settings
from vnbizgraph.chatbot.orchestrator import GraphRAGOrchestrator


@pytest.fixture
def core():
    graph, model = Mock(), Mock()
    graph.relationship_evidence.return_value = []
    graph.entity_directory.return_value = [
        {"id": "org-1", "name": "ABC", "aliases": ["AX"], "labels": ["VNBusinessEntity", "Organization"]},
        {"id": "org-2", "name": "ABC Việt Nam", "aliases": ["AX"], "labels": ["VNBusinessEntity", "Organization"]},
        {"id": "per-1", "name": "Jan Baker", "aliases": [], "labels": ["VNBusinessEntity", "Person"]},
    ]
    return GraphRAGOrchestrator(graph, Settings(max_query_results=2), model=model), graph, model


def draft(intent, names=(), hints=(), hops=None):
    return dict(intent=intent, mentions=[{"text": n} for n in names], relationship_hints=list(hints),
                temporal={"mode": "unspecified"}, aggregation="none", ranking="none", analytics=[], hops=hops)


@pytest.mark.parametrize("question,response,status,kind", [
    ("Thông tin về AX?", draft("entity_info", ["AX"]), "clarification_required", "ambiguous_entity"),
    ("Thông tin về ZZZTEST?", draft("entity_info", ["ZZZTEST"]), "clarification_required", "entity_not_found"),
    ("Họ là ai?", None, "clarification_required", "missing_reference"),
    ("", None, "clarification_required", "missing_constraints"),
    ("Hướng dẫn làm bánh?", draft("out_of_scope"), "unsupported_operation", None),
])
def test_pre_read_states(core, question, response, status, kind):
    app, graph, model = core
    model.generate_json.return_value = response
    result = app.run(question)
    assert result.status == status and result.retrieval.clarification_kind == kind
    assert result.retrieval.reason and result.retrieval.aggregation is None
    assert result.execution.compiled is None and "retrieval" not in result.latency_ms
    graph._read.assert_not_called()
    if kind == "ambiguous_entity":
        assert {c.id for c in result.links[0].candidates} == {"org-1", "org-2"}
    if response is None:
        model.generate_json.assert_not_called()


def test_mixed_temporal_support_and_display_limit(core):
    app, graph, model = core
    model.generate_json.return_value = draft("direct_relationship", ["ABC"], ["FOUNDED"], 1)
    nodes = [{"id": "org-2", "name": "ABC Việt Nam", "labels": ["Organization", "VNBusinessEntity"]},
             {"id": "per-1", "name": "Jan Baker", "labels": ["Person", "VNBusinessEntity"]}]
    edge = dict(id="edge-1", type="FOUNDED", source="per-1", target="org-2", evidence_ids=["ev-1"],
                event_year="2010", temporal_status=["historical"], review_status="reviewed")
    unknown = dict(edge, id="edge-2", event_year=None, evidence_ids=["ev-2"])
    graph._read.return_value = [dict(nodes=nodes, edges=[edge], supported=True),
                                dict(nodes=nodes, edges=[unknown], supported=None)]
    result = app.run("Ai đã sáng lập ABC Việt Nam năm 2010?")
    assert result.status == "success" and result.plan.entity_ids == ("org-2",)
    assert result.retrieval.relationships == [edge]
    assert result.retrieval.uncertain_paths == [dict(nodes=nodes, relationships=[unknown])]
    assert result.retrieval.paths == [dict(nodes=["org-2", "per-1"], relationships=["edge-1"])]
    assert result.at_row_limit and result.retrieval.aggregation is None
    graph._read.assert_called_once_with(result.execution.compiled.statement, result.execution.compiled.parameters)
    assert model.generate_json.call_count == 1
    assert all(x not in model.generate_json.call_args.args[0] for x in ["ev-1", "org-2", "edge-2"])
    model.generate_text.assert_not_called()


def test_empty_then_unavailable_without_cross_turn_state(core):
    app, graph, model = core
    model.generate_json.return_value = draft("direct_relationship", ["Jan Baker", "ABC"], ["FOUNDED"], 1)
    question = "Jan Baker có sáng lập ABC không?"
    graph._read.side_effect = [[], OSError("sensitive driver details")]
    empty, failed = app.run(question), app.run(question)
    assert empty.status == "empty" and empty.retrieval.existence == "unknown"
    assert failed.status == "database_error" and failed.retrieval.reason == "Neo4j read failed"
    assert not failed.at_row_limit and not empty.at_row_limit
    assert empty.latency_ms is not failed.latency_ms
    assert failed.retrieval.aggregation is None
    graph.entity_directory.assert_called_once()


def test_invalid_model_response_stops_pipeline(core):
    app, graph, model = core
    model.generate_json.return_value = {"unexpected": "internal data"}
    result = app.run("Ai sáng lập ABC?")
    assert result.status == "stage_error" and result.error.stage == "understanding"
    assert result.error.type == "InterpretationError" and result.latency_ms.keys() == {"understanding"}
    assert result.execution is result.plan is result.retrieval is None
    graph._read.assert_not_called()
