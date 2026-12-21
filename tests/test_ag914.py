"""Grounding controls for adaptive rendering, independent of the development cases."""
from dataclasses import replace
import json
from types import SimpleNamespace as NS
from unittest.mock import Mock

import pytest

from test_chatbot_analytics import req
from test_chatbot_answers import parallel_result
from test_chatbot_context import relation_result
from test_chatbot_orchestrator import core, draft
from vnbizgraph.chatbot.analytics import answer_analytics
from vnbizgraph.chatbot.answers import HybridAnswerGenerator, INSTRUCTIONS
from vnbizgraph.chatbot.config import Settings
from vnbizgraph.chatbot.context_budget import BoundedContextManager
from vnbizgraph.chatbot.cypher import Execution, Retrieval
from vnbizgraph.chatbot.service import ChatbotService


def render(result, model=None):
    result.context = BoundedContextManager(Settings()).prepare(result, system_instructions=INSTRUCTIONS)
    return HybridAnswerGenerator(model, prefer_deterministic=True).generate(result)


def test_direct_and_typed_are_complete_when_model_fails():
    for template in ("neighbors", "typed_path"):
        result = parallel_result(template, ["An", "Bình", "Chi"], ["2012", "2013", "2014"])
        model = Mock()
        a = render(result, model)
        model.answer_chat.assert_called_once()
        assert a.status == "success" and a.method == "fallback"
        assert len(a.citations) == len(a.claims) == (3 if template == "neighbors" else 4)
        assert a.coverage.answered_paths == (0, 1, 2)
        assert all(a.text.count(c.text) == 1 for c in a.claims)
        assert all(a.text.count(w) == 1 for w in a.qualifications)
        assert all(y in a.text for y in ("2012", "2013", "2014"))


@pytest.mark.parametrize("change", ["invent", "number", "citation", "reverse", "entity", "time", "cause"])
def test_adversarial_path_falls_back(change):
    r = relation_result(2)
    r.plan.template = "bounded_path"
    r.retrieval.relationships[0]["event_year"] = "2020"
    model = Mock()

    def attack(messages, schema, limit):
        values = {k:v["enum"][0] for k,v in schema["properties"].items()}
        first = values["buoc_1"]
        values["buoc_1"] = {
            "invent": first + " Tập đoàn có 5 chi nhánh.",
            "number": first.replace("2020", "2021"),
            "citation": first.replace("[1]", "[2]"),
            "reverse": first.replace("Công ty 1", "X").replace("Công ty 0", "Công ty 1").replace("X", "Công ty 0"),
            "entity": first.replace("Công ty 1", "An Bình"),
            "time": first.replace(" vào năm 2020", ""),
            "cause": first + " Vì vậy công ty này kiểm soát công ty kia.",
        }[change]
        assert first != values["buoc_1"]
        return dict(done=True, done_reason="stop", prompt_eval_count=10, eval_count=30,
                    message=dict(content=json.dumps(values)))

    model.answer_chat.side_effect = attack
    answer = render(r, model)
    assert (answer.method, answer.validation) == ("fallback", "ungrounded_clause")
    assert answer.answer_model_calls == 1
    assert [c.entity_ids for c in answer.claims] == [("N1", "N0"), ("N2", "N1")]
    assert answer.cited_evidence_ids == ("E0", "E1")
    assert "2020 [1]" in answer.text and "Đường đi qua Công ty 1." in answer.text
    assert not any(bad in answer.text for bad in ("2021", "An Bình", "kiểm soát", "chi nhánh"))


@pytest.mark.parametrize("error", ["missing", "temporal", "direction", "predicate", "item"])
def test_inconsistent_evidence_or_plan_never_authorizes_fact(error):
    r = relation_result(1)
    r.plan.template = "neighbors"
    ref, = r.evidence.references
    if error == "missing":
        r.evidence = replace(r.evidence, references=())
    elif error == "temporal":
        r.evidence = replace(r.evidence, references=(replace(ref, temporal=replace(ref.temporal, evidence_id="bad")),))
    elif error == "item":
        r.evidence = replace(r.evidence, selected=(replace(r.evidence.selected[0], relationship_id="bad"),))
    else:
        r.plan.steps = [NS(relationship="FOUNDED" if error == "predicate" else "CEO_OF",
                           direction="outgoing" if error == "direction" else "incoming")]
    a = render(r)
    assert a.status == "insufficient_evidence" and not a.claims and not a.citations


def test_incomplete_and_uncertain():
    r = parallel_result("neighbors", ["An", "Bình"], [None, None])
    r.plan.limit = 2
    a = render(r)
    assert a.status == "resource_limit" and len(a.citations) == 2 and a.coverage.row_limit
    assert a.limitations == () and "Giới hạn" not in a.text and "Truy xuất" not in a.text
    r.plan.limit = 100
    r.evidence = replace(r.evidence, references=r.evidence.references[:1])
    a = render(r)
    assert a.status == "insufficient_evidence" and a.coverage.answered_paths == (0,) and a.limitations == ()
    r = relation_result(2, uncertain=True)
    r.plan.template = "bounded_path"
    r.evidence = replace(r.evidence, issues=(NS(kind="temporal_conflict", relationship_id="R0"),))
    a = render(r)
    assert a.status == "insufficient_temporal_evidence"
    assert "mâu thuẫn" not in a.text and "hiện nay" not in a.text and "Đường đi qua" not in a.text and not a.answer_model_calls


def test_ambiguous_service_never_chooses_entity(core):
    app, graph, model = core
    model.generate_json.return_value = draft("entity_info", ["AX"])
    answer = ChatbotService(app).ask("example", "AX là gì?").answer
    assert answer.status == "ambiguous_entity" and not answer.claims
    model.answer_chat.assert_not_called()


@pytest.mark.parametrize("role,phrase", [("BOARD_MEMBER_OF", "hội đồng quản trị"), ("CEO_OF", "tổng giám đốc")])
def test_count_is_grounded_in_distinct_unit_and_anchor(role, phrase):
    r = relation_result(1)
    r.plan = NS(template="aggregate", count_target="source", entity_ids=("N0",),
                max_hops=1, path_direction=None, links=[NS(resolved=NS(name="An Bình", id="N0"))],
                steps=[NS(direction="incoming", relationship=role)],
                request=NS(expected_label="Person", relationship_hints=[role]))
    r.execution = Execution(Retrieval("success", aggregation={"count": 3}), None, 0, 0)
    answer = render(r)
    assert "3 người" in answer.text and "An Bình" in answer.text and phrase in answer.text
    assert answer.claims[0].count == 3 and answer.claims[0].count_unit == "source"
    assert not answer.citations and not answer.answer_model_calls


def test_metric_scope_meaning_and_no_proxy():
    rank = req("ranking", ["pagerank"], "descending", 2, "Person")
    a = answer_analytics(rank)
    assert "2 cá nhân" in a.text and "PageRank" in a.text
    assert "không xác nhận" not in a.text and "toàn mạng" not in a.text
    degree = req("ranking", ["degree"], "descending", 2)
    a = answer_analytics(degree.model_copy(update={"degree_definition":"distinct_neighbors"}))
    assert "láng giềng phân biệt" in a.text
    assert answer_analytics(degree.model_copy(update={"degree_definition":"out_degree"})).status == "deferred_analytics"
    a = answer_analytics(req("network_metrics", ["average_path_length"]))
    assert "thành phần liên thông lớn nhất" in a.text and "bước" in a.text
    assert "không xét chiều" not in a.text


def test_bounded_shared_prefix_is_cited_once_and_omission_visible():
    r = parallel_result("bounded_path", ["An", "Bình", "Chi"], [None] * 3)
    a = render(r)
    assert a.status == "resource_limit" and a.coverage.answered_paths == (0, 1)
    assert a.text.count("[1]") == 1 and "Minh họa 2 đường" in a.text
    assert a.cited_evidence_ids == ("E0", "E2", "E3")
    assert all("  " + c.text in a.text for c in a.claims[1:])
