from unittest.mock import Mock

from vnbizgraph.chatbot.config import Settings
from vnbizgraph.chatbot.orchestrator import GraphRAGOrchestrator
from test_chatbot_orchestrator import draft

from vnbizgraph.chatbot.analytics import answer_analytics
from vnbizgraph.chatbot.understanding import Interpretation


def req(intent, metrics, ranking="none", limit=None, expected_label=None):
    return Interpretation(intent=intent, analytics=metrics, ranking=ranking, limit=limit,
                          expected_label=expected_label, mentions=[], relationship_hints=[],
                          temporal={"mode": "unspecified"}, aggregation="none", hops=None)


def test_network_metric_answers():
    small = answer_analytics(req("network_metrics", ["small_world"]))
    assert small.status == "success" and "thế giới nhỏ" in small.text and "gamma" in small.text
    path = answer_analytics(req("network_metrics", ["average_path_length"]))
    assert path.status == "success" and "4,704" in path.text
    community = answer_analytics(req("community", ["community"]))
    assert community.status == "success" and "cộng đồng Louvain" in community.text
    core = answer_analytics(req("network_core", ["k_core"]))
    assert core.status == "success" and "k-core" in core.text


def test_ranking_answer_uses_node_metrics():
    answer = answer_analytics(req("ranking", ["pagerank"], ranking="descending", limit=3))
    assert answer.status == "success"
    assert answer.text.startswith("Top 3 nút theo PageRank")
    assert "Sở Giao dịch Chứng khoán Hà Nội" in answer.text
    assert len(answer.claims[0].entity_ids) == 3


def test_analytics_rejects_snapshot_mismatch(tmp_path, monkeypatch):
    import json
    from vnbizgraph.chatbot import analytics

    (tmp_path / "results").mkdir()
    (tmp_path / "results" / "network_analysis.json").write_text(
        json.dumps({"snapshot": "new", "structural_metrics": {}}), encoding="utf-8"
    )
    (tmp_path / "results" / "node_metrics.json").write_text(
        json.dumps({"snapshot": "new", "nodes": []}), encoding="utf-8"
    )
    (tmp_path / "results" / "neo4j_verification.json").write_text(
        json.dumps({"snapshot": "old"}), encoding="utf-8"
    )
    monkeypatch.setattr(analytics, "ROOT", tmp_path)
    answer = answer_analytics(req("network_metrics", ["small_world"]))
    assert answer.status == "deferred_analytics"

def test_only_verified_scopes_and_degree():
    ranking = req("ranking", ["degree"], "descending", 2)
    for definition in (None, "in_degree", "out_degree", "total_degree"):
        answer = answer_analytics(ranking.model_copy(update={"degree_definition": definition}))
        assert answer.status == "deferred_analytics" and not answer.claims
    distinct = answer_analytics(ranking.model_copy(update={"degree_definition": "distinct_neighbors"}))
    assert distinct.status == "success" and "láng giềng phân biệt" in distinct.text
    assert len(distinct.entity_ids) == 2
    for metric in ("components", "clustering"):
        request = req("network_metrics", [metric])
        assert answer_analytics(request).status == "success"
        for change in ({"mentions": ["ABC"]}, {"expected_label": "Person"}, {"analytics": ["centrality"]},
                       {"analytics": [metric, "degree"]}, {"relationship_hints": ["FOUNDED"]}):
            assert answer_analytics(request.model_copy(update=change)).status == "deferred_analytics"


def test_missing_metric_is_not_zero(monkeypatch):
    from vnbizgraph.chatbot import analytics
    monkeypatch.setattr(analytics, "_load_results", lambda: ({"structural_metrics": {}}, []))
    assert answer_analytics(req("network_metrics", ["average_path_length"])).status == "deferred_analytics"


def test_analytics_does_not_execute_cypher_or_generate_prose():
    for enabled in (False, True):
        graph, model = Mock(), Mock()
        graph.entity_directory.return_value = []
        model.generate_json.return_value = dict(draft("network_metrics"), analytics=["average_path_length"])
        app = GraphRAGOrchestrator(graph, Settings(snapshot_analytics_answers=enabled), model=model)
        result = app.answer("Độ dài đường đi trung bình của mạng?")
        assert result.status == "deferred_analytics"
        assert result.answer.status == ("success" if enabled else "deferred_analytics")
        graph._read.assert_not_called()
        model.answer_chat.assert_not_called()
