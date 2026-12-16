"""Contrastive semantic probes independent of the development fixtures."""
from unittest.mock import Mock

import pytest

from test_chatbot_planning import planner, request
from test_chatbot_understanding import adapter
from vnbizgraph.chatbot.analytics import answer_analytics
from vnbizgraph.chatbot.cypher import ControlledCypher
from vnbizgraph.chatbot.orchestrator import GraphRAGOrchestrator
from vnbizgraph.chatbot.understanding import InterpretationError


@pytest.mark.parametrize("text", [
    "ABC và DEF có liên hệ gì với nhau qua tối đa 2 bước?",
    "ABC và DEF có liên hệ gì với nhau tối đa 2 bước?",
    "Tìm đường đi giữa DEF và ABC trong tối đa hai bước",
    "Tìm đường từ ABC tới DEF qua không quá 2 chặng",
])
def test_connection(planner, text):
    names = sorted(["ABC", "DEF"], key=text.index)
    qu, _ = adapter(planner.schema, intent="direct_relationship", hops=1,
                    mentions=[{"text": n} for n in names])
    plan = planner.from_question(text, qu)
    assert (plan.template, plan.path_direction, plan.max_hops) == ("bounded_path", "both", 2)
    compiled = ControlledCypher(planner.schema, planner.settings).compile(plan)
    assert "[*1..2]" in compiled.statement and compiled.parameters["ids"] == names


@pytest.mark.parametrize("extra", [
    "qua Minh Châu trong tối đa 2 bước", "qua một trung gian", "qua các nút trung gian",
    "qua đúng hai bước", "có hướng", "ngắn nhất", "theo quan hệ sáng lập",
    "tối đa 4 bước", "qua 2 bước", "tối đa 2 bước và tối đa 3 bước",
    "qua ABC", "chỉ qua doanh nghiệp", "ngược chiều",
])
def test_path_remainder(planner, extra):
    req = request("path_search", ["ABC", "DEF"], hops=2)
    plan = planner.plan(req, f"Tìm đường đi giữa ABC và DEF {extra}?")
    assert plan.state != "ready"


def test_paths_count_and_existence(planner):
    req = request("aggregation", ["ABC", "DEF"], aggregation="count")
    plan = planner.plan(req, "Đếm đường đi từ ABC đến DEF qua tối đa 2 bước")
    assert plan.count_target == "path" and plan.max_hops == 2
    req = request("path_search", ["ABC", "DEF"])
    assert planner.plan(req, "ABC có sáng lập DEF không?").state != "ready"
    assert planner.plan(req, "Có đường đi từ ABC tới DEF qua An Bình không?").state != "ready"


LCC = "thành phần liên thông lớn nhất"


@pytest.mark.parametrize("text", [
    f"Đường đi trung bình trong {LCC} là bao nhiêu?",
    f"Độ dài đường đi ngắn nhất trung bình của {LCC} của đồ thị?",
    f"Trong {LCC}, khoảng cách trung bình giữa các nút là bao nhiêu?",
])
@pytest.mark.parametrize("metrics", [[], ["average_path_length"]])
def test_average_schema(planner, text, metrics):
    qu, model = adapter(planner.schema, intent="network_metrics", analytics=metrics)
    req = qu.interpret(text)
    assert req.analytics == ["average_path_length"]
    assert model.generate_json.call_args.args[1].model_json_schema()["properties"]["analytics"]["maxItems"] == 1
    assert req.aggregation == "none" and req.analytics_scope == "largest_connected_component"


@pytest.mark.parametrize("suffix", ["của toàn bộ đồ thị", "trên mạng có hướng",
    "trong thành phần liên thông nhỏ nhất của mạng", "của đồ thị năm 2019",
    "trong mạng con", "trong cộng đồng 3 của đồ thị", "và đường kính của mạng",
    "giữa ABC và DEF trong mạng", "của đồ thị chỉ gồm các doanh nghiệp"])
def test_no_global_substitution(planner, suffix):
    qu, _ = adapter(planner.schema, intent="network_metrics", analytics=["average_path_length"])
    req = qu.interpret("Đường đi trung bình " + suffix + "?")
    assert answer_analytics(req).status == "deferred_analytics"


@pytest.mark.parametrize("text,metric", [
    ("Mạng có bao nhiêu thành phần liên thông?", "components"),
    ("Hệ số phân cụm trung bình của đồ thị?", "clustering"),
    ("Phân rã k-core trên mạng", "k_core"),
    ("Phát hiện cộng đồng trong mạng", "community"),
])
def test_single_metric(planner, text, metric):
    qu, _ = adapter(planner.schema, intent="entity_info")
    req = qu.interpret(text)
    assert req.analytics == [metric] and answer_analytics(req).status == "success"


def test_multiple_metrics(planner):
    qu, _ = adapter(planner.schema, intent="network_metrics", analytics=["components"])
    req = qu.interpret(f"Đường đi trung bình trong {LCC} và số thành phần liên thông của mạng?")
    assert set(req.analytics) == {"components", "average_path_length"}
    assert answer_analytics(req).status == "deferred_analytics"


@pytest.mark.parametrize("label", [None, "VNBusinessEntity", "Organization"])
@pytest.mark.parametrize("text,direction", [
    ("ABC sáp nhập vào doanh nghiệp tiếp nhận nào năm 2022?", "outgoing"),
    ("Tổ chức độc lập nào sáp nhập vào ABC năm 2022?", "incoming"),
    ("ABC được đơn vị nào mua lại năm 2022?", "incoming"),
])
def test_role_filter(planner, label, text, direction):
    qu, _ = adapter(planner.schema, intent="direct_relationship", hops=1,
                    mentions=[{"text": "ABC"}], expected_label=label)
    plan = planner.from_question(text, qu)
    assert plan.steps[0].direction == direction and plan.request.temporal.mode == "as_of"
    assert ControlledCypher(planner.schema, planner.settings).compile(plan).parameters["expected"] == "Organization"


def test_role_conflict(planner):
    qu, _ = adapter(planner.schema, intent="direct_relationship", hops=1,
                    mentions=[{"text": "ABC"}], expected_label="VNBusinessEntity")
    assert planner.from_question("ABC đã sáp nhập vào người nào?", qu).state != "ready"
    assert planner.from_question("Ai hoặc tổ chức nào sở hữu ABC?", qu).state != "ready"


def test_order_with_role_synonym(planner):
    qu, _ = adapter(planner.schema, intent="direct_relationship", hops=1, mentions=[{"text": "ABC"}])
    plan = planner.from_question("Doanh nghiệp mẹ của công ty con của ABC là tổ chức nào?", qu)
    assert [s.direction for s in plan.steps] == ["incoming", "outgoing"]



@pytest.mark.parametrize("enabled", [True, False])
@pytest.mark.parametrize("available", [True, False])
def test_flag_and_snapshot(planner, enabled, available, monkeypatch):
    from vnbizgraph.chatbot import analytics
    from vnbizgraph.chatbot.semantic_trace import capture_semantics

    metrics = {"largest_component_size": 7, "average_shortest_path_lcc": 2.5} if available else {}
    monkeypatch.setattr(analytics, "_load_results", lambda: ({"snapshot": "example", "structural_metrics": metrics}, []))
    qu, model = adapter(planner.schema, intent="network_metrics")
    graph = Mock()
    graph.entity_directory.return_value = []
    settings = planner.settings.model_copy(update={"snapshot_analytics_answers": enabled})
    app = GraphRAGOrchestrator(graph, settings, model=model)
    with capture_semantics() as trace:
        result = app.answer(f"Đường đi trung bình trong {LCC} là bao nhiêu?")
    if enabled and available:
        assert "7 nút" in result.answer.text and "2,5 bước" in result.answer.text and LCC in result.answer.text
    else:
        assert result.answer.status == "deferred_analytics"
    assert trace[-1]["compiled"] is False
    graph._read.assert_not_called()
    model.generate_json.assert_called_once()


@pytest.mark.parametrize("query,status", [
    ("Top 2 tổ chức theo PageRank giảm dần", "success"),
    ("Top 2 nút theo PageRank trên mạng vô hướng", "deferred_analytics"),
    ("Top 2 nút theo bậc vào", "deferred_analytics"),
    ("Top 2 nút theo số láng giềng phân biệt", "success"),
    ("Top 2 nút theo số láng giềng phân biệt trong thành phần liên thông lớn nhất", "deferred_analytics"),
    ("Đường kính của thành phần liên thông lớn nhất?", "success"),
    ("Đường kính của toàn mạng?", "deferred_analytics"),
    ("Hệ số phân cụm của đồ thị có hướng?", "deferred_analytics"),
    ("Tính betweenness centrality của mạng", "deferred_analytics"),
])
def test_projection_and_metric(planner, query, status):
    qu, _ = adapter(planner.schema, intent="network_metrics", expected_label="VNBusinessEntity")
    req = qu.interpret(query)
    if "tổ chức" in query:
        assert req.expected_label == "Organization"
    assert answer_analytics(req).status == status


def test_trace_is_optional_and_redacted(planner):
    from vnbizgraph.chatbot.semantic_trace import capture_semantics

    qu, model = adapter(planner.schema, intent="direct_relationship", hops=1,
                        mentions=[{"text": "ABC"}], expected_label="VNBusinessEntity")
    text = "ABC sáp nhập vào tổ chức tiếp nhận nào năm 2024?"
    before = planner.from_question(text, qu)
    with capture_semantics() as trace:
        assert planner.from_question(text, qu) == before
    assert model.generate_json.call_count == 2 and "ABC" not in str(trace)
    assert trace[0]["fields"]["expected_label"] == "VNBusinessEntity"
    assert trace[-2]["fields"]["expected_label"] == "Organization"
    assert trace[-2]["fields"]["years"] == ["2024"]
    assert trace[-1]["steps"][0]["direction"] == "outgoing"
    qu, _ = adapter(planner.schema, analytics=["private-token"])
    with capture_semantics() as error, pytest.raises(InterpretationError):
        qu.interpret(text)
    assert "private-token" not in str(error) and error[-1]["locations"][0]["path"] == ["analytics"]


def test_count_parent_target(planner):
    qu, _ = adapter(planner.schema, intent="aggregation", aggregation="count", hops=1,
                    mentions=[{"text": "ABC", "label": "VNBusinessEntity"}], expected_label="VNBusinessEntity")
    plan = planner.from_question("Có bao nhiêu công ty mẹ của ABC?", qu)
    assert plan.request.expected_label == "Organization" and plan.count_target == "target"



def test_path_bound_integrity(planner):
    text = "Tìm đường giữa ABC và DEF qua tối đa 2 bước"
    u, links = planner.link_mentions(request("path_search", ["ABC", "DEF"]), text)
    assert planner.plan_linked(u, (links[0], links[0]), text).state != "ready"
    assert planner.plan_linked(u, links[:1], text).state != "ready"
    assert planner.plan(request("path_search", ["ABC", "DEF"], hops=1), text).state != "ready"
    assert planner.plan(request("path_search", ["ABC", "DEF"]), "Tìm đường từ ABC?").state != "ready"


def test_alias_metric_and_role_controls(planner):
    qu, _ = adapter(planner.schema, intent="direct_relationship", hops=1,
                    mentions=[{"text": "PageRank"}], relationship_hints=["FOUNDED"])
    u = qu.interpret("Cá nhân chủ chốt nào sáng lập “PageRank”?")
    assert u.expected_label == "Person" and not u.analytics and u.mentions[0].text == "PageRank"
    qu, _ = adapter(planner.schema, intent="direct_relationship", hops=1,
                    mentions=[{"text": "DEF"}, {"text": "ABC"}], relationship_hints=["FOUNDED"])
    plan = planner.from_question("DEF có sáng lập ABC không?", qu)
    assert plan.request.asks_existence and plan.request.expected_label is None and plan.template == "neighbors"


def test_snapshot_read_only():
    import os
    if os.getenv("CHATBOT_LIVE_TESTS") != "1":
        pytest.skip("requires local Neo4j")
    from vnbizgraph.chatbot.config import Settings
    from vnbizgraph.chatbot.database import GraphConnection
    from test_chatbot_orchestrator import draft

    settings = Settings(snapshot_analytics_answers=True)
    model = Mock()
    with GraphConnection(settings) as graph:
        app = GraphRAGOrchestrator(graph, settings, model=model)
        a, b = "Alain Kittler", "The Society Management"
        model.generate_json.return_value = draft("path_search", [a, b], hops=2)
        reference = graph._read(
            "MATCH p=(:Person {name:$a})-[*1..2]-(:Organization {name:$b}) "
            "WHERE all(r IN relationships(p) WHERE r.dataset='vnbizgraph') "
            "RETURN [r IN relationships(p) | r.id] AS edges LIMIT 10", {"a": a, "b": b})
        assert len(reference) == 1 and len(reference[0]["edges"]) == 2
        for text in (f"{a} và {b} có liên hệ gì với nhau qua tối đa 2 bước?",
                     f"{a} và {b} có liên hệ gì với nhau tối đa 2 bước?",
                     f"Tìm đường đi giữa {a} và {b} trong tối đa 2 bước?"):
            result = app.run(text)
            assert result.status == "success" and result.plan.max_hops == 2
            assert [list(p["relationships"]) for p in result.retrieval.paths] == [reference[0]["edges"]]
        model.generate_json.return_value = dict(draft("direct_relationship", ["VinES"], hops=1),
                                                expected_label="VNBusinessEntity")
        result = app.run("VinES đã sáp nhập vào doanh nghiệp tiếp nhận nào?")
        targets = graph._read("MATCH (:Organization {name:$a})-[:MERGED_INTO]->(b:Organization) "
                              "RETURN b.id AS id LIMIT 10", {"a": "VinES"})
        assert targets and {r["id"] for r in targets} == {p["nodes"][-1] for p in result.retrieval.paths}
        assert app.compiler.compile(result.plan).parameters["expected"] == "Organization"
        model.generate_json.return_value = draft("network_metrics")
        result = app.answer(f"Đường đi trung bình trong {LCC} là bao nhiêu?")
        assert "4,704" in result.answer.text and "1562" in result.answer.text and LCC in result.answer.text
        assert result.execution.compiled is None
