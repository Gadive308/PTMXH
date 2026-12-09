"""Independent byte-addressed checks on the frozen exports, through the normal entry point."""
import json
import os
from pathlib import Path

import pytest

from vnbizgraph.chatbot.config import Settings
from vnbizgraph.chatbot.database import GraphConnection
from vnbizgraph.chatbot.orchestrator import GraphRAGOrchestrator


pytestmark = pytest.mark.skipif(os.getenv("CHATBOT_LIVE_TESTS") != "1", reason="requires local Qwen and Neo4j")
PROCESSED = Path(__file__).resolve().parents[1] / "data" / "processed"


def source_record(name, offset, expected_id):
    with (PROCESSED / name).open("rb") as stream:
        stream.seek(offset)
        record = json.loads(stream.readline(131072))
    assert record["id"] == expected_id, "Frozen export or byte offset changed"
    return record


@pytest.fixture(scope="module")
def app():
    settings = Settings.load()
    with GraphConnection(settings) as graph:
        yield GraphRAGOrchestrator(graph, settings)


@pytest.mark.parametrize("question,uncertain,samples", [
    ("Những ai là nhà sáng lập của BHD?", False, [
        (335666, "edge:4a6ab86537f9794b971ead0f", 10233843, "ev:2a5d3c194da28a6b2eb355ea")]),
    ("Những ai đã sáng lập công ty mẹ của Bách Hóa Xanh?", False, [
        (614594, "edge:81934d9eef1cba7eab82d316", 2080524, "ev:4e7204d356b79a15ea4946e5"),
        (121912, "edge:1b01b4597ca5825e4f51af9b", 5885674, "ev:2bfcd820006cb78448b0ce83")]),
    ("Hiện nay ai là tổng giám đốc của TNI King Coffee?", True, [
        (1087039, "edge:e7d80b5dcf45f36c5822a032", 5797845, "ev:02da98541425a74b2cf30abc")]),
], ids=["direct", "two_hops", "current"])
def test_live_evidence_against_processed_files(app, question, uncertain, samples):
    result = app.run(question)
    bundle = result.evidence
    assert bundle.graph_status == ("insufficient_temporal_evidence" if uncertain else "success")
    assert bundle.state == "available" and not bundle.issues
    assert bundle.paths and all(p.structurally_complete and p.presentation_complete for p in bundle.paths)
    assert all(p.graph_uncertain == uncertain for p in bundle.paths)
    assert all(p.temporal == ("uncertain" if uncertain else "supported") for p in bundle.paths)
    assert any(p.relationship_ids == tuple(s[1] for s in samples) for p in bundle.paths)
    for edge_offset, eid, offset, ref in samples:
        source = source_record("evidence.jsonl", offset, ref)
        edge = source_record("edges.jsonl", edge_offset, eid)
        item, = [i for i in bundle.selected if (i.evidence_id, i.relationship_id) == (ref, eid)]
        binding, = [e for e in bundle.edges if e.relationship_id == eid]
        assert ref in edge["evidence_ids"]
        assert (binding.source_id, binding.target_id, binding.relationship_type) == (
            edge["source"], edge["target"], edge["type"])
        expected_review = "source_reviewed_phase82" if eid == "edge:e7d80b5dcf45f36c5822a032" else "accepted_rule_unreviewed"
        assert item.review_status == edge["review_status"] == expected_review
        assert item.excerpt == source["raw_excerpt"] and item.text == source["text"]
        assert item.attributes == source["attributes"]
        for field in ("language", "title", "page_id", "revision_id", "url", "revision_url", "locator", "method", "retrieved_at"):
            assert getattr(item.provenance, field) == source[field]
        assert item.provenance.revision_timestamp == source["attributes"].get("as_of_revision_timestamp")
        assert {(r.relationship_id, r.evidence_id) for r in bundle.references if r.relationship_id == eid} == {
            (eid, evidence_id) for evidence_id in edge["evidence_ids"]}
    print(f"edges={len(bundle.edges)} refs={len(bundle.references)} selected={len(bundle.selected)} "
          f"paths={len(bundle.paths)} evidence_ms={bundle.elapsed_ms:.2f}")
