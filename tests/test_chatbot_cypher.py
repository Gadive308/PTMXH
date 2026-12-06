from dataclasses import replace
from unittest.mock import Mock

import pytest
from neo4j.exceptions import ServiceUnavailable

from test_chatbot_planning import planner, request
from vnbizgraph.chatbot.cypher import ControlledCypher


def test_compilation_binds_ids_and_directed_steps(planner):
    engine = ControlledCypher(planner.schema, planner.settings)
    plan = planner.plan(request("multi_hop", ["ABC"], ["SUBSIDIARY_OF", "FOUNDED"], hops=2,
                                expected_label="Person"), "Ai sáng lập công ty mẹ của ABC?")
    query = engine.compile(plan)
    assert "-[r0]->" in query.statement and "<-[r1]-" in query.statement
    assert query.parameters["type0"] == "SUBSIDIARY_OF" and query.parameters["type1"] == "FOUNDED"
    odd_id = "id with ' punctuation //"
    link = replace(plan.links[0], candidates=(replace(plan.links[0].resolved, id=odd_id),))
    query = engine.compile(plan.model_copy(update={"entity_ids": (odd_id,), "links": (link,)}))
    assert odd_id not in query.statement and query.parameters["ids"] == [odd_id]
    assert query.parameters["expected"] == "Person" and query.parameters["limit"] == plan.limit


@pytest.mark.parametrize("changes", [
    {"limit": 11}, {"max_hops": 4}, {"entity_ids": ("DEF",)}, {"steps": ()},
    {"template": "entity_by_id"}, {"allowed_patterns": ()}, {"path_direction": "both"},
])
def test_rejects_tampered_plans_before_read(planner, changes):
    plan = planner.plan(request("direct_relationship", ["ABC"], ["CEO_OF"], hops=1))
    graph = Mock()
    result = ControlledCypher(planner.schema, planner.settings).execute(graph, plan.model_copy(update=changes))
    assert result.status == "invalid_plan"
    graph._read.assert_not_called()


@pytest.mark.parametrize("req,status", [
    (request("entity_info", ["absent"]), "clarification_required"),
    (request("entity_info", ["ZZ"]), "clarification_required"),
    (request("entity_info", ["ABC"], expected_label="Missing"), "invalid_plan"),
    (request("direct_relationship", ["ABC"], ["Missing"], hops=1), "invalid_plan"),
    (request("aggregation", aggregation="sum"), "unsupported_operation"),
    (request("network_core", analytics=["k_core"]), "deferred_analytics"),
    (request("out_of_scope"), "unsupported_operation"),
])
def test_non_executable_states(planner, req, status):
    graph = Mock()
    assert ControlledCypher(planner.schema, planner.settings).execute(graph, planner.plan(req)).status == status
    graph._read.assert_not_called()


def test_bounded_path(planner):
    plan = planner.plan(request("path_search", ["ABC","DEF"], ["FOUNDED"], hops=2, limit=4))
    compiled = ControlledCypher(planner.schema, planner.settings).compile(plan)
    assert "[*1..2]" in compiled.statement and "LIMIT $limit" in compiled.statement
    assert compiled.parameters["ids"] == ["ABC","DEF"] and compiled.parameters["limit"] == 4
    assert compiled.parameters["types"] == ["FOUNDED"] and compiled.parameters["patterns"]


def test_temporal_predicates_and_unknown_count(planner):
    engine = ControlledCypher(planner.schema, planner.settings)
    req = request("aggregation", ["ABC"], ["CEO_OF"], aggregation="count",
                  temporal={"mode":"range", "phrase":"từ năm 2010 đến năm 2018"})
    plan = planner.plan(req)
    query = engine.compile(plan)
    assert [query.parameters[k] for k in ("year", "end_year")] == [2010, 2018]
    assert "2010" not in query.statement and "toInteger(r.event_year)" in query.statement
    graph = Mock()
    graph._read.return_value = [{"unknown":1, "value":2}]
    result = engine.execute(graph, plan)
    assert result.status == "insufficient_temporal_evidence" and result.aggregation is None
    graph._read.return_value = [{"unknown":0, "value":0}]
    assert engine.execute(graph, plan).aggregation == {"count":0}


def test_empty_unknown_and_failed_reads(planner):
    plan = planner.plan(request("direct_relationship", ["ABC"], ["CEO_OF"], hops=1,
                                temporal={"mode":"current", "phrase":"hiện nay"}))
    graph = Mock()
    engine = ControlledCypher(planner.schema, planner.settings)
    assert "null AS supported" in engine.compile(plan).statement
    graph._read.return_value = [{"supported":None, "nodes":[], "edges":[{"evidence_ids":["ev:1"]}]}]
    unresolved = engine.execute(graph, plan)
    assert unresolved.status == "insufficient_temporal_evidence" and not unresolved.relationships
    assert unresolved.uncertain_paths[0]["relationships"][0]["evidence_ids"] == ["ev:1"]
    graph._read.return_value = []
    assert engine.execute(graph, plan).status == "empty"
    graph._read.side_effect = ServiceUnavailable("offline")
    assert engine.execute(graph, plan).status == "database_error"
