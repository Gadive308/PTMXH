"""Chat synthesis must preserve the original per-edge witnesses."""
from dataclasses import replace
import json
from unittest.mock import Mock

import pytest

from test_ag914 import render
from test_chatbot_answers import parallel_result
from test_chatbot_context import relation_result


def choose(index=0, corrupt=False):
    model = Mock()

    def chat(messages, schema, limit):
        fields = {k: v["enum"][index] for k, v in schema["properties"].items()}
        if corrupt:
            fields["buoc_1"] = fields["buoc_1"].replace("[1]", "[2]")
        return dict(done=True, done_reason="stop", prompt_eval_count=10, eval_count=30,
                    message=dict(content=json.dumps(fields)))

    model.answer_chat.side_effect = chat
    return model


def founders(names, years):
    r = parallel_result("neighbors", names, years)
    for edge in r.retrieval.relationships:
        edge["type"] = "FOUNDED"
    return r


def test_grouped_names_keep_separate_citations_and_model_voice():
    r = founders(["Nguyễn An", "Nguyễn Văn An"], [None, None])
    first, last = (render(r, choose(i)) for i in (0, -1))
    assert first.text != last.text
    for a in first, last:
        assert a.method == "model" and a.answer_model_calls == 1
        assert "Nguyễn An [1] và Nguyễn Văn An [2]" in a.text
        assert a.text.count("sáng lập") == 1
        assert [c.entity_ids for c in a.claims] == [("P0", "N0"), ("P1", "N0")]
        assert a.cited_evidence_ids == ("E2", "E3")


def test_grouped_citation_swap_rejects_whole_generation():
    r = founders(["An", "Bình"], [None, None])
    a = render(r, choose(corrupt=True))
    assert a.method == "fallback" and a.validation == "ungrounded_clause"
    assert all(c.text in a.text for c in a.claims)


def test_distinct_dates_and_unpacked_evidence_are_not_merged():
    r = founders(["An", "Bình"], ["2005", "2010"])
    a = render(r, choose())
    assert "2005 [1]" in a.text and "2010 [2]" in a.text
    r = founders(["An", "Bình"], [None, None])
    r.evidence = replace(r.evidence, selected=r.evidence.selected[:1])
    a = render(r, choose())
    assert all(c.text in a.text for c in a.claims)


def test_roles_share_only_the_organization_and_keep_individual_dates():
    r = parallel_result("neighbors", ["An", "Bình"], ["2010", "2019"])
    a = render(r, choose())
    assert "Tại Công ty 0, An giữ chức tổng giám đốc vào năm 2010 (ghi nhận lịch sử) [1]" in a.text
    assert "còn Bình giữ chức tổng giám đốc vào năm 2019 (ghi nhận lịch sử) [2]" in a.text
    assert a.text.count("Công ty 0") == 1


def test_parent_link_label_is_not_treated_as_a_verified_identity():
    r = relation_result(1, text="[[Công ty 0|Tên khác]]")
    r.retrieval.relationships[0]["type"] = "SUBSIDIARY_OF"
    a = render(r, choose())
    assert "đích liên kết" not in a.text and "đối chiếu thêm" not in a.text
    assert "Tên khác" not in a.text and len(a.citations) == 1


@pytest.mark.parametrize("reverse", [False, True])
def test_relative_clause_is_bound_to_the_correct_parent(reverse):
    r = relation_result(2)
    r.plan.template = "bounded_path"
    left, right = r.retrieval.relationships
    left.update(type="FOUNDED", source="N0", target="N1")
    right.update(type="SUBSIDIARY_OF")
    if reverse:
        right.update(source="N1", target="N2")
    a = render(r, choose())
    role = "con" if reverse else "mẹ"
    assert f"Công ty 0 sáng lập Công ty 1 [1], công ty {role} của Công ty 2 [2]." in a.text
    assert a.cited_evidence_ids == ("E0", "E1")
    right["event_year"] = "2011"
    a = render(r, choose())
    assert "2011 [2]" in a.text and all(c.text in a.text for c in a.claims)
