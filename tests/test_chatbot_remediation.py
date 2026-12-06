from unittest.mock import Mock
import os

import pytest

from test_chatbot_planning import planner, request
from test_chatbot_understanding import adapter
from vnbizgraph.chatbot.config import Settings
from vnbizgraph.chatbot.cypher import ControlledCypher
from vnbizgraph.chatbot.database import GraphConnection
from vnbizgraph.chatbot.entity_linking import EntityLinker
from vnbizgraph.chatbot.query_planning import QueryPlanner
from vnbizgraph.chatbot.schema import SchemaManager
from vnbizgraph.chatbot.understanding import Mention


def test_qualified_names_cover_prefix_suffix_and_multiple_referents():
    graph = Mock()
    graph.entity_directory.return_value = [
        dict(id="1", name="Nova", labels=["Organization"], aliases=[]),
        dict(id="2", name="Chi nhánh miền Bắc", labels=["Organization"], aliases=["Nova Bắc"]),
        dict(id="3", name="Chi nhánh miền Nam", labels=["Organization"], aliases=["Nova Nam"])]
    linker = EntityLinker(graph, Settings())
    for short in ("Nova", "Bắc"):
        plan = QueryPlanner(linker, SchemaManager.load(), Settings()).plan(
            request("entity_info", [short]), "Hồ sơ Nova Bắc?")
        assert plan.request.mentions[0].text == "Nova Bắc" and plan.entity_ids == ("2",)
    req = request("entity_info", ["Nova"])
    assert linker.qualify_mentions(req, "So sánh Nova Bắc và Nova Nam").clarification
    assert linker.qualify_mentions(req, "Thông tin Nova?").mentions == req.mentions


@pytest.mark.parametrize("wording,target", [
    ("Đếm số công ty mẹ trong đồ thị", "target"),
    ("Trong mạng có bao nhiêu công ty con?", "source"),
    ("Đếm các cạnh công ty con", "relationship"),
    ("Có bao nhiêu tổ chức tham gia quan hệ trong nhóm công ty mẹ và công ty con?", None)])
def test_count_unit_and_directed_label_filter(planner, wording, target):
    req = request("aggregation", hints=["SUBSIDIARY_OF"], expected_label="Organization", aggregation="count")
    plan = planner.plan(req, wording)
    assert plan.count_target == target
    if target is None:
        assert plan.state == "clarification"
    else:
        text = ControlledCypher(planner.schema, planner.settings).compile(plan).statement
        assert "DISTINCT CASE" in text and "UNWIND nodes" not in text
        assert {"source": "startNode(", "target": "endNode(", "relationship": "last(relationships(p)).id"}[target] in text


def test_count_complete_bounded_paths(planner):
    req = request("aggregation", ["ABC","DEF"], aggregation="count", hops=2)
    plan = planner.plan(req, "Có bao nhiêu đường đi từ ABC tới DEF trong 2 bước?")
    query = ControlledCypher(planner.schema, planner.settings).compile(plan)
    assert plan.count_target == "path" and "[*1..2]" in query.statement and "THEN p END" in query.statement


@pytest.mark.parametrize("phrase,unit", [("Có bao nhiêu doanh nghiệp đã thâu tóm công ty khác?", "source"),
                                         ("Đếm số tổ chức được thâu tóm", "target")])
def test_aggregate_active_and_passive_roles(planner, phrase, unit):
    req = request("aggregation", hints=["ACQUIRED"], expected_label="Organization", aggregation="count")
    assert planner.plan(req, phrase).count_target == unit


def test_count_untyped_edges_stays_in_snapshot(planner):
    plan = planner.plan(request("aggregation", aggregation="count"), "Đếm các cạnh trong mạng")
    query = ControlledCypher(planner.schema, planner.settings).compile(plan)
    assert plan.count_target == "relationship" and plan.max_hops == 1
    assert "dataset='vnbizgraph'" in query.statement and query.parameters["patterns"]


@pytest.mark.parametrize("question,direction", [
    ("ABC thâu tóm công ty nào?", "outgoing"),
    ("Đơn vị nào mua lại ABC?", "incoming"),
    ("ABC từng được thâu tóm bởi công ty nào?", "incoming")])
def test_acquisition_voice(planner, question, direction):
    plan = planner.plan(request("direct_relationship", ["ABC"], ["ACQUIRED"], hops=1), question)
    assert plan.state == "ready" and plan.steps[0].direction == direction


def test_board_paraphrase_and_question_word():
    interpreter, _ = adapter(SchemaManager.load(), intent="direct_relationship", hops=1,
                             mentions=[{"text":"ai"},{"text":"ABC"}])
    req = interpreter.interpret("Những ai giữ ghế trong HĐQT của ABC?")
    assert req.relationship_hints == ["BOARD_MEMBER_OF"] and [m.text for m in req.mentions] == ["ABC"]


def test_existence_separates_no_evidence_from_negative(planner):
    question = "DEF là tổng giám đốc của ABC phải không?"
    u, _ = adapter(planner.schema, intent="direct_relationship", mentions=[{"text":"DEF"},{"text":"ABC"}],
                   expected_label="Person", hops=1)
    plan = planner.plan(u.interpret(question), question)
    assert plan.request.asks_existence and plan.request.expected_label is None
    graph = Mock()
    graph._read.return_value = []
    result = ControlledCypher(planner.schema, planner.settings).execute(graph, plan)
    assert result.status == "empty" and result.existence == "unknown" and result.reason


def test_scope_only_recovery_cannot_authorize_graph_read():
    u, model = adapter(SchemaManager.load(), intent="multi_hop", clarification="Không thuộc lĩnh vực này")
    draft = model.generate_json.side_effect
    model.generate_json.side_effect = lambda prompt, cls: (
        cls(in_scope=False) if "in_scope" in cls.model_fields else draft(prompt, cls))
    req = u.interpret("Tìm nghiệm của đa thức bậc ba.")
    assert req.intent == "out_of_scope" and not req.mentions and model.generate_json.call_count == 2


def test_exact_name_with_conflicting_label_cannot_fall_back_to_fuzzy():
    graph = Mock()
    graph.entity_directory.return_value = [
        dict(id="a", name="Delta Nord", labels=["Organization"], aliases=[]),
        dict(id="b", name="Delta Norte", labels=["Person"], aliases=[])]
    linker = EntityLinker(graph, Settings(fuzzy_threshold=70))
    assert linker.link(Mention(text="Delta Nord", label="Person")).status == "not_found"


@pytest.mark.skipif(os.getenv("CHATBOT_LIVE_TESTS") != "1", reason="requires local Neo4j")
def test_live_parent_and_child_counts_match_independent_reference():
    settings, schema = Settings.load(), SchemaManager.load()
    with GraphConnection(settings) as graph:
        planner = QueryPlanner(EntityLinker(graph, settings), schema, settings)
        engine = ControlledCypher(schema, settings)
        independent = graph._read("MATCH (child:Organization)-[r:SUBSIDIARY_OF]->(parent:Organization) "
                                  "WHERE r.dataset='vnbizgraph' RETURN count(DISTINCT parent) AS parents, "
                                  "count(DISTINCT child) AS children, count(DISTINCT r) AS edges", {})[0]
        req = request("aggregation", hints=["SUBSIDIARY_OF"], aggregation="count", expected_label="Organization")
        for question, key in [("Có bao nhiêu tổ chức là công ty mẹ của doanh nghiệp khác?", "parents"),
                              ("Đếm số công ty con trong đồ thị", "children"),
                              ("Có bao nhiêu cạnh công ty con trong đồ thị?", "edges")]:
            plan = planner.plan(req, question)
            result = engine.execute(graph, plan)
            assert result.status == "success" and result.aggregation == {"count": independent[key]}
            print(key, plan.count_target, result.aggregation["count"], independent[key])


@pytest.mark.skipif(os.getenv("CHATBOT_LIVE_TESTS") != "1", reason="requires local Neo4j")
def test_live_structured_path_count_includes_parallel_edges():
    settings, schema = Settings.load(), SchemaManager.load()
    names = ["Thai Vietjet", "Hồ Ngọc Yến Phương"]
    with GraphConnection(settings) as graph:
        planner = QueryPlanner(EntityLinker(graph, settings), schema, settings)
        req = request("aggregation", names, aggregation="count", hops=2)
        plan = planner.plan(req, f"Đếm các đường đi từ {names[0]} tới {names[1]} trong tối đa 2 bước")
        reference = graph._read("MATCH route=(:Organization {name:$a})-[*1..2]-(:Person {name:$b}) "
                                "WHERE all(e IN relationships(route) WHERE e.dataset='vnbizgraph') "
                                "RETURN count(DISTINCT [e IN relationships(route) | e.id]) AS count",
                                dict(a=names[0], b=names[1]))[0]
        result = ControlledCypher(schema, settings).execute(graph, plan)
        assert plan.count_target == "path" and result.status == "success"
        assert result.aggregation == reference
        print(plan.count_target, result.aggregation, reference)
