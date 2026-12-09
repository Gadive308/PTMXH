"""Check the Phase 8.2 snapshot against Neo4j, its schema export and analytics."""
import argparse
import csv
import json
import math
from collections import Counter

from vnbizgraph.chatbot.config import Settings
from vnbizgraph.chatbot.database import GraphConnection
from vnbizgraph.chatbot.schema import DEFAULT_EXPORT, SchemaManager
from vnbizgraph.database import connect
from vnbizgraph.storage import ROOT, digest, read_json, read_jsonl, save_json
from .remediate_phase82 import DATA, Graph, indexed, verify


def check(refresh_schema=False):
    verify()
    graph = Graph(DATA)
    records = [list(table.values()) for table in (graph.nodes, graph.edges, graph.evidence)]
    fingerprint = digest(json.dumps(records, sort_keys=True, ensure_ascii=False))
    with connect() as driver, driver.session(database="neo4j") as s:
        nodes = s.run("MATCH (n:VNBusinessEntity) RETURN n.id AS id, labels(n) AS labels, "
                      "n.name AS name, n.aliases AS aliases, n.snapshot AS snapshot")
        seen = set()
        for node in nodes:
            row = graph.nodes[node["id"]]
            if (node["snapshot"] != fingerprint or node["name"] != row["name"]
                    or set(node["labels"]) != {"VNBusinessEntity", row["type"]} or node["aliases"] != row["aliases"]):
                raise ValueError(f"Neo4j node mismatch: {row['id']}")
            seen.add(row["id"])
        if seen != graph.nodes.keys():
            raise ValueError("Neo4j node coverage mismatch")
        edges = s.run("MATCH (a:VNBusinessEntity)-[r]->(b:VNBusinessEntity) WHERE r.dataset='vnbizgraph' "
                      "RETURN a.id AS source, b.id AS target, type(r) AS type, r.id AS id, r.snapshot AS snapshot, "
                      "r.evidence_ids AS ids, r.evidence_json AS evidence, r.temporal_status AS temporal, "
                      "r.review_status AS review, r.event_year AS year")
        seen.clear()
        for item in edges:
            row = graph.edges[item["id"]]
            if (item["id"] in seen or item["snapshot"] != fingerprint
                    or any(item[k] != row[k] for k in ("source", "type", "target"))
                    or item["year"] != row["event_year"] or item["review"] != row["review_status"]
                    or item["temporal"] != row["temporal_status"] or item["ids"] != row["evidence_ids"]
                    or json.loads(item["evidence"]) != [graph.evidence[i] for i in row["evidence_ids"]]):
                raise ValueError(f"Neo4j relationship mismatch: {row['id']}")
            seen.add(row["id"])
        if seen != graph.edges.keys():
            raise ValueError("Neo4j relationship coverage mismatch")

    results = ROOT / "results"
    analysis = read_json(results / "network_analysis.json")
    metrics = read_json(results / "node_metrics.json")
    imported = read_json(results / "neo4j_verification.json")
    if any(blob["snapshot"] != fingerprint for blob in (analysis, metrics, imported)):
        raise ValueError("Analytics/import fingerprint mismatch")
    if (analysis["nodes"], analysis["edges"]) != (len(graph.nodes), len(graph.edges)):
        raise ValueError("Analytics graph totals differ")
    rows = indexed(metrics["nodes"])
    membership = indexed(read_jsonl(results / "community_membership.jsonl"))
    with (results / "node_metrics.csv").open(encoding="utf-8-sig", newline="") as f:
        flat = indexed(list(csv.DictReader(f)))
    if not (rows.keys() == membership.keys() == flat.keys() == graph.nodes.keys()):
        raise ValueError("Analytics node IDs differ")
    for nid, row in rows.items():
        if (row["name"] != graph.nodes[nid]["name"] or row["type"] != graph.nodes[nid]["type"]
                or membership[nid]["community"] != row["community"] or membership[nid]["name"] != row["name"]
                or any(flat[nid][k] != str(v) for k, v in row.items())):
            raise ValueError(f"Analytics row mismatch: {nid}")
    communities = Counter(r["community"] for r in rows.values())
    if sorted(communities.values(), reverse=True) != analysis["community_sizes"] or not math.isclose(
            sum(r["pagerank"] for r in rows.values()), 1.0, abs_tol=1e-8):
        raise ValueError("Community membership or PageRank mismatch")

    with GraphConnection(Settings.load()) as live:
        if refresh_schema:
            metadata = live.schema_metadata()
            # Preserve the existing export ordering and property descriptions.
            export = read_json(DEFAULT_EXPORT)
            for field in ("node_counts", "relationship_patterns"):
                def signature(row):
                    return json.dumps({k: v for k, v in row.items() if k != "count"}, sort_keys=True)
                counts = {signature(row): row["count"] for row in metadata[field]}
                if {signature(row) for row in export[field]} != counts.keys():
                    raise ValueError(f"Unexpected schema patterns in {field}")
                for row in export[field]:
                    row["count"] = counts[signature(row)]
            if SchemaManager(export).verify_live(live):
                raise ValueError("Unexpected schema change beyond observed counts")
            save_json(DEFAULT_EXPORT, export)
        if SchemaManager.load().verify_live(live):
            raise ValueError("Schema export differs from Neo4j")
    print(f"{fingerprint}: {len(rows)} nodes, {len(graph.edges)} relationships, "
          f"{len(communities)} communities. Neo4j, schema and analytics verified.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--refresh-schema", action="store_true", help="Update only measured counts in the JSON export")
    check(parser.parse_args().refresh_schema)
