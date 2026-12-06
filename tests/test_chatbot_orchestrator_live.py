"""Question-to-Neo4j checks with fixed independent reference reads."""
import os

import pytest

from vnbizgraph.chatbot.config import Settings
from vnbizgraph.chatbot.database import GraphConnection
from vnbizgraph.chatbot.orchestrator import GraphRAGOrchestrator


pytestmark = pytest.mark.skipif(os.getenv("CHATBOT_LIVE_TESTS") != "1", reason="requires local Neo4j and Ollama")


@pytest.fixture(scope="module")
def live():
    settings = Settings.load()
    with GraphConnection(settings) as graph:
        yield GraphRAGOrchestrator(graph, settings), graph


@pytest.mark.parametrize("question,template,pattern,params,uncertain", [
    ("Những ai là nhà sáng lập của BHD?", "neighbors", "(a:Organization {name:$a})<-[:FOUNDED]-(:Person)",
     {"a": "BHD"}, False),
    ("Những ai đã sáng lập công ty mẹ của Bách Hóa Xanh?", "typed_path",
     "(a:Organization {name:$a})-[:SUBSIDIARY_OF]->(:Organization)<-[:FOUNDED]-(:Person)", {"a": "Bách Hóa Xanh"}, False),
    ("Bách Hóa Xanh và Nguyễn Đức Tài có liên hệ gì với nhau trong đồ thị?", "bounded_path",
     "(a:Organization {name:$a})-[*1..4]-(b:Person {name:$b})", {"a": "Bách Hóa Xanh", "b": "Nguyễn Đức Tài"}, False),
    ("Tìm đường đi giữa Bách Hóa Xanh và Nguyễn Đức Tài trong đồ thị, tối đa 3 bước.", "bounded_path",
     "(a:Organization {name:$a})-[*1..3]-(b:Person {name:$b})", {"a": "Bách Hóa Xanh", "b": "Nguyễn Đức Tài"}, False),
    ("Hiện nay ai là tổng giám đốc của TNI King Coffee?", "neighbors",
     "(a:Organization {name:$a})<-[:CEO_OF]-(:Person)", {"a": "TNI King Coffee"}, True),
], ids=["direct", "multi_hop", "implicit", "explicit", "current"])
def test_live_orchestrated_paths(live, question, template, pattern, params, uncertain):
    app, graph = live
    result = app.run(question)
    assert result.status == ("insufficient_temporal_evidence" if uncertain else "success"), result
    assert result.plan.template == template
    assert result.latency_ms.keys() == {"understanding", "linking", "planning", "compilation", "retrieval"}
    assert min(result.latency_ms.values()) >= 0
    rows = graph._read(
        "MATCH p=" + pattern + " WHERE all(r IN relationships(p) WHERE r.dataset='vnbizgraph') "
        "RETURN [n IN nodes(p) | n.id] AS nodes, [r IN relationships(p) | "
        "{id:r.id,type:type(r),source:startNode(r).id,target:endNode(r).id,evidence_ids:r.evidence_ids,"
        "event_year:r.event_year,temporal_status:r.temporal_status,review_status:r.review_status}] AS edges "
        "ORDER BY length(p) LIMIT $cap", {**params, "cap": result.plan.limit + 1})
    assert 0 < len(rows) < result.plan.limit, "Reference comparison requires a complete small result"
    data = result.retrieval
    expected = {(tuple(row["nodes"]), tuple(e["id"] for e in row["edges"])) for row in rows}
    edges = {e["id"]: e for row in rows for e in row["edges"]}
    if uncertain:
        assert not data.nodes and not data.relationships and not data.paths
        actual = {(tuple(n["id"] for n in p["nodes"]), tuple(e["id"] for e in p["relationships"]))
                  for p in data.uncertain_paths}
        actual_edges = {e["id"]: e for p in data.uncertain_paths for e in p["relationships"]}
    else:
        actual = {(tuple(p["nodes"]), tuple(p["relationships"])) for p in data.paths}
        assert {n["id"] for n in data.nodes} == {nid for row in rows for nid in row["nodes"]}
        actual_edges = {e["id"]: e for e in data.relationships}
    assert actual == expected and actual_edges == edges
    assert all(e["evidence_ids"] for e in actual_edges.values())


PATH_COUNT = "Hãy đếm số đường đi từ Bách Hóa Xanh tới Nguyễn Đức Tài trong tối đa 3 bước."
PATH_REFERENCE = ("MATCH p=(:Organization {name:$a})-[*1..3]-(:Person {name:$b}) "
                  "WHERE all(r IN relationships(p) WHERE r.dataset='vnbizgraph') "
                  "RETURN count(DISTINCT [r IN relationships(p) | r.id]) AS count")
ENDPOINTS = {"a": "Bách Hóa Xanh", "b": "Nguyễn Đức Tài"}


@pytest.mark.parametrize("question,target,query,params", [
    ("Có bao nhiêu nút thuộc loại Person trong đồ thị?", "node",
     "MATCH (n:VNBusinessEntity:Person) RETURN count(DISTINCT n.id) AS count", {}),
    ("Trong đồ thị có tổng cộng bao nhiêu công ty mẹ khác nhau?", "target",
     "MATCH (:Organization)-[r:SUBSIDIARY_OF]->(n:Organization) WHERE r.dataset='vnbizgraph' "
     "RETURN count(DISTINCT n.id) AS count", {}),
    ("Trong đồ thị có bao nhiêu công ty con khác nhau?", "source",
     "MATCH (n:Organization)-[r:SUBSIDIARY_OF]->(:Organization) WHERE r.dataset='vnbizgraph' "
     "RETURN count(DISTINCT n.id) AS count", {}),
    (PATH_COUNT, "path", PATH_REFERENCE, ENDPOINTS),
], ids=["nodes", "parents", "subsidiaries", "distinct_paths"])
def test_live_orchestrated_count(live, question, target, query, params):
    app, graph = live
    result = app.run(question)
    assert result.status == "success" and result.plan.count_target == target, result
    assert result.retrieval.aggregation == graph._read(query, params)[0]


def test_live_orchestrated_path_budget(live):
    _, graph = live
    settings = graph.settings.model_copy(update={"max_query_results": 2})
    assert graph._read(PATH_REFERENCE, ENDPOINTS)[0]["count"] > settings.max_query_results
    result = GraphRAGOrchestrator(graph, settings).run(PATH_COUNT)
    assert result.status == "resource_limit" and result.retrieval.aggregation is None
