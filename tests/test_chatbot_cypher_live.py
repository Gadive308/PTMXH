import os
from unittest.mock import Mock

import pytest

from test_chatbot_planning import request
from vnbizgraph.chatbot.config import Settings
from vnbizgraph.chatbot.cypher import ControlledCypher
from vnbizgraph.chatbot.database import GraphConnection
from vnbizgraph.chatbot.entity_linking import EntityLinker
from vnbizgraph.chatbot.query_planning import QueryPlanner
from vnbizgraph.chatbot.schema import SchemaManager

pytestmark = pytest.mark.skipif(os.getenv("CHATBOT_LIVE_TESTS") != "1", reason="uses local Neo4j")


@pytest.fixture(scope="module")
def live():
    settings, schema = Settings.load(), SchemaManager.load()
    with GraphConnection(settings) as graph:
        yield graph, QueryPlanner(EntityLinker(graph, settings), schema, settings), ControlledCypher(schema, settings)


def test_live_direct_and_entity(live):
    g, planner, engine = live
    plan = planner.plan(request("direct_relationship", ["Alain Kittler"], ["FOUNDED"], hops=1))
    r = engine.execute(g, plan)
    reference = g._read("MATCH (a:Person {name:$name})-[r:FOUNDED]->(b:Organization) RETURN r.id AS id",
                        {"name":"Alain Kittler"})
    assert r.status == "success" and {e["id"] for e in r.relationships} == {v["id"] for v in reference}
    assert all(e["evidence_ids"] and e["source"] == plan.entity_ids[0] for e in r.relationships)
    info = engine.execute(g, planner.plan(request("entity_info", ["Alain Kittler"])))
    assert info.nodes[0]["name"] == "Alain Kittler"
    print([n["name"] for n in r.nodes], r.relationships[0]["evidence_ids"][:1])


def test_live_two_hops_and_bounded_path(live):
    g, planner, engine = live
    req = request("multi_hop", ["The Society Management"], ["SUBSIDIARY_OF","FOUNDED"], hops=2, expected_label="Person")
    plan = planner.plan(req, "Ai sáng lập công ty mẹ của The Society Management?")
    result = engine.execute(g, plan)
    reference = g._read("MATCH (a:Organization {name:$name})-[r:SUBSIDIARY_OF]->(:Organization)<-[s:FOUNDED]-(:Person) "
                        "RETURN r.id AS first, s.id AS second", {"name":"The Society Management"})
    assert result.status == "success"
    assert {tuple(p["relationships"]) for p in result.paths} == {(r["first"],r["second"]) for r in reference}
    path = engine.execute(g, planner.plan(request("path_search", ["The Society Management","Alain Kittler"], hops=2)))
    assert any(p in path.paths for p in result.paths)
    print([n["name"] for n in result.nodes], len(result.paths))


def test_live_count_and_empty(live):
    g, planner, engine = live
    plan = planner.plan(request("aggregation", aggregation="count", expected_label="Person"))
    result = engine.execute(g, plan)
    independent = g._read("MATCH (p:VNBusinessEntity:Person) RETURN count(*) AS persons", {})
    assert result.aggregation == {"count": independent[0]["persons"]}
    req = request("direct_relationship", ["Alain Kittler","The Society Management"], ["FOUNDED"], hops=1)
    assert engine.execute(g, planner.plan(req)).status == "empty"
    never = Mock(wraps=g)
    assert engine.execute(never, plan.model_copy(update={"template":"unregistered"})).status == "invalid_plan"
    never._read.assert_not_called()
    print(result.aggregation, engine.compile(plan))


def test_live_relationship_population_and_temporal_uncertainty(live):
    g, planner, engine = live
    req = request("aggregation", hints=["FOUNDED"], aggregation="count", expected_label="Person")
    result = engine.execute(g, planner.plan(req))
    independent = g._read("MATCH (founder:Person)-[:FOUNDED]->(:Organization) "
                          "RETURN count(DISTINCT founder) AS people", {})
    assert result.aggregation == {"count": independent[0]["people"]}
    req = request("direct_relationship", ["Alain Kittler"], ["FOUNDED"], hops=1,
                  temporal={"mode":"current", "phrase":"hiện nay"})
    result = engine.execute(g, planner.plan(req))
    assert result.status == "insufficient_temporal_evidence" and not result.relationships
    assert result.uncertain_paths[0]["relationships"][0]["evidence_ids"]
