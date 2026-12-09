"""Targeted tests of the release overlay, independent of the live database."""
from collections import Counter
from copy import deepcopy
import json

import pytest

from scripts import remediate_phase82 as hotfix
from vnbizgraph.storage import write_jsonl


@pytest.fixture
def graph(tmp_path):
    nodes = [dict(id=i, name=i, aliases=[i], type=t, in_vietnam_scope=True, pages=[{"title": i}])
             for i, t in (("founder", "Person"), ("other", "Person"), ("firm", "Organization"))]
    obs = [dict(id=i, raw_excerpt="Geoff Mackellar and founder", locator="infobox.founder",
                title="Firm", language="en", page_id=1, revision_id=year,
                revision_url=f"https://en.wikipedia.org/w/index.php?oldid={year}",
                method="infobox", attributes={"temporal_status": temporal})
           for i, year, temporal in (("a", 1, "historical"), ("b", 2, "unspecified_at_revision"))]
    edges = [dict(id=hotfix.edge_id(src, "FOUNDED", "firm", None), type="FOUNDED", source=src,
                  target="firm", event_year=None, evidence_ids=[ev["id"]],
                  methods=["infobox"], temporal_status=[ev["attributes"]["temporal_status"]],
                  review_status="accepted_rule_unreviewed", split=split)
             for src, ev, split in zip(("founder", "other"), obs, ("development", "evaluation"))]
    for name, rows in (("nodes", nodes), ("edges", edges), ("evidence", obs)):
        write_jsonl(tmp_path / f"{name}.jsonl", rows)
    return hotfix.Graph(tmp_path)


def test_redirect_coalesces_and_preserves_archived_observations(graph):
    original = hotfix.edge_id("founder", "FOUNDED", "firm", None)
    other = hotfix.edge_id("other", "FOUNDED", "firm", None)
    graph.redirect(original[5:], "source", "other", "explicit founder")
    del graph.nodes["founder"]
    graph.validate()
    assert set(graph.edges) == {other}
    row = graph.edges[other]
    assert row["evidence_ids"] == ["a", "b"]
    assert row["temporal_status"] == ["historical", "unspecified_at_revision"]
    assert row["split"] == "development"
    assert graph.log[-1]["coalesced_into"] == [other]


def test_cofounder_uses_only_explicit_joint_evidence(graph):
    baseline = deepcopy(graph)
    original = hotfix.edge_id("founder", "FOUNDED", "firm", None)
    graph.evidence["c"] = dict(graph.evidence["b"], id="c")
    graph.edges[original]["evidence_ids"] = ["a", "c"]
    nid = graph.mention("Geoff Mackellar", "Person", "firm", "a")
    graph.add_from(original[5:], source=nid, evidence=["a"], reason="joint founder field")
    new = hotfix.edge_id(nid, "FOUNDED", "firm", None)
    with pytest.raises(ValueError, match="Evidence bound to multiple edges"):
        graph.validate()
    row, = graph.normalize_bindings(baseline)
    graph.validate()
    assert graph.nodes[nid]["mentions"][0]["revision_id"] == 1
    binding, = graph.edges[new]["evidence_ids"]
    assert row == dict(edge_id=new, binding_id=binding, source_evidence_id="a", original_id_owner=original)
    assert graph.evidence[binding] == dict(graph.evidence["a"], id=binding, source_evidence_id="a")
    assert graph.edges[original]["evidence_ids"] == ["a", "c"]
    assert graph.normalize_bindings(baseline) == []
    with pytest.raises(ValueError, match="Missing name"):
        graph.observe(nid, "Unsourced name", "firm", "a")


def test_replacement_owner_is_stable_and_collision_is_rejected(graph):
    baseline = deepcopy(graph)
    ids = sorted(graph.edges)
    for eid in ids:
        graph.edges[eid]["evidence_ids"] = ["a"]
    baseline.edges.clear()
    reversed_graph = deepcopy(graph)
    reversed_graph.edges = dict(reversed(reversed_graph.edges.items()))
    mappings = graph.normalize_bindings(baseline)
    assert mappings == reversed_graph.normalize_bindings(baseline)
    row, = mappings
    assert (row["original_id_owner"], row["edge_id"]) == tuple(ids)
    graph.edges[ids[1]]["evidence_ids"] = ["a"]
    with pytest.raises(ValueError, match="Evidence ID collision"):
        graph.normalize_bindings(baseline)


@pytest.mark.parametrize("damage", ["duplicate", "endpoint", "label", "evidence", "isolated", "semantic_id"])
def test_validation_rejects_broken_references(graph, damage):
    row = next(iter(graph.edges.values()))
    if damage == "duplicate":
        with pytest.raises(ValueError, match="Duplicate"):
            hotfix.indexed([row, row])
        return
    if damage == "endpoint":
        row["target"] = "absent"
    elif damage == "label":
        graph.nodes["firm"]["type"] = "Person"
    elif damage == "evidence":
        row["evidence_ids"] = ["missing"]
    elif damage == "isolated":
        graph.nodes["unused"] = dict(graph.nodes["founder"], id="unused")
    else:
        row["id"] += "!"
    with pytest.raises((ValueError, KeyError)):
        graph.validate()


def test_backup_refuses_changed_input(tmp_path, monkeypatch):
    data = tmp_path / "data"
    data.mkdir()
    file = data / "nodes.jsonl"
    file.write_bytes(b"original")
    expected = hotfix.sha(file)
    monkeypatch.setattr(hotfix, "DATA", data)
    monkeypatch.setattr(hotfix, "BACKUP", tmp_path / "backup")
    monkeypatch.setattr(hotfix, "ORIGINAL", {file.name: expected})
    monkeypatch.setattr(hotfix, "CSV_ORIGINAL", {})
    file.write_bytes(b"user changes")
    with pytest.raises(ValueError, match="Unrecognized original"):
        hotfix.backup()
    assert file.read_bytes() == b"user changes"
    file.write_bytes(b"original")
    hotfix.backup()
    file.write_bytes(b"new revision")
    hotfix.backup()
    assert (hotfix.BACKUP / file.name).read_bytes() == b"original"


@pytest.fixture(scope="module")
def release():
    return hotfix.Graph(hotfix.DATA)


def test_reviewed_founder_and_cfo_retain_the_right_citations(release):
    founders = {release.nodes[e["source"]]["name"]: e for e in release.edges.values()
                if e["target"] == "wp:en:50965028" and e["type"] == "FOUNDED"}
    assert "Lê Thị Thái Tần" in founders
    source_id = "ev:9a96d979fa704c442fd28f7a"
    assert source_id in founders["Lê Thị Thái Tần"]["evidence_ids"]
    assert len(founders["Geoff Mackellar"]["evidence_ids"]) == 1
    quoted = release.evidence[founders["Geoff Mackellar"]["evidence_ids"][0]]
    assert quoted["source_evidence_id"] == source_id
    assert "Geoff Mackellar (CTO)" in quoted["raw_excerpt"]
    cfo = release.edges["edge:58eb7ad1ae726c038f1628b0"]
    assert release.nodes[cfo["source"]]["name"] == "Nguyễn Thị Lan Anh"
    assert release.nodes[cfo["source"]]["identity_anchor"] == "wp:en:58580928"
    assert "ev:c68fb839a710c84b87b40d7b" in cfo["evidence_ids"]
    assert "edge:476840242e534a9161c27bca" not in release.edges


def test_reviewed_offices_ownership_and_historical_tenure(release):
    roles = {e["type"]: e for e in release.edges.values() if e["target"] == "mention:77e5bb7609d631c996e2d7b8"}
    for role in ("CEO_OF", "CHAIRPERSON_OF"):
        assert roles[role]["source"] == "wp:en:67630733"
        assert "reported_in_archived_revision" in roles[role]["temporal_status"]
    ceo = release.edges["edge:58c2d1adbcd62cfa3a8affa5"]
    assert "historical" in ceo["temporal_status"]
    assert {"James Benjamin DeLuca", "Jim DeLuca"} <= set(release.nodes[ceo["source"]]["aliases"])
    claims = {(e["source"], e["type"], e["target"]) for e in release.edges.values()}
    assert ("wp:vi:438343", "OWNS", "wp:en:14551237") in claims
    assert ("wp:en:14551237", "SUBSIDIARY_OF", "wp:vi:438343") not in claims
    assert "edge:056bd5fe5f5ab4fbd458ce34" not in release.edges
    assert "edge:1424714ac0ac1fc652ddd95c" not in release.edges


def test_all_derived_records_are_audited_and_exclusive(release):
    report = json.loads(hotfix.REPORT.read_text(encoding="utf-8"))
    rows = report["binding_mappings"]
    owners = {i: e["id"] for e in release.edges.values() for i in e["evidence_ids"]}
    assert len(owners) == sum(len(e["evidence_ids"]) for e in release.edges.values())
    assert {r["binding_id"] for r in rows} == set(list(release.evidence)[12504:])
    assert len(rows) == report["evidence_changes"] == 26
    assert Counter(Counter(r["source_evidence_id"] for r in rows).values()) == {1: 12, 2: 7}
    for row in rows:
        src, new = row["source_evidence_id"], row["binding_id"]
        assert owners[src] == row["original_id_owner"] and owners[new] == row["edge_id"]
        assert release.evidence[new] == dict(release.evidence[src], id=new, source_evidence_id=src)
