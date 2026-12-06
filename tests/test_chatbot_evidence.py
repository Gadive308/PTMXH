import json
from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from vnbizgraph.chatbot.contracts import EvidenceItem
from vnbizgraph.chatbot.cypher import Retrieval
from vnbizgraph.chatbot.evidence import GraphEvidenceManager, MAX_EDGES, MAX_REFERENCES
from vnbizgraph.chatbot.temporal_evidence import ObservationTime
from vnbizgraph.chatbot.understanding import Temporal


def record(ref="E1", page=1, rev=11, **changes):
    data = dict(id=ref, page_id=page, language="vi", title="Công ty", url="https://vi.wikipedia.org/wiki/Công_ty",
                revision_url=f"https://vi.wikipedia.org/w/index.php?oldid={rev}", revision_id=rev,
                retrieved_at="2026-11-01T12:00:00Z", locator="table.row.3", raw_excerpt=" [[Tên]] \n",
                text="Tên", method="table_header", attributes={"temporal_status": "unspecified_at_revision"})
    return dict(data, **changes)


def edge(eid, source, target, *refs):
    return dict(id=eid, type="CEO_OF", source=source, target=target, evidence_ids=list(refs), event_year=None,
                temporal_status=[], review_status="accepted_rule_unreviewed")


def embedded(e, payload, **changes):
    return dict(dict(id=e["id"], type=e["type"], source=e["source"], target=e["target"],
                     records=json.dumps(payload), oversized=False), **changes)


def bundle(edges, rows, *, constraint=None, limit=12, uncertain=False):
    ids = [e["id"] for e in edges]
    nodes = [edges[0]["source"], *(e["target"] for e in edges)]
    data = (Retrieval("insufficient_temporal_evidence", uncertain_paths=[
        {"nodes": [{"id": n} for n in nodes], "relationships": edges}]) if uncertain else
        Retrieval("success", relationships=edges, paths=[dict(nodes=nodes, relationships=ids)]))
    request = SimpleNamespace(question="Ai giữ chức vụ?", status=data.status, retrieval=data, at_row_limit=False,
                              understanding=SimpleNamespace(temporal=constraint or Temporal(mode="unspecified")))
    graph = Mock()
    graph.relationship_evidence.return_value = rows
    return GraphEvidenceManager(graph).bundle(request, limit=limit)


def test_lookup_ranking_dedup_and_per_edge_coverage():
    e = edge("R1", "A", "B", "1", "2", "3", "4")
    f = edge("R2", "B", "C", "5")
    records = [record("1"), record("2"), record("3", rev=12), record("4", page=2, rev=21)]
    a = bundle([e, f], [embedded(e, records), embedded(f, [record("5")])], limit=2)
    b = bundle([e, f], [embedded(f, [record("5")]), embedded(e, records[::-1])], limit=2)
    assert a.selected == b.selected and a.references == b.references
    assert [i.evidence_id for i in a.selected] == ["1", "5"]
    assert a.selected[0].excerpt == " [[Tên]] \n" and a.selected[0].text == "Tên"
    assert all(i.review_status == "accepted_rule_unreviewed" for i in a.selected)
    by_id = {r.evidence_id: r for r in a.references}
    assert by_id["2"].disposition == "duplicate" and by_id["2"].representative_id == "1"
    assert by_id["3"].disposition == "same_article" and by_id["3"].provenance.revision_id == 12
    assert by_id["4"].disposition == "selection_limit" and a.paths[0].presentation_complete
    assert a.paths[0].structurally_complete and a.paths[0].relationship_ids == ("R1", "R2")


@pytest.mark.parametrize("rows,kind", [
    (lambda e: [embedded(e, [])], "missing"),
    (lambda e: [embedded(e, [], records="{")], "malformed"),
    (lambda e: [embedded(e, [record(raw_excerpt=24)])], "malformed"),
    (lambda e: [embedded(e, [record(revision_id=99)])], "inconsistent"),
    (lambda e: [embedded(e, [record(), record(text="different")])], "inconsistent"),
    (lambda e: [embedded(e, [record("unbound")])], "inconsistent"),
    (lambda e: [embedded(e, [record()], target="wrong")], "inconsistent"),
    (lambda e: [embedded(e, [], oversized=True)], "limit"),
])
def test_invalid_references_preserve_ids(rows, kind):
    e = edge("R1", "A", "B", "E1")
    b = bundle([e], rows(e))
    assert b.state == "unavailable" and kind in {i.kind for i in b.issues}
    assert b.edges[0].unresolved_ids == ("E1",) and not b.paths[0].structurally_complete
    assert b.paths[0].temporal == "uncertain" and not b.selected


def test_missing_one_hop_and_partial_provenance():
    e = edge("R1", "A", "B", "E1")
    f = edge("R2", "B", "C", "missing")
    b = bundle([e, f], [embedded(e, [record(locator=None)]), embedded(f, [])])
    assert b.state == "partial" and {i.kind for i in b.issues} == {"missing", "incomplete_provenance"}
    assert not b.paths[0].presentation_complete and not b.paths[0].structurally_complete
    assert not b.selected[0].provenance.locator and b.edges[1].unresolved_ids == ("missing",)


@pytest.mark.parametrize("mode,phrase,attrs,expected", [
    ("current", None, {"temporal_status": "current_as_reported"}, "uncertain"),
    ("current", None, {"term_text": "2000–2009"}, "uncertain"),
    ("historical", None, {"temporal_status": "historical"}, "supported"),
    ("historical", None, {"as_of_revision_timestamp": "2000-02-03T00:00:00Z"}, "uncertain"),
    ("as_of", "năm 2000", {"mentioned_years": ["2000"]}, "uncertain"),
    ("as_of", "năm 2000", {"event_year": "2000"}, "supported"),
    ("before", "trước 2000", {"event_year": "2000"}, "excluded"),
    ("after", "sau 2000", {"event_year": "2001"}, "supported"),
    ("since", "từ 2010", {"term_text": "2000–2010"}, "supported"),
    ("until", "đến 2000", {"event_year": "2001"}, "excluded"),
    ("range", "từ 2004 đến 2008", {"term_text": "2006–2012"}, "supported"),
    ("as_of", "năm 2012", {"term_text": "2006–present"}, "uncertain"),
    ("as_of", "đầu thế kỷ", {"event_year": "2000"}, "uncertain"),
])
def test_observation_time(mode, phrase, attrs, expected):
    clock = ObservationTime(datetime(2026, 1, 1, tzinfo=timezone.utc))
    item = EvidenceItem("E1", "R1", "", "", attributes=attrs)
    assert clock.evaluate(Temporal(mode=mode, phrase=phrase), item, edge("R1", "A", "B")).verdict == expected


def test_conflicting_dates_and_graph_uncertainty_survive_ranking():
    e = edge("R1", "A", "B", "E1", "E2")
    records = [record("E1", attributes={"event_year": "2010"}), record("E2", rev=12, attributes={"event_year": "2011"})]
    b = bundle([e], [embedded(e, records)], constraint=Temporal(mode="as_of", phrase="2010"), uncertain=True)
    assert b.state == "available" and b.paths[0].graph_uncertain and b.paths[0].structurally_complete
    assert b.paths[0].temporal == "uncertain" and {r.temporal.verdict for r in b.references} == {"excluded", "supported"}
    assert b.issues[0].kind == "temporal_conflict" and b.selected[0].evidence_id == "E1"


def test_graph_counts_empty_and_failure():
    graph = Mock()
    manager = GraphEvidenceManager(graph)
    for status, state in (("empty", "empty"), ("success", "not_applicable"), ("resource_limit", "not_applicable")):
        b = manager.bundle(SimpleNamespace(question="", status=status, retrieval=Retrieval(status), at_row_limit=False))
        assert b.state == state and b.graph_status == status
    graph.relationship_evidence.assert_not_called()
    graph.relationship_evidence.side_effect = OSError()
    data = Retrieval("success", relationships=[edge("R", "A", "B", "E")])
    b = manager.bundle(SimpleNamespace(question="", status="success", retrieval=data, at_row_limit=False))
    assert b.graph_status == "success" and b.state == "unavailable" and b.issues[0].kind == "lookup_error"
    assert b.edges[0].unresolved_ids == ("E",)


def test_bounds_leave_traceable_associations():
    ids = [str(i) for i in range(MAX_REFERENCES + 1)]
    edges = [edge(str(i), "A", "B", *ids) for i in range(MAX_EDGES + 1)]
    b = bundle(edges, [embedded(e, []) for e in edges[:MAX_EDGES]])
    assert not b.paths[0].structurally_complete and "edge_lookup_limit" in b.limitations
    assert all(len(e.unresolved_ids) + e.unlisted_reference_count == len(ids) for e in b.edges)


def test_repeated_identical_id_and_embedded_record():
    e = edge("R", "A", "B", "E1", "E1")
    b = bundle([e], [embedded(e, [record(), record()])])
    ref, = b.references
    assert ref.extra_id_occurrences == ref.extra_identical_records == 1
    assert b.state == "available" and len(b.selected) == 1


def test_same_observation_attached_to_different_edges_is_quarantined():
    a, b = edge("R1", "A", "B", "E1"), edge("R2", "B", "C", "E1")
    result = bundle([a, b], [embedded(a, [record()]), embedded(b, [record()])])
    assert result.state == "unavailable" and not result.selected
    assert len(result.references) == 2 and all(r.disposition == "inconsistent_binding" for r in result.references)
    assert all(e.unresolved_ids == ("E1",) for e in result.edges)
    assert result.paths[0].temporal == "uncertain"


def test_year_disagreement_with_edge_preserves_structure():
    e = dict(edge("R", "A", "B", "E1"), event_year="2010")
    b = bundle([e], [embedded(e, [record(attributes={"event_year": "2011"})])])
    assert b.issues[0].kind == "temporal_conflict" and b.paths[0].structurally_complete
    assert b.paths[0].temporal == "uncertain"


def test_rank_prioritizes_temporal_match_before_lexical_tie():
    e = edge("R", "A", "B", "A", "B")
    old = record("A", rev=10, text="Ai giữ chức vụ?", attributes={"term_text": "2001-2010"})
    fit = record("B", rev=20, attributes={"term_text": "2012-2015"})
    b = bundle([e], [embedded(e, [old, fit])], constraint=Temporal(mode="as_of", phrase="2014"))
    assert b.selected[0].evidence_id == "B" and b.paths[0].temporal == "supported"


def test_no_promotion_of_unverified_current_report_or_collection_time():
    e = edge("R", "A", "B", "E1")
    r = record(attributes={"temporal_status": "current_as_reported", "as_of_revision_timestamp": "2019-02-03T00:00:00Z"})
    b = bundle([e], [embedded(e, [r])], constraint=Temporal(mode="current"), uncertain=True)
    assert b.paths[0].graph_uncertain and b.paths[0].temporal == "uncertain"
    p = b.references[0].provenance
    assert p.revision_timestamp == r["attributes"]["as_of_revision_timestamp"]
    assert p.retrieved_at == r["retrieved_at"] and b.evaluated_at.utcoffset() is not None
