from unittest.mock import Mock

import pytest

from test_chatbot_planning import planner, request
from test_chatbot_understanding import adapter
from vnbizgraph.chatbot.cypher import ControlledCypher
from vnbizgraph.chatbot.schema import SchemaManager


@pytest.mark.parametrize("question,mention,label,rel", [
    ("Co bao nhieu nut thuoc loai Person trong do thi?", "nut", "Person", []),
    ("Đếm các công ty mẹ trong toàn bộ mạng doanh nghiệp.", "các công ty mẹ", "Organization", ["SUBSIDIARY_OF"]),
    ("Đếm thực thể nhãn Organization", "Organization", "Organization", []),
])
def test_global_count_discards_population_mentions(question, mention, label, rel):
    u,_ = adapter(SchemaManager.load(), intent="aggregation", mentions=[{"text":mention}], aggregation="count")
    result = u.interpret(question)
    assert not result.mentions and result.expected_label == label and result.relationship_hints == rel


def test_preserve_restricting_name(planner):
    u,_ = adapter(planner.schema, intent="aggregation", mentions=[{"text":"ABC"}], aggregation="count")
    result=u.interpret("Đếm các công ty con của ABC")
    assert [m.text for m in result.mentions] == ["ABC"]


@pytest.mark.parametrize("question,number,time", [
    ("Họ đang giữ chức vụ nào?", "plural", "current"),
    ("Công ty đó từng mua lại ai?", "singular", "historical"),
    ("Những người ấy có liên quan gì?", "plural", "unspecified"),
])
def test_context_reference_is_structured(planner,question,number,time):
    u,model=adapter(planner.schema)
    req=u.interpret(question)
    assert req.context_references[0].number == number and req.temporal.mode == time and not req.mentions
    graph=Mock()
    result=ControlledCypher(planner.schema,planner.settings).execute(graph,planner.plan(req,question))
    assert result.clarification_kind=="missing_reference" and req.context_references[0].text in result.reason
    graph._read.assert_not_called()
    model.generate_json.assert_not_called()


@pytest.mark.parametrize("phrase,hops", [("có liên hệ gì với nhau",3),("có quan hệ trực tiếp không",1)])
def test_connection_uses_resolved_endpoints_and_explicit_depth(planner,phrase,hops):
    u,_=adapter(planner.schema,intent="direct_relationship",mentions=[{"text":"ABC"},{"text":"DEF"}],hops=1)
    p=planner.from_question(f"ABC và DEF {phrase}?",u)
    assert p.entity_ids==("ABC","DEF") and p.template=="bounded_path" and p.max_hops==hops
    assert f"[*1..{hops}]" in ControlledCypher(planner.schema,planner.settings).compile(p).statement


def test_incompatible_path_count_draft(planner):
    u,_=adapter(planner.schema,intent="path_search",mentions=[{"text":"ABC"},{"text":"DEF"}],aggregation="count",hops=2)
    q="Có bao nhiêu đường đi tối đa 2 bước từ ABC đến DEF?"
    p=planner.from_question(q,u)
    assert p.request.intent=="aggregation" and p.count_target=="path"
    graph=Mock()
    graph._read.return_value=[dict(over_budget=True,value=11,unknown=0)]
    result=ControlledCypher(planner.schema,planner.settings).execute(graph,p)
    assert result.status=="resource_limit" and result.aggregation is None


@pytest.mark.parametrize("suffix,status", [("","clarification_required"),("đúng 2 bước","unsupported_operation"),
                                           ("tối đa 9 bước","clarification_required"),("theo chiều mua lại","unsupported_operation")])
def test_path_count_never_broadens(planner,suffix,status):
    q=f"Đếm các đường đi từ ABC tới DEF {suffix}?"
    req=request("aggregation",["ABC","DEF"],aggregation="count")
    p=planner.plan(req,q)
    graph=Mock()
    assert ControlledCypher(planner.schema,planner.settings).execute(graph,p).status==status
    graph._read.assert_not_called()
