"""Service-level checks with local Qwen and independent read-only Neo4j references."""
import json
import os

import pytest

from vnbizgraph.chatbot.config import Settings
from vnbizgraph.chatbot.database import GraphConnection
from vnbizgraph.chatbot.orchestrator import GraphRAGOrchestrator
from vnbizgraph.chatbot.service import ChatbotService

pytestmark = pytest.mark.skipif(os.getenv("CHATBOT_LIVE_TESTS") != "1", reason="requires Neo4j and Ollama")


@pytest.fixture(scope="module")
def live():
    settings = Settings.load()
    with GraphConnection(settings) as db:
        yield ChatbotService(GraphRAGOrchestrator(db, settings)), db


def check_view(reply, db):
    view = reply.graph
    json.dumps(reply.to_dict(), ensure_ascii=False)
    by_id = {r["id"]: r for r in view.relationships}
    nodes = {n["id"] for n in view.nodes}
    assert len(nodes) == len(view.nodes) and len(by_id) == len(view.relationships)
    for p in (*view.paths, *view.uncertain_paths):
        assert len(p["nodes"]) == 1 + len(p["relationships"])
        for left, edge_id, right in zip(p["nodes"], p["relationships"], p["nodes"][1:]):
            edge = by_id[edge_id]
            assert {left, right} == {edge["source"], edge["target"]} <= nodes
    refs = db._read("MATCH (s)-[r]->(t) WHERE r.id IN $ids AND r.dataset='vnbizgraph' "
                    "RETURN r.id AS id,s.id AS s,t.id AS t,type(r) AS kind,r.evidence_ids AS evidence",
                    {"ids": list(by_id)})
    assert {(r["id"], r["s"], r["kind"], r["t"]) for r in refs} == {
        (k, e["source"], e["type"], e["target"]) for k, e in by_id.items()}
    evidence = {r["id"]: r["evidence"] for r in refs}
    assert view.citations == reply.answer.citations
    for cite in view.citations:
        ref = cite.reference
        assert ref.evidence_id in evidence[ref.relationship_id]
    assert set(reply.answer.relationship_ids) <= set(by_id)


@pytest.mark.parametrize("question,a,b,pattern,roles", [
    ("Ai là nhà sáng lập chung của VinSmart và WinMart?", "VinSmart", "WinMart",
     "(a:Organization)<-[x:FOUNDED]-(common:Person)-[y:FOUNDED]->(b:Organization)", []),
    ("Đỗ Việt Hùng và Trương Gia Bình cùng giữ chức vụ tại tổ chức nào?", "Đỗ Việt Hùng", "Trương Gia Bình",
     "(a:Person)-[x]->(common:Organization)<-[y]-(b:Person)",
     ["CHAIRPERSON_OF", "VICE_CHAIRPERSON_OF", "CEO_OF", "DEPUTY_CEO_OF", "DIRECTOR_OF",
      "BOARD_MEMBER_OF", "COO_OF", "CFO_OF", "PRESIDENT_OF"]),
])
def test_live_shared_neighbor(live, question, a, b, pattern, roles):
    service, db = live
    rows = db._read("MATCH " + pattern + " WHERE a.name=$a AND b.name=$b AND x.dataset='vnbizgraph' "
                    "AND y.dataset='vnbizgraph' AND (size($roles)=0 OR (type(x) IN $roles AND type(y) IN $roles)) "
                    "RETURN DISTINCT common.id AS id", {"a": a, "b": b, "roles": roles})
    reply = service.ask("common", question)
    assert rows and {p["nodes"][1] for p in reply.graph.paths} == {r["id"] for r in rows}, reply.answer
    assert reply.answer.claims and reply.answer.citations
    check_view(reply, db)


def test_live_followup_and_aggregation(live):
    service, db = live
    first = service.ask("count", "VinFast là tổ chức nào?")
    assert first.graph.nodes[0]["id"] == db.entities_named("VinFast")[0]["id"]
    assert service.ask("isolated", "Công ty đó là gì?").answer.status == "missing_reference"
    reply = service.ask("count", "Có bao nhiêu công ty mẹ của công ty đó?")
    reference = db._read("MATCH (:Organization {name:$name})-[r:SUBSIDIARY_OF]->(p:Organization) "
                         "WHERE r.dataset='vnbizgraph' RETURN count(DISTINCT p) AS n", {"name": "VinFast"})[0]["n"]
    assert reply.graph.count == reference and reply.answer.claims[0].count == reference
    global_reply = service.ask("count", "Có bao nhiêu tổ chức là công ty mẹ của doanh nghiệp khác?")
    reference = db._read("MATCH (s:Organization)-[r:SUBSIDIARY_OF]->(p:Organization) WHERE s<>p "
                         "AND r.dataset='vnbizgraph' RETURN count(DISTINCT p) AS n", {})[0]["n"]
    assert global_reply.graph.count == reference and global_reply.graph.count_unit == "target"


def test_live_open_discovery(live):
    service, db = live
    reply = service.ask("discover", "Khám phá các mối quan hệ từ Alain Kittler trong tối đa 2 bước")
    ids = {tuple(p["relationships"]) for p in reply.graph.paths}
    rows = db._read("MATCH p=(a:Person {name:$name})-[*1..2]-(b:VNBusinessEntity) WHERE a<>b "
                    "AND all(r IN relationships(p) WHERE r.dataset='vnbizgraph') "
                    "RETURN [r IN relationships(p) | r.id] AS ids", {"name": "Alain Kittler"})
    assert any(len(key) == 2 for key in ids) and ids == {tuple(r["ids"]) for r in rows}, reply.answer
    assert reply.answer.citations
    check_view(reply, db)


def test_live_temporal_graph_includes_uncertain_edges(live):
    service, db = live
    reply = service.ask("temporal", "Ai đang là tổng giám đốc của TNI King Coffee?")
    assert reply.answer.status == "insufficient_temporal_evidence" and reply.graph.uncertain_paths
    assert all(p.graph_uncertain for p in reply.graph.path_evidence)
    check_view(reply, db)
