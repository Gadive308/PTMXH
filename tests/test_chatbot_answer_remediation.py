"""Regression for event occurrence, identity prompts and bound/global role counts."""
import pytest

from test_chatbot_orchestrator import core, draft
from vnbizgraph.chatbot.contracts import EvidenceItem
from vnbizgraph.chatbot.cypher import _temporal
from vnbizgraph.chatbot.temporal_evidence import ObservationTime
from vnbizgraph.chatbot.understanding import Temporal


@pytest.mark.parametrize("question,intent", [
    ("AX là tổ chức nào?", "entity_info"),
    ("Trong đồ thị này, ABC Việt Nam là công ty nào?", "direct_relationship"),
    ("Jan Baker la ai?", "ambiguous"),
])
def test_subject_lookup_without_model_hop(core, question, intent):
    app, graph, model = core
    name = "ABC Việt Nam" if "Việt" in question else "Jan Baker" if "Baker" in question else "AX"
    model.generate_json.return_value = draft(intent, [name], hops=1)
    graph._read.return_value = []
    result = app.run(question)
    assert result.understanding.intent == "entity_info" and result.understanding.hops is None
    assert result.understanding.mentions[0].text == name
    if name == "AX":
        assert result.retrieval.clarification_kind == "ambiguous_entity"
    else:
        assert result.plan.template == "entity_by_id" and result.execution.compiled


@pytest.mark.parametrize("question,side", [
    ("Có bao nhiêu công ty con riêng biệt được ghi nhận trong mạng?", "source"),
    ("Trong đồ thị này, có bao nhiêu công ty mẹ được thống kê?", "target"),
    ("Dem cac cong ty con khac nhau tren toan bo mang.", "source"),
])
def test_global_role_drops_spurious_model_mentions(core, question, side):
    app, graph, model = core
    model.generate_json.return_value = dict(draft("aggregation", ["cong ty", "con"], ["SUBSIDIARY_OF"], 1),
                                            aggregation="count")
    graph._read.return_value = [{"value": 7, "unknown": 0}]
    result = app.run(question)
    assert result.plan.entity_ids == () and result.plan.count_target == side
    assert result.retrieval.aggregation == {"count": 7}


@pytest.mark.parametrize("mentions", [[], ["ABC"]])
def test_scoped_role_never_becomes_global(core, mentions):
    app, graph, model = core
    model.generate_json.return_value = dict(draft("aggregation", mentions, ["SUBSIDIARY_OF"], 1), aggregation="count")
    graph._read.return_value = [{"value": 3, "unknown": 0}]
    result = app.run("Có bao nhiêu công ty con của ABC?")
    if mentions:
        assert result.plan.entity_ids == ("org-1",) and result.plan.count_target == "source"
        assert result.retrieval.aggregation == {"count": 3}
    else:
        assert result.status == "clarification_required"
        graph._read.assert_not_called()


@pytest.mark.parametrize("kind,mode,phrase,year,expected", [
    ("FOUNDED", "historical", "từng", None, "supported"),
    ("ACQUIRED", "historical", "đã từng", None, "supported"),
    ("FOUNDED", "before", "trước năm 2001", None, "uncertain"),
    ("FOUNDED", "as_of", "năm 2010", None, "uncertain"),
    ("FOUNDED", "historical", "từng", "2999", "uncertain"),
    ("CEO_OF", "historical", "từng", None, "uncertain"),
    ("CHAIRPERSON_OF", "current", "đương nhiệm", None, "uncertain"),
    ("OWNS", "historical", "trước đây", None, "uncertain"),
])
def test_undated_occurrence_does_not_prove_tenure_or_date(kind, mode, phrase, year, expected):
    t = Temporal(mode=mode, phrase=phrase)
    item = EvidenceItem("e", "r", "source", "excerpt", attributes={"event_year": year})
    verdict = ObservationTime().evaluate(t, item, {"id":"r", "type":kind, "event_year":year})
    assert verdict.verdict == expected
    params = {}
    predicate = _temporal(t, params)
    if mode == "historical":
        assert "type(r) IN $occurrences" in predicate and "r.event_year IS NULL" in predicate
        assert (kind in params["occurrences"]) == (kind in ("FOUNDED", "ACQUIRED"))
    else:
        assert "occurrences" not in params


@pytest.mark.parametrize("when,mode,clarify", [
    ("vào 2010", "as_of", False),
    ("trước năm 2010", "before", False),
    ("trong thập niên 1990", "historical", True),
    ("ba năm trước", "historical", True),
    ("trong tháng 3 năm 2010", "as_of", True),
])
def test_past_event_does_not_erase_a_more_specific_time(core, when, mode, clarify):
    app, graph, model = core
    model.generate_json.return_value = draft("direct_relationship", ["ABC"], ["FOUNDED"], 1)
    graph._read.return_value = []
    result = app.run(f"Ai từng sáng lập ABC {when}?")
    assert result.understanding.temporal.mode == mode
    if clarify:
        assert result.status == "clarification_required"
        graph._read.assert_not_called()
    else:
        assert result.execution.compiled.parameters["year"] == 2010
        assert "occurrences" not in result.execution.compiled.parameters
