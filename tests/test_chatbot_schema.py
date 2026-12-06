import copy
import hashlib
import json
from unittest.mock import Mock

import pytest

from vnbizgraph.chatbot.schema import DEFAULT_EXPORT, Property, SchemaManager


@pytest.fixture
def export():
    groups = [["Entity", "A"], ["Entity", "B"]]
    return {
        "node_labels": [{"label": s} for s in ("Entity", "A", "B")],
        "relationship_types": [{"relationshipType": "R"}],
        "node_counts": [{"labels": g, "count": 2} for g in groups],
        "node_properties": [
            {"nodeType": ":`A`:`Entity`", "nodeLabels": groups[0], "propertyName": "name",
             "propertyTypes": ["String"], "mandatory": True}],
        "relationship_properties": [
            {"relType": ":`R`", "propertyName": "value", "propertyTypes": ["String", "Integer"], "mandatory": False}],
        "relationship_patterns": [
            {"source_labels": g, "relationship": "R", "target_labels": groups[1], "count": 1} for g in groups],
    }


def test_lookup_preserves_direction_and_scope(export):
    schema = SchemaManager(export)
    assert schema.has_label("A") and not schema.has_label("a")
    assert schema.has_node_property("A", "name") and schema.has_node_property("Entity", "name")
    assert not schema.has_node_property("B", "name")
    assert schema.has_relationship_property("R", "value")
    assert schema.relationship_properties["R", "value"] == Property(("Integer", "String"), False)
    assert len(schema.patterns_for("R")) == 2
    assert schema.has_pattern("A", "R", "B") and schema.has_pattern("B", "R", "B")
    assert not schema.has_pattern("B", "R", "A")
    assert schema.patterns_for("Unknown") == ()


def test_canonical_across_duplicates_and_reordering(export):
    baseline = SchemaManager(export)
    for rows in export.values():
        rows.extend(copy.deepcopy(rows))
        rows.reverse()
    for row in export["relationship_patterns"]:
        row["target_labels"].reverse()
    for row in export["relationship_properties"]:
        row["propertyTypes"].reverse()
    schema = SchemaManager(export)
    assert schema.compact() == baseline.compact()
    assert not baseline.verify_live(Mock(schema_metadata=lambda: export))
    compact = json.loads(schema.compact())
    assert len(compact["directed_patterns"]) == 2
    assert sum(len(p["types"]) for p in compact["directed_patterns"]) == 2


@pytest.mark.parametrize("section,change", [
    ("node_counts", {"count": 3}),
    ("node_properties", {"mandatory": False}),
    ("node_properties", {"nodeType": ":`B`:`Entity`"}),
    ("relationship_properties", {"relType": ":`Missing`"}),
    ("relationship_patterns", {"target_labels": ["A", "B"]}),
])
def test_detects_inconsistent_rows(export, section, change):
    export[section].append({**export[section][0], **change})
    with pytest.raises(ValueError):
        SchemaManager(export)


def test_detects_stale_counts_properties_and_direction(export):
    schema = SchemaManager(export)
    export["node_counts"][0]["count"] += 1
    row = export["relationship_patterns"][0]
    row["source_labels"], row["target_labels"] = row["target_labels"], row["source_labels"]
    export["relationship_properties"][0]["mandatory"] = True
    delta = schema.verify_live(Mock(schema_metadata=lambda: export))
    assert set(delta) == {"node_counts", "pattern_counts", "relationship_properties"}
    assert all(v["export_only"] and v["live_only"] for v in delta.values())


def test_export_is_smaller_and_preserved():
    before = hashlib.sha256(DEFAULT_EXPORT.read_bytes()).digest()
    schema = SchemaManager.load()
    assert 0 < len(schema.compact().encode()) < DEFAULT_EXPORT.stat().st_size
    assert hashlib.sha256(DEFAULT_EXPORT.read_bytes()).digest() == before
