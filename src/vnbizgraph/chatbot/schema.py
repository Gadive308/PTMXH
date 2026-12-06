"""Observed Neo4j schema, with directed label-set patterns and scoped properties."""
import argparse
from collections import defaultdict
from dataclasses import dataclass
import json
from pathlib import Path
import re

from .config import Settings
from .database import GraphConnection

DEFAULT_EXPORT = Path(__file__).resolve().parents[3] / "results/chatbot_schema.json"
LabelSet = tuple[str, ...]
Pattern = tuple[LabelSet, str, LabelSet]


def _name(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("Expected a nonempty schema name")
    return value


def _names(values):
    if not isinstance(values, list):
        raise ValueError("Expected a list of schema names")
    return tuple(sorted({_name(v) for v in values}))


def _type_names(expression):
    # The metadata procedures encode identifiers as :`Label`:`Second Label`.
    token = r":(?:`((?:[^`]|``)+)`|([\w]+))"
    if not re.fullmatch(f"(?:{token})+", expression):
        raise ValueError(f"Invalid schema type expression: {expression!r}")
    return tuple(sorted({(quoted or bare).replace("``", "`") for quoted, bare in re.findall(token, expression)}))


def _unique(dest, key, value):
    if key in dest and dest[key] != value:
        raise ValueError(f"Conflicting schema records for {key!r}")
    dest[key] = value


@dataclass(frozen=True)
class Property:
    types: tuple[str, ...]
    mandatory: bool


class SchemaManager:
    def __init__(self, data: dict):
        required = ("node_labels", "relationship_types", "node_counts", "relationship_patterns",
                    "node_properties", "relationship_properties")
        if not isinstance(data, dict) or any(not isinstance(data.get(k), list) for k in required):
            raise ValueError("Missing or malformed schema section")
        try:
            self.labels = frozenset(_name(r["label"]) for r in data["node_labels"])
            self.relationship_types = frozenset(_name(r["relationshipType"]) for r in data["relationship_types"])
            self.node_counts: dict[LabelSet, int] = {}
            self.pattern_counts: dict[Pattern, int] = {}
            for row in data["node_counts"]:
                group = _names(row["labels"])
                if not self.labels.issuperset(group):
                    raise ValueError(f"Undeclared node label in {group}")
                _unique(self.node_counts, group, self._count(row))
            for row in data["relationship_patterns"]:
                pattern = (_names(row["source_labels"]), _name(row["relationship"]), _names(row["target_labels"]))
                source, rel, target = pattern
                if source not in self.node_counts or target not in self.node_counts or rel not in self.relationship_types:
                    raise ValueError(f"Undeclared pattern endpoint or relationship: {pattern}")
                _unique(self.pattern_counts, pattern, self._count(row))
            self.node_properties = {}
            self.relationship_properties = {}
            for row in data["node_properties"]:
                group = _names(row["nodeLabels"])
                if group not in self.node_counts or (group and _type_names(row["nodeType"]) != group):
                    raise ValueError(f"Inconsistent node property owner: {group}")
                self._add_property(self.node_properties, group, row)
            for row in data["relationship_properties"]:
                owners = _type_names(row["relType"])
                if len(owners) != 1 or owners[0] not in self.relationship_types:
                    raise ValueError(f"Inconsistent relationship property owner: {owners}")
                self._add_property(self.relationship_properties, owners[0], row)
        except (KeyError, TypeError) as exc:
            raise ValueError(f"Malformed schema record: {exc}") from exc

    @staticmethod
    def _count(row):
        count = row["count"]
        if type(count) is not int or count <= 0:
            raise ValueError(f"Invalid observed count: {count!r}")
        return count

    @staticmethod
    def _add_property(dest, owner, row):
        if row["propertyName"] is None and row["propertyTypes"] is None:
            return  # Neo4j can report owners with no properties.
        prop = _name(row["propertyName"])
        types = _names(row["propertyTypes"])
        if not types or type(row["mandatory"]) is not bool:
            raise ValueError(f"Invalid property metadata for {prop}")
        _unique(dest, (owner, prop), Property(types, row["mandatory"]))

    @classmethod
    def load(cls, path: Path = DEFAULT_EXPORT):
        with Path(path).open(encoding="utf-8-sig") as stream:
            return cls(json.load(stream))

    def has_label(self, label: str) -> bool:
        return label in self.labels

    def properties_for_label(self, label: str) -> frozenset[str]:
        """Properties observed on any node with this label; exact metadata is keyed by full label set."""
        return frozenset(name for (group, name) in self.node_properties if label in group)

    def has_node_property(self, label: str, name: str) -> bool:
        return name in self.properties_for_label(label)

    def has_relationship_property(self, relationship: str, name: str) -> bool:
        return (relationship, name) in self.relationship_properties

    def patterns_for(self, relationship: str) -> tuple[Pattern, ...]:
        return tuple(sorted(p for p in self.pattern_counts if p[1] == relationship))

    def has_pattern(self, source_label: str, relationship: str, target_label: str) -> bool:
        return any(source_label in s and target_label in t for s, _, t in self.patterns_for(relationship))

    def compact(self) -> str:
        """Factor repeated property signatures and sets of directed endpoints."""
        def profiles(owners, properties):
            grouped = defaultdict(list)
            shared = None
            for owner in sorted(owners):
                signature = tuple(sorted((name, p.types, p.mandatory) for (o, name), p in properties.items()
                                         if o == owner))
                grouped[signature].append(owner)
                shared = set(signature) if shared is None else shared.intersection(signature)
            shared = shared or set()

            def describe(fields):
                return {name: {"types": types, "required": required} for name, types, required in sorted(fields)}

            return {"common_properties": describe(shared),
                    "groups": [{"owners": group, "additional_properties": describe(set(signature) - shared)}
                               for signature, group in grouped.items()]}

        directions = defaultdict(list)
        for source, rel, target in sorted(self.pattern_counts):
            directions[source, target].append(rel)
        result = {"labels": sorted(self.labels), "node_label_sets": profiles(self.node_counts, self.node_properties),
                  "relationship_types": profiles(self.relationship_types, self.relationship_properties),
                  "directed_patterns": [{"from": s, "to": t, "types": rels} for (s, t), rels in directions.items()]}
        return json.dumps(result, ensure_ascii=False, separators=(",", ":"))

    def verify_live(self, graph: GraphConnection) -> dict:
        """Compare observed structure and counts. Each difference identifies its owner or pattern."""
        live = SchemaManager(graph.schema_metadata())
        differences = {}
        for field in ("labels", "relationship_types", "node_counts", "pattern_counts", "node_properties", "relationship_properties"):
            exported, observed = getattr(self, field), getattr(live, field)
            if exported == observed:
                continue
            a = set(exported.items()) if isinstance(exported, dict) else exported
            b = set(observed.items()) if isinstance(observed, dict) else observed
            differences[field] = {"export_only": sorted(map(repr, a-b)), "live_only": sorted(map(repr, b-a))}
        return differences


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true")
    parser.add_argument("--compact", action="store_true", help="Print the compact schema")
    args = parser.parse_args()
    schema = SchemaManager.load()
    if args.compact:
        print(schema.compact())
        if not args.live:
            return 0
    print("Export bytes:", DEFAULT_EXPORT.stat().st_size, "Compact UTF-8 bytes:", len(schema.compact().encode()))
    if args.live:
        with GraphConnection(Settings.load()) as graph:
            differences = schema.verify_live(graph)
        print(json.dumps(differences) if differences else "Live schema matches export.")
        return int(bool(differences))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
