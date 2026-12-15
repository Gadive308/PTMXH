"""Source constraints across interpretation, planning and session boundaries."""
from dataclasses import replace
import json
import os
from unittest.mock import Mock

import pytest
from pydantic import ValidationError

from test_chatbot_orchestrator import core, draft
from test_chatbot_planning import planner, request
from test_chatbot_understanding import adapter
from vnbizgraph.chatbot.config import Settings
from vnbizgraph.chatbot.contracts import SessionEntity, SessionTurn
from vnbizgraph.chatbot.cypher import ControlledCypher
from vnbizgraph.chatbot.database import GraphConnection
from vnbizgraph.chatbot.orchestrator import GraphRAGOrchestrator
from vnbizgraph.chatbot.service import ChatbotService
from vnbizgraph.chatbot.session import SessionResolver, related_history
from vnbizgraph.chatbot.understanding import Interpretation, Temporal


def acquisition(core, suffix, mode="unspecified", phrase=None):
    app, graph, model = core
    model.generate_json.return_value = dict(draft("direct_relationship", ["ABC"], ["ACQUIRED"], 1),
                                            temporal={"mode": mode, "phrase": phrase})
    graph._read.return_value = []
    r = app.run(f"ABC đã mua lại công ty nào{suffix}?")
    model.generate_json.assert_called_once()
    return r


@pytest.mark.parametrize("suffix,mode,phrase", [
    (" gần nhất", "as_of", "không có"), (" gần nhất", "unspecified", None),
    (" mới nhất năm 2020", "range", "không có"), (" sớm nhất", "historical", None),
    (" đầu tiên", "unspecified", "đầu tiên"), (" năm ngoái", "as_of", "không có"),
    (" năm ngoái", "unspecified", None), (" từ năm 2021 đến 2018", "range", None),
    (" năm 2010 và năm 2020", "as_of", "2010"), (" trong tháng 2 năm 2019", "as_of", "2019"),
    (" quý II năm 2019", "unspecified", None), (" trong quá khứ và hiện nay", "current", "hiện nay"),
    (" trong thập niên 1990", "unspecified", None), (" vào 03/2020", "unspecified", None),
    ("", "as_of", "năm 2020"), ("", "unsupported", None),
])
def test_unresolved_time_never_reads(core, suffix, mode, phrase):
    r = acquisition(core, suffix, mode, phrase)
    assert r.status in ("clarification_required", "stage_error")
    if r.error:
        assert r.error.stage == "understanding"
    else:
        assert r.understanding.clarification and r.plan.state == "clarification" and r.execution.compiled is None
    core[1]._read.assert_not_called()


@pytest.mark.parametrize("mode,phrase", [("unspecified", None), ("as_of", "không có")])
@pytest.mark.parametrize("suffix", ["lần đầu", "trước kia", "vừa rồi", "trong thời gian qua",
                                    "mùa hè năm 2020", "vào dịp Tết", "tháng trước", "khi nào"])
def test_relative_time_or_order_cannot_be_dropped(core, suffix, mode, phrase):
    r = acquisition(core, " "+suffix, mode, phrase)
    assert r.status in ("stage_error", "clarification_required")
    core[1]._read.assert_not_called()


def test_contradictory_placeholder_cannot_authorize_unknown_modifiers(core):
    r = acquisition(core, " trong một khoảng chưa nêu rõ", "range", "không có")
    assert r.error.stage == "understanding"
    core[1]._read.assert_not_called()


@pytest.mark.parametrize("suffix,mode,marker", [
    ("trong quá khứ", "historical", "$this_year"), ("trước đây", "historical", "$this_year"),
    ("hiện nay", "current", "null AS supported"), ("năm 2017", "as_of", "= $year"),
    ("trước năm 2018", "before", "< $year"), ("sau năm 2019", "after", "> $year"),
    ("từ năm 2020", "since", ">= $year"), ("đến năm 2021", "until", "<= $year"),
    ("từ năm 2017 đến năm 2022", "range", "<= $end_year"),
])
def test_explicit_time_survives_malformed_draft(core, suffix, mode, marker):
    r = acquisition(core, " "+suffix, "historical", "không có")
    assert r.understanding.temporal == Temporal(mode=mode, phrase=suffix)
    assert r.plan.request.temporal == r.understanding.temporal
    assert marker in r.execution.compiled.statement and r.plan.steps[0].direction == "outgoing"
    if mode == "range":
        assert (r.execution.compiled.parameters["year"], r.execution.compiled.parameters["end_year"]) == (2017, 2022)


def test_absent_time_is_allowed(core):
    r = acquisition(core, "")
    assert r.plan.request.temporal == Temporal(mode="unspecified") and r.execution.compiled


@pytest.mark.parametrize("mode,phrase", [
    ("historical", "không có"), ("historical", "gần nhất"), ("current", "năm 2020"),
    ("historical", "từng trong tháng 7"), ("as_of", "2019 và 2020"),
    ("range", "năm 2020"), ("before", "sau năm 2018"),
])
def test_invalid_final_temporal_contract_even_without_source(mode, phrase):
    with pytest.raises(ValidationError):
        request("direct_relationship", ["ABC"], ["ACQUIRED"], hops=1,
                temporal={"mode": mode, "phrase": phrase})


@pytest.mark.parametrize("when", ["gần nhất", "lần đầu", "mùa hè năm 2007", "mới nhất năm 2019"])
def test_direct_planner_input_cannot_drop_time(planner, when):
    req = request("direct_relationship", ["ABC"], ["ACQUIRED"], hops=1)
    plan = planner.plan(req, f"ABC đã mua lại tổ chức nào {when}?")
    graph = Mock()
    assert ControlledCypher(planner.schema, planner.settings).execute(graph, plan).status == "clarification_required"
    graph._read.assert_not_called()


@pytest.mark.parametrize("when,mode", [("trong quá khứ","historical"), ("trước năm 2007","before"), ("năm 2020","as_of")])
def test_planner_recovers_only_unambiguous_time(planner, when, mode):
    req = request("direct_relationship", ["ABC"], ["ACQUIRED"], hops=1)
    question = f"ABC đã mua lại tổ chức nào {when}?"
    plan = planner.plan(req, question)
    assert plan.request.temporal == Temporal(mode=mode, phrase=when)
    compiled = ControlledCypher(planner.schema, planner.settings).compile(plan)
    assert "true AS supported" not in compiled.statement
    conflicting = request("direct_relationship", ["ABC"], ["ACQUIRED"], hops=1,
                          temporal={"mode": "after", "phrase": "sau năm 2010"})
    assert planner.plan(conflicting, question).state == "clarification"


@pytest.mark.parametrize("metric,definition", [
    ("tổng bậc", "in_degree + out_degree"), ("bậc vào cộng bậc ra", "in_degree + out_degree"),
    ("số láng giềng phân biệt", "distinct_neighbors"), ("bậc ra", "out_degree"),
    ("bậc vào", "in_degree"), ("bậc kết nối", None),
])
def test_degree_contract_is_explicit_and_deferred(planner, metric, definition):
    u, model = adapter(planner.schema, intent="ranking", analytics=["degree"], ranking="descending")
    plan = planner.from_question(f"Xếp hạng 5 nút trong đồ thị theo {metric} giảm dần.", u)
    restored = Interpretation.model_validate_json(plan.request.model_dump_json())
    assert restored.degree_definition == definition and restored.limit == 5
    assert "degree_definition" not in model.generate_json.call_args.args[1].model_fields
    graph = Mock()
    result = ControlledCypher(planner.schema, planner.settings).execute(graph, plan)
    assert result.status == ("deferred_analytics" if definition else "clarification_required")
    graph._read.assert_not_called()
    with pytest.raises(ValidationError):
        request("entity_info", ["ABC"], degree_definition="distinct_neighbors")


def test_session_time_topic_and_aggregate_boundaries():
    entity = SessionEntity("org", "ABC", ("Organization",))
    turn = SessionTurn("ABC đã mua lại tổ chức nào năm 2018?", ("org",), (),
                       Temporal(mode="as_of", phrase="năm 2018"), "direct_relationship",
                       (entity,), ("ABC",), False, ("ACQUIRED",), 1)
    resolver = SessionResolver()
    for time in ("sau năm 2021", "từ năm 2019 đến năm 2021", "hiện nay", "trong quá khứ"):
        new = resolver.resolve(f"Còn {time} thì sao?", (turn,))
        assert new.text == f"ABC đã mua lại tổ chức nào {time}?" and new.bindings == (entity,)
        assert not related_history((turn,), new, ("ACQUIRED",))
    assert resolver.resolve("Còn lần gần nhất?", (turn,)).clarification
    pivot = resolver.resolve("Còn DEF thì sao?", (turn,))
    assert pivot.required_mention == "DEF" and pivot.text == "DEF đã mua lại tổ chức nào năm 2018?"
    same = resolver.resolve("Công ty đó đã mua lại đơn vị nào năm 2018?", (turn,))
    data, = related_history((turn,), same, ("ACQUIRED",))
    assert json.loads(data)["time"] == "năm 2018" and "intent" not in json.loads(data)
    assert not related_history((replace(turn, aggregation="count"),), same, ("ACQUIRED",))
    undated = replace(turn, temporal=Temporal(mode="unspecified"), question="ABC đã mua lại tổ chức nào?")
    assert not related_history((undated,), same, ("ACQUIRED",))


def test_conflicting_lookup_label_requires_positive_traversal_evidence(core):
    app, graph, model = core
    graph._read.return_value = []
    model.generate_json.return_value = dict(draft("entity_info", ["ABC"], ["MERGED_INTO"], 1),
                                            temporal=dict(mode="range", phrase="năm 2023"))
    r = app.run("ABC đã sáp nhập vào doanh nghiệp nào năm 2023?")
    assert r.plan.request.intent == "direct_relationship" and r.plan.steps[0].direction == "outgoing"
    assert r.execution.compiled.parameters["year"] == 2023
    model.generate_json.assert_called_once()
    with pytest.raises(ValidationError):
        request("entity_info", ["ABC"], ["ACQUIRED"], hops=1)


@pytest.mark.skipif(os.getenv("CHATBOT_LIVE_TESTS") != "1", reason="local Neo4j and Ollama")
def test_live_conversation_with_topic_and_time_change():
    class Trace(GraphRAGOrchestrator):
        def answer(self, *args, **kwargs):
            self.last = super().answer(*args, **kwargs)
            return self.last

    settings = Settings.load()
    with GraphConnection(settings) as db:
        app = Trace(db, settings)
        service = ChatbotService(app)
        first = service.ask("a", "Cho biết thông tin về VinES.")
        assert first.answer.status == "success"
        assert service.ask("b", "Công ty đó là gì?").answer.status == "missing_reference"
        second = service.ask("a", "Công ty đó đã sáp nhập vào doanh nghiệp nào?")
        assert "VinES" in second.resolved_question and second.answer.status == "success"
        assert app.last.plan.steps[0].relationship == "MERGED_INTO" and not app.last.history_available
        third = service.ask("a", "Còn năm 2023 thì sao?")
        assert "VinES" in third.resolved_question and app.last.status == "success"
        assert not app.last.history_available and app.last.execution.compiled.parameters["year"] == 2023
        assert app.last.plan.steps[0].direction == "outgoing"
        service.ask("a", "Ai giữ chức CFO tại FPT Shop?")
        r = app.last
        assert r.status == "success" and r.plan.steps[0].relationship == "CFO_OF"
        assert not r.history_available and r.understanding.temporal.mode == "unspecified"
        assert r.context.diagnostics.context_window == settings.model_context_length
        service.reset("a")
        assert service.ask("a", "Công ty đó là gì?").answer.status == "missing_reference"
