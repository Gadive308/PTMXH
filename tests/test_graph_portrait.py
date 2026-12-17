import json
from types import SimpleNamespace

from vnbizgraph import portrait


NODES = [
    {"id": "a", "name": "A", "type": "Person", "pagerank": 0.5, "rank": 1,
     "community": 7, "degree": 2, "core_number": 1, "local_core_number": 1},
    {"id": "b", "name": "B", "type": "Person", "pagerank": 0.2, "rank": 2,
     "community": 7, "degree": 1, "core_number": 1, "local_core_number": 1},
    {"id": "c", "name": "C", "type": "Organization", "pagerank": 0.3, "rank": 3,
     "community": 8, "degree": 1, "core_number": 1, "local_core_number": 1},
]
SUMMARY = {
    "snapshot": "snap",
    "structural_metrics": {
        "communities": [{
            "community": 7,
            "size": 2,
            "internal_edges": 1,
            "max_local_core": 1,
            "central_nodes": ["a", "b"],
        }],
    },
}


class FakeGraph:
    def __init__(self):
        self.overview_reads = 0

    def _read(self, statement, parameters):
        if "n.aliases AS aliases" in statement:
            return [{
                "id": parameters["entity_id"],
                "name": "A",
                "labels": ["VNBusinessEntity", "Person"],
                "aliases": ["Alpha"],
                "pages_json": json.dumps([{
                    "language": "vi",
                    "page_id": 1,
                    "title": "A",
                    "url": "https://vi.wikipedia.org/wiki/A",
                }]),
                "identity_status": "article_resolved",
                "identity_method": "page",
                "in_vietnam_scope": True,
                "merged_ids": [],
                "snapshot": "snap",
            }]
        if "r.evidence_json AS evidence_json" in statement:
            self.overview_reads += 1
            return [{
                "id": "e1",
                "evidence_json": json.dumps([{"text": "Nguồn nói về A."}]),
            }]
        if "RETURN r.id AS id, type(r) AS type" in statement:
            return [
                {"id": "e1", "type": "FOUNDED", "source": "b", "target": "a",
                 "outgoing": False, "event_year": "2001", "temporal_status": [],
                 "review_status": "accepted_rule_unreviewed", "evidence_count": 1,
                 "neighbor_id": "b", "neighbor_name": "B",
                 "neighbor_labels": ["VNBusinessEntity", "Person"]},
                {"id": "e2", "type": "OWNS", "source": "a", "target": "c",
                 "outgoing": True, "event_year": None, "temporal_status": [],
                 "review_status": "accepted_rule_unreviewed", "evidence_count": 1,
                 "neighbor_id": "c", "neighbor_name": "C",
                 "neighbor_labels": ["VNBusinessEntity", "Organization"]},
            ]
        if "RETURN type(r) AS type, startNode(r).id" in statement:
            return [
                {"type": "FOUNDED", "outgoing": False, "count": 1},
                {"type": "OWNS", "outgoing": True, "count": 1},
            ]
        if "RETURN r.review_status AS review_status" in statement:
            return [{"review_status": "accepted_rule_unreviewed", "count": 2,
                     "missing_evidence": 0, "with_year": 1}]
        if "RETURN DISTINCT b.id AS id" in statement:
            return [{"id": "b"}, {"id": "c"}]
        if "shortestPath" in statement:
            return [{"hop": 1, "count": 2}, {"hop": 2, "count": 3}]
        if "MATCH p = " in statement:
            return [{
                "hop": 2,
                "target_id": "c",
                "target_name": "C",
                "target_labels": ["VNBusinessEntity", "Organization"],
                "intermediates": [{"id": "b", "name": "B",
                                   "labels": ["VNBusinessEntity", "Person"]}],
                "edges": [
                    {"id": "e1", "type": "FOUNDED", "source": "b", "target": "a"},
                    {"id": "e2", "type": "OWNS", "source": "a", "target": "c"},
                ],
            }]
        if "r.event_year IS NOT NULL" in statement:
            return [{
                "id": "e1", "event_year": "2001", "type": "FOUNDED",
                "outgoing": False, "review_status": "accepted_rule_unreviewed",
                "temporal_status": [], "neighbor_id": "b", "neighbor_name": "B",
                "neighbor_labels": ["VNBusinessEntity", "Person"],
            }]
        raise AssertionError(statement)


def test_portrait_assembles_blocks():
    data = portrait.build_portrait(
        FakeGraph(), "a", NODES, SUMMARY,
        relationship_limit=10, hops=2, path_limit=5, timeline_limit=10,
    )

    assert data.identity.pages[0].url == "https://vi.wikipedia.org/wiki/A"
    assert data.metrics.degree == 2
    assert data.metrics.in_degree == 1
    assert data.metrics.out_degree == 1
    assert data.metrics.cross_community == 1
    assert data.metrics.neighborhood_diversity == 2
    assert data.metrics.pagerank_percentile == 66.67
    assert data.community.size == 2
    assert data.community.central_nodes[0].name == "A"
    assert data.relationship_total == 2
    assert data.relationships_truncated is False
    assert data.multihop.hop_distribution[1].distinct_nodes == 3
    assert data.multihop.paths[0].edges[1].type == "OWNS"
    assert data.timeline[0].event_year == "2001"
    assert data.data_quality.relationships_with_evidence == 2


def test_overview_generates_and_caches(monkeypatch):
    calls = []

    class FakeModel:
        def health_check(self):
            return True

        def generate_text(self, prompt):
            calls.append(prompt)
            return "Tổng quan về A."

    monkeypatch.setattr(portrait, "create_model", lambda settings: FakeModel())
    settings = SimpleNamespace(model_name="fake")
    graph = FakeGraph()

    first = portrait.build_overview(graph, "a", NODES, SUMMARY, settings)
    second = portrait.build_overview(graph, "a", NODES, SUMMARY, settings)

    assert first.status == "success"
    assert first.overview == "Tổng quan về A."
    assert second.cached is True
    assert len(calls) == 1
    assert graph.overview_reads == 1


def test_overview_unavailable_when_model_down(monkeypatch):
    class DownModel:
        def health_check(self):
            return False

    monkeypatch.setattr(portrait, "create_model", lambda settings: DownModel())
    data = portrait.build_overview(
        FakeGraph(), "down", NODES, SUMMARY, SimpleNamespace(model_name="fake"),
    )

    assert data.status == "unavailable"
    assert data.overview == ""
