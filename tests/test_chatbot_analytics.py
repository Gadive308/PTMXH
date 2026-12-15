from types import SimpleNamespace

from vnbizgraph.chatbot.analytics import answer_analytics
from vnbizgraph.chatbot.answers import _similar_entity_name


def req(intent, metrics, ranking="none", limit=None, expected_label=None):
    return SimpleNamespace(intent=intent, analytics=metrics, ranking=ranking,
                           limit=limit, expected_label=expected_label)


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


def test_similar_entity_name_only_merges_name_variants():
    assert _similar_entity_name("james benjamin deluca", "james deluca")
    assert _similar_entity_name("nguyen van a", "nguyen van a")
    assert not _similar_entity_name("james deluca", "kevin yardley")
    assert not _similar_entity_name("cong ty abc", "cong ty xyz")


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
