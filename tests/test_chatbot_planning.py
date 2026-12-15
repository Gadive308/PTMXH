import os
from unittest.mock import Mock

import pytest

from vnbizgraph.chatbot.config import Settings
from vnbizgraph.chatbot.database import GraphConnection
from vnbizgraph.chatbot.entity_linking import EntityLinker
from vnbizgraph.chatbot.query_planning import QueryPlanner
from vnbizgraph.chatbot.schema import SchemaManager
from vnbizgraph.chatbot.understanding import Interpretation


def request(intent, names=(), hints=(), **fields):
    defaults = dict(hops=None, temporal={"mode":"unspecified"}, aggregation="none", ranking="none", analytics=[])
    defaults.update(fields)
    return Interpretation(intent=intent, mentions=[{"text":n} for n in names], relationship_hints=list(hints), **defaults)


@pytest.fixture
def planner():
    graph = Mock()
    graph.entity_directory.return_value = [dict(id=n, name=n, aliases=["ZZ"], labels=["VNBusinessEntity", t])
                                         for n,t in [("ABC","Organization"), ("DEF","Person")]]
    settings = Settings(max_hops=3, max_query_results=10)
    return QueryPlanner(EntityLinker(graph, settings), SchemaManager.load(), settings)


def test_steps(planner):
    req = request("multi_hop", ["ABC"], ["FOUNDED","SUBSIDIARY_OF"], hops=3, expected_label="Person",
                  temporal={"mode":"as_of","phrase":"năm 2020"})
    plan = planner.plan(req, "Ai sáng lập công ty mẹ của ABC năm 2020?")
    assert plan.state == "ready" and plan.max_hops == 2 and plan.request.temporal == req.temporal
    assert [(s.relationship,s.direction) for s in plan.steps] == [("SUBSIDIARY_OF","outgoing"),("FOUNDED","incoming")]
    direct = planner.plan(request("direct_relationship", ["ABC"], ["CEO_OF"], hops=1))
    assert direct.steps[0].direction == "incoming"
    reverse = planner.plan(request("direct_relationship", ["ABC"], ["SUBSIDIARY_OF"], hops=1), "Các công ty con của ABC?")
    assert reverse.steps[0].direction == "incoming"


@pytest.mark.parametrize("req,state,template", [
    (request("entity_info", ["ABC"]), "ready", "entity_by_id"),
    (request("entity_info", ["ZZ"]), "clarification", None),
    (request("entity_info", ["missing"]), "clarification", None),
    (request("entity_info", ["ABC"], expected_label="X"), "insufficient_data", None),
    (request("direct_relationship", ["ABC"], ["MISSING"], hops=1), "insufficient_data", None),
    (request("path_search", ["ABC","DEF"]), "ready", "bounded_path"),
    (request("path_search", ["ABC","DEF"], hops=4), "clarification", None),
    (request("aggregation", aggregation="count", expected_label="Person"), "ready", "aggregate"),
    (request("aggregation", hints=["FOUNDED"], aggregation="count"), "ready", "aggregate"),
    (request("ranking", ranking="descending", analytics=["pagerank"], limit=11), "clarification", None),
    (request("ranking", ranking="descending", analytics=["pagerank"], limit=5), "ready", "analytics"),
    (request("network_metrics", analytics=["small_world"]), "ready", "analytics"),
    (request("community", analytics=["community"]), "ready", "analytics"),
    (request("network_core", analytics=["k_core"]), "ready", "analytics"),
])
def test_plan_states(planner, req, state, template):
    plan = planner.plan(req)
    assert plan.state == state and plan.template == template and plan.request == req
    assert plan.limit <= 10 and plan.max_hops <= 3


@pytest.mark.skipif(os.getenv("CHATBOT_LIVE_TESTS") != "1", reason="requires Neo4j")
def test_live_direct_plan():
    settings = Settings.load()
    with GraphConnection(settings) as graph:
        planner = QueryPlanner(EntityLinker(graph, settings), SchemaManager.load(), settings)
        plan = planner.plan(request("direct_relationship", ["Alain Kittler"], ["FOUNDED"], hops=1, expected_label="Organization"))
    assert plan.state == "ready" and plan.steps[0].direction == "outgoing"
    print(plan.entity_ids, plan.template, plan.steps[0].relationship, plan.max_hops)


def test_merge_direction_from_wording():
    graph = Mock()
    graph.entity_directory.return_value = [
        dict(id=n, name=n, aliases=[], labels=["VNBusinessEntity", "Organization"])
        for n in ("ABC", "XYZ")
    ]
    settings = Settings(max_hops=3, max_query_results=10)
    planner = QueryPlanner(EntityLinker(graph, settings), SchemaManager.load(), settings)
    req = request("direct_relationship", ["ABC", "XYZ"], ["MERGED_INTO"], hops=1)
    plan = planner.plan(req, "ABC sáp nhập vào XYZ năm 2020")
    assert plan.state == "ready" and plan.steps[0].direction == "outgoing"
