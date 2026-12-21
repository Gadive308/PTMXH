"""Linguistic contrasts through the normal validator, planner and read compiler."""
from unittest.mock import Mock

import pytest
from pydantic import ValidationError

from test_chatbot_orchestrator import core, draft
from test_chatbot_answers import generate
from test_chatbot_context import relation_result
from test_chatbot_planning import planner, request
from test_chatbot_understanding import adapter
from vnbizgraph.chatbot.cypher import ControlledCypher
from vnbizgraph.chatbot.service import ChatbotService
from vnbizgraph.chatbot.session import SessionResolver
from vnbizgraph.chatbot.understanding import InterpretationError


def interpret(planner, question, name="ABC", **overrides):
    fields = dict(intent="direct_relationship", mentions=[{"text": name}], hops=1)
    interpreter, model = adapter(planner.schema, **(fields | overrides))
    plan = planner.from_question(question, interpreter)
    model.generate_json.assert_called_once()
    return plan


@pytest.mark.parametrize("text,role,direction", [
    ("ABC   truc thuoc tap doan nao?", "SUBSIDIARY_OF", "outgoing"),
    ("ABC là đơn vị thành viên của công ty nào?", "MEMBER_COMPANY_OF", "outgoing"),
    ("Doanh nghiệp nào là thành viên của ABC?", "MEMBER_COMPANY_OF", "incoming"),
    ("ABC được niêm yết ở đâu?", "LISTED_ON", "outgoing"),
    ("Đơn vị nào sáp nhập vào ABC?", "MERGED_INTO", "incoming"),
    ("ABC đã sáp nhập vào tổ chức nào?", "MERGED_INTO", "outgoing"),
    ("ABC rút vốn khỏi doanh nghiệp nào?", "DIVESTED", "outgoing"),
    ("ABC từng mua lại cổ phần của doanh nghiệp nào?", "ACQUIRED_STAKE_IN", "outgoing"),
    ("Công ty nào mua cổ phần tại ABC?", "ACQUIRED_STAKE_IN", "incoming"),
    ("ABC được ghi nhận đã mua lại công ty nào?", "ACQUIRED", "outgoing"),
    ("Ai có phần vốn tại ABC?", "OWNS", "incoming"),
    ("Cho mình biết ai là TGĐ tại ABC?", "CEO_OF", "incoming"),
    ("Pho TGD cua ABC la ai?", "DEPUTY_CEO_OF", "incoming"),
    ("Ai là thành viên của HĐQT tại ABC?", "BOARD_MEMBER_OF", "incoming"),
])
def test_typed_roles(planner, text, role, direction):
    plan = interpret(planner, text)
    assert [(s.relationship, s.direction) for s in plan.steps] == [(role, direction)]
    assert plan.template == "neighbors"
    ControlledCypher(planner.schema, planner.settings).compile(plan)


@pytest.mark.parametrize("text,steps", [
    ("Cong ty me cua cong ty con cua ABC la don vi nao?", ["incoming", "outgoing"]),
    ("Liệt kê công ty con của công ty con của ABC", ["incoming", "incoming"]),
    ("Ai là CEO của công ty mẹ của công ty con của ABC?", ["incoming", "outgoing", "incoming"]),
])
def test_nested_scope_and_listing(planner, text, steps):
    plan = interpret(planner, text, intent="path_search", hops=2, aggregation="count")
    assert plan.template == "typed_path" and plan.request.aggregation == "none"
    assert [s.direction for s in plan.steps] == steps
    assert plan.max_hops == plan.request.hops == len(steps)
    ControlledCypher(planner.schema, planner.settings).compile(plan)


def test_agent_clause_and_reference_are_distinct(planner):
    text = "Công ty con của tổ chức do DEF sáng lập là công ty nào?"
    assert not SessionResolver().resolve(text, ()).clarification
    plan = interpret(planner, text, "DEF")
    assert [(s.relationship, s.direction) for s in plan.steps] == [
        ("FOUNDED", "outgoing"), ("SUBSIDIARY_OF", "incoming")]
    for text in ("Tổ chức đó do ai sáng lập?", "Cong ty do da mua lai cong ty nao?"):
        assert SessionResolver().resolve(text, ()).clarification


def test_repeated_step_limit(planner):
    plan = interpret(planner, "Công ty mẹ của " * 4 + "ABC?")
    assert plan.state == "clarification" and not plan.steps


def test_list_count_and_unsupported_aggregate(planner):
    fields = dict(mentions=[{"text": "ABC", "label": "Organization"}], expected_label="Organization")
    listing = interpret(planner, "Liệt kê các thành viên HĐQT của ABC", aggregation="count", **fields)
    count = interpret(planner, "ABC có bao nhiêu thành viên HĐQT?", **fields)
    assert listing.request.aggregation == "none" and listing.template == "neighbors"
    assert count.request.expected_label == "Person" and count.count_target == "source"
    assert count.request.intent == "aggregation"
    with pytest.raises(ValidationError):
        request("multi_hop", ["ABC"], ["FOUNDED", "CEO_OF"], hops=2, aggregation="count")
    with pytest.raises(InterpretationError):
        interpret(planner, "Ai là CEO của ABC?", aggregation="average")


@pytest.mark.parametrize("wording", ["ABC codeshare với hãng nào?", "ABC có mấy đối tác liên danh chuyến bay?"])
def test_symmetric_only_for_codeshares(planner, wording):
    plan = interpret(planner, wording, expected_label="Organization")
    engine = ControlledCypher(planner.schema, planner.settings)
    statement = engine.compile(plan).statement
    assert "-[r0]-(" in statement and plan.steps[0].direction == "both"
    if "mấy" in wording:
        assert "DISTINCT CASE WHEN supported THEN n.id" in statement
    else:
        assert "source:startNode(r).id" in statement
    other = interpret(planner, "ABC sáp nhập vào doanh nghiệp nào?")
    forged = other.steps[0].model_copy(update={"direction": "both"})
    graph = Mock()
    assert engine.execute(graph, other.model_copy(update={"steps": (forged,)})).status == "invalid_plan"
    graph._read.assert_not_called()


@pytest.mark.parametrize("q,choices", [
    ("Ai đang quản lý ABC?", ("CEO", "HĐQT")),
    ("ABC trực thuộc ai điều hành?", ("công ty mẹ", "cá nhân")),
])
def test_targeted_clarification_is_public_and_stops_before_read(core, q, choices):
    app, graph, model = core
    model.generate_json.return_value = draft("direct_relationship", ["ABC"], hops=1)
    answer = ChatbotService(app).ask("one", q).answer
    assert all(word in answer.text for word in choices)
    assert not answer.claims
    graph._read.assert_not_called()


def test_identity_prefix_and_generic_target(planner):
    assert interpret(planner, "Cho mình biết thông tin về ABC.").template == "entity_by_id"
    plan = interpret(planner, "ABC đã mua cổ phần tại ngân hàng nào năm 2022?",
                     mentions=[{"text": "ABC"}, {"text": "ngân hàng"}])
    assert plan.entity_ids == ("ABC",) and plan.request.temporal.phrase == "năm 2022"
    assert plan.request.expected_label == "Organization"
    with pytest.raises(InterpretationError):
        interpret(planner, "Ai giữ chức CEO tại ABC?", temporal={"mode": "as_of", "phrase": "năm 2020"})


def test_unspecified_direction_is_not_guessed(planner):
    assert interpret(planner, "Thông tin mua cổ phần liên quan ABC?").state == "clarification"


@pytest.mark.parametrize("mention,quoted,expected", [
    ("tổ chức Sao Biển", False, "Sao Biển"),
    ("doanh nghiệp Sao Mai", False, "Sao Mai"),
    ("doanh nghiệp Sao Mai", True, "doanh nghiệp Sao Mai"),
    ("Doanh nghiệp Phú Cường", False, "Doanh nghiệp Phú Cường"),
    ("doanh nghiệp Tư nhân Hải An", False, "doanh nghiệp Tư nhân Hải An"),
    ("Công ty Cổ phần Ánh Dương", False, "Công ty Cổ phần Ánh Dương"),
])
def test_classifier_is_not_part_of_an_unquoted_proper_name(planner, mention, quoted, expected):
    subject = f"“{mention}”" if quoted else mention
    plan = interpret(planner, f"Ai giữ chức CEO ở {subject}?", name=mention)
    assert plan.request.mentions[0].text == expected
    assert plan.clarification_kind == "entity_not_found"


def test_textual_null_is_not_a_date_or_permission_to_drop_a_filter(planner):
    field = dict(temporal={"mode": "range", "phrase": "không có"})
    plain = interpret(planner, "ABC rút vốn khỏi tổ chức nào?", **field)
    assert plain.request.temporal.mode == "unspecified" and plain.request.temporal.phrase is None
    dated = interpret(planner, "ABC rút vốn khỏi tổ chức nào sau năm 2020?", **field)
    assert dated.request.temporal.mode == "after" and dated.request.temporal.phrase == "sau năm 2020"
    with pytest.raises(InterpretationError):
        interpret(planner, "ABC rút vốn khỏi tổ chức nào năm ngoái?", **field)


@pytest.mark.parametrize("relation", ["ACQUIRED", "ACQUIRED_STAKE_IN"])
def test_acquisition_scope_is_distinct_from_stake_purchase(relation):
    result = relation_result(1)
    result.retrieval.relationships[0]["type"] = relation
    answer = generate(result, native=True)
    assert answer.claims[0].relationship_type == relation
    assert "phạm vi thương vụ" not in answer.text
    assert "chưa được thẩm định độc lập" not in answer.text
