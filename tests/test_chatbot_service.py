import json

import pytest

from test_chatbot_orchestrator import core, draft
from vnbizgraph.chatbot.contracts import SessionEntity, SessionTurn
from vnbizgraph.chatbot.service import ChatbotService
from vnbizgraph.chatbot.session import BoundedSessionMemory, SessionResolver, related_history
from vnbizgraph.chatbot.understanding import Temporal


@pytest.mark.parametrize("question,role", [
    ("Có bao nhiêu tổ chức là công ty mẹ của doanh nghiệp khác?", "target"),
    ("Đếm những doanh nghiệp đóng vai trò công ty con của một tổ chức bất kỳ trong đồ thị.", "source"),
    ("Có bao nhiêu công ty mẹ của các doanh nghiệp?", "target"),
])
def test_generic_relational_object_is_not_an_entity(core, question, role):
    app, graph, model = core
    model.generate_json.return_value = dict(draft("aggregation", ["doanh nghiệp", "khác"]), aggregation="count")
    graph._read.return_value = [{"value": 3, "unknown": 0}]
    reply = ChatbotService(app).ask("test", question)
    assert (reply.graph.count, reply.graph.count_unit) == (3, role)
    assert reply.answer.claims[0].count == 3


@pytest.mark.parametrize("owner", ["", "doanh nghiệp", "doanh nghiệp Khác Việt Nam", '"Doanh Nghiệp Khác"'])
def test_missing_or_named_binding_requires_clarification(core, owner):
    app, graph, model = core
    model.generate_json.return_value = dict(draft("aggregation", [], ["SUBSIDIARY_OF"]), aggregation="count")
    reply = ChatbotService(app).ask("test", f"Đếm các công ty mẹ của {owner}?")
    assert reply.graph.graph_status == "clarification_required"
    graph._read.assert_not_called()


def test_bounded_sessions_reset_and_fresh_retrieval(core):
    app, graph, model = core
    service = ChatbotService(app, max_sessions=2, max_turns=2)
    model.generate_json.return_value = draft("entity_info", ["ABC"])
    node = {"id": "org-1", "name": "ABC", "labels": ["Organization", "VNBusinessEntity"]}
    graph._read.return_value = [{"nodes": [node]}]
    first = service.ask("one", "ABC là tổ chức nào?")
    assert first.graph.nodes == (node,)
    assert service.ask("two", "Công ty đó là gì?").answer.status == "missing_reference"
    graph._read.return_value = []
    next_turn = service.ask("one", "Công ty đó là gì?")
    assert next_turn.resolved_question == "ABC là gì?" and next_turn.answer.status == "empty"
    assert not next_turn.graph.nodes and graph._read.call_count == 2
    assert first.answer.text not in model.generate_json.call_args.args[0]
    assert "ABC là tổ chức nào?" in model.generate_json.call_args.args[0]
    model.generate_json.return_value = draft("entity_info", ["Jan Baker"])
    assert service.ask("one", "Còn Jan Baker thì sao?").resolved_question == "Jan Baker là gì?"
    assert "ABC" not in model.generate_json.call_args.args[0]
    assert len(service.memory.recent("one", limit=100)) == 2
    service.reset("one")
    assert not service.memory.recent("one", limit=2)
    assert service.ask("one", "Người đó là ai?").answer.status == "missing_reference"
    json.dumps(next_turn.to_dict())


def test_bound_history_stops_at_topic_time_and_uncertainty_boundaries():
    from dataclasses import replace
    e = SessionEntity("abc", "ABC", ("Organization",))
    turn = SessionTurn("ABC là gì?", ("abc",), (), None, "entity_info", (e,))
    ref = SessionResolver().resolve("Công ty đó do ai sáng lập?", (turn,))
    for gap in (replace(turn, incomplete=True), replace(turn, entities=()),
                replace(turn, temporal=Temporal(mode="as_of", phrase="năm 2020"))):
        history = (replace(turn, question="cũ"), gap, turn, turn)
        rows = related_history(history, ref, ())
        assert len(rows) == 1 and json.loads(rows[0])["question"] == turn.question
        assert set(json.loads(rows[0])) == {"question", "entities"}
        assert not related_history(history, SessionResolver().resolve("ABC là ai?", history), ())
        assert not related_history(history, ref, ("FOUNDED",))
        same = replace(turn, relationship_hints=("FOUNDED",), hops=1)
        assert json.loads(related_history((same,), ref, ("FOUNDED",))[0])["relations"] == ["FOUNDED"]


def test_ambiguous_partial_and_plural_references():
    a = SessionEntity("a", "Alice", ("Person",))
    b = SessionEntity("b", "Bob", ("Person",))
    turn = SessionTurn("Ai sáng lập ACME?", ("org",), ("r1", "r2"), None,
                       "direct_relationship", (a, b), ("ACME",))
    resolver = SessionResolver()
    assert "Alice, Bob" in resolver.resolve("Người đó là ai?", (turn,)).clarification
    pair = resolver.resolve("Họ có liên hệ gì?", (turn,))
    assert pair.bindings == (a, b) and pair.text == "Alice và Bob có liên hệ gì?"
    single = SessionTurn("q", (), (), None, entities=(a,), incomplete=True)
    assert resolver.resolve("Người đó là ai?", (single,)).clarification
    pending = SessionTurn("Người đó là ai?", (), (), None, "ambiguous")
    assert resolver.resolve("Bob", (turn, pending)).text == "Bob là ai?"


def test_eviction_and_reset_isolate_session_keys():
    memory = BoundedSessionMemory(2, 1)
    for name in ("a", "b", "c"):
        memory.append(name, SessionTurn(name, (), (), None))
    assert not memory.recent("a", limit=1)
    memory.reset("b")
    assert memory.recent("c", limit=1)[0].question == "c"


def test_history_cannot_bypass_context_cap(core):
    app, graph, model = core
    service = ChatbotService(app)
    reply = service.ask("one", "abc " * 1200, token_budget=256)
    assert reply.answer.status == "insufficient_context_budget"
    assert not reply.graph.nodes and not reply.graph.citations
    model.generate_json.assert_not_called()
    graph._read.assert_not_called()


def test_temporal_followup_replaces_previous_year():
    entity = SessionEntity("org", "ABC", ("Organization",))
    turn = SessionTurn("Ai giữ chức chủ tịch ABC năm 2010?", ("org",), (),
                       Temporal(mode="as_of", phrase="năm 2010"), "direct_relationship", (entity,), ("ABC",))
    resolved = SessionResolver().resolve("Còn hiện nay?", (turn,))
    assert resolved.text == "Ai giữ chức chủ tịch ABC hiện nay?" and resolved.bindings == (entity,)


def test_missed_followup_binding_prevents_global_read(core):
    app, graph, model = core
    service = ChatbotService(app)
    node = {"id": "org-1", "name": "ABC", "labels": ["Organization", "VNBusinessEntity"]}
    model.generate_json.return_value = draft("entity_info", ["ABC"])
    graph._read.return_value = [{"nodes": [node]}]
    service.ask("one", "ABC là tổ chức nào?")
    model.generate_json.return_value = dict(draft("aggregation"), aggregation="count")
    graph._read.reset_mock()
    assert service.ask("one", "Còn DEF thì sao?").answer.status == "missing_reference"
    graph._read.assert_not_called()


def test_partial_graph_marks_limit_and_missing_evidence(core):
    app, graph, model = core
    model.generate_json.return_value = draft("direct_relationship", ["ABC"], ["FOUNDED"], 1)
    org = {"id": "org-1", "name": "ABC", "labels": ["Organization", "VNBusinessEntity"]}
    rows = []
    for i in range(2):
        person = {"id": f"p{i}", "name": f"Person {i}", "labels": ["Person", "VNBusinessEntity"]}
        edge = dict(id=f"r{i}", type="FOUNDED", source=person["id"], target=org["id"],
                    evidence_ids=[], event_year=None, temporal_status=[], review_status=None)
        rows.append(dict(nodes=[org, person], edges=[edge], supported=True))
    graph._read.return_value = rows
    reply = ChatbotService(app).ask("test", "Ai sáng lập ABC?")
    assert reply.graph.row_limit == 2 and reply.graph.at_row_limit
    assert len(reply.graph.paths) == 2 and not reply.graph.coverage.answered_paths
    assert reply.graph.evidence_issues and not reply.graph.citations
    assert reply.answer.status == "insufficient_evidence"

@pytest.mark.parametrize("word, demonstrative", [
    ("công ty", "đó"),
    ("công ti", "đó"),
    ("cong ty", "do"),
    ("cong ti", "do"),
])
def test_company_spelling_followup(word, demonstrative):
    organization = SessionEntity(
        "org-1", "VinFast", ("Organization",)
    )

    person = SessionEntity(
        "person-1", "Phạm Nhật Vượng", ("Person",)
    )

    turn = SessionTurn(
        "Ai sáng lập VinFast?",
        ("org-1",),
        (),
        None,
        "direct_relationship",
        (organization, person),
        ("VinFast",),
    )

    question = (
        f"{word} {demonstrative} là "
        f"{word} con của {word} nào?"
    )

    resolver = SessionResolver()
    result = resolver.resolve(question, (turn,))

    assert result.clarification is None
    assert result.text == (
        f"VinFast là {word} con của {word} nào?"
    )
    assert result.bindings == (organization,)

    # Without history, do not invent a referenced entity.
    assert resolver.resolve(question, ()).clarification


@pytest.mark.parametrize("word", ["công ty", "công ti"])
@pytest.mark.parametrize("role, expected", [
    ("mẹ", "me"),
    ("con", "con"),
])
def test_company_spelling_ownership_role(
    word, role, expected
):
    from vnbizgraph.chatbot.question_forms import (
        fold,
        names_company_owner,
        ownership_count_role,
        population,
    )

    question = f"Có bao nhiêu {word} {role} của VinFast?"
    wording = fold(question)

    assert names_company_owner(wording)
    assert ownership_count_role(wording) == expected

    # A named query must never become a global count.
    assert population(
        question,
        ("Person", "Organization"),
        {"SUBSIDIARY_OF": r"cong t[yi] (?:me|con)"},
    ) is None


def test_company_spelling_preserves_name_folding():
    from vnbizgraph.chatbot.question_forms import fold

    assert fold("Công ti ABC") == "cong ti abc"
    assert fold("Công ty ABC") == "cong ty abc"
