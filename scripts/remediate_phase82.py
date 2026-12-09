"""Replay the reviewed Phase 8.2 edits, or verify the resulting release files."""
import argparse
import csv
import hashlib
import json
import shutil
from collections import Counter, defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory

from vnbizgraph.mentions import name_key
from vnbizgraph.schema import RELATIONS
from vnbizgraph.storage import ROOT, digest, read_jsonl, save_json, write_jsonl
from .phase82_rules import apply_rules

DATA = ROOT / "data/processed"
BACKUP = ROOT / "checkpoints/phase82-backend-baseline-474"
REPORT = ROOT / "results/phase82_remediation.json"
PRE_BINDINGS = ROOT / "checkpoints/phase82-pre-bindings"
# The Phase 8.2 audit authenticates the six allowed intermediate file hashes.
PHASE82_REPORT_HASH = "9f5df407a69648fd574dca51d7bad44bafa7efc6d9e640bcffd5314cf812694d"
ORIGINAL = {
    "nodes.jsonl": "d96dd9e98b2ce5fc23aa4159c086e164e2f476ec723722d36fd2dcd26ddec49d",
    "edges.jsonl": "1e01dd8e360f0697524f53c9df8e6009f2fb36ff7ac0bc24b13e9893e02dba55",
    "evidence.jsonl": "6612cfbcca0c785876028a9f3c3ae4c958082881de8d3476458f0f476aebf90d",
}
CSV_ORIGINAL = {
    "nodes.csv": "7576964478fbbb8f9db01750ff10b33f4118e2883982cd752f4b1e651ab69d63",
    "edges.csv": "acbca22dc6dc8e0a449a09c7681b87062dff0fdf0781708705bc81e034a0a517",
    "evidence.csv": "409283c3dfb7394a0f02796092d76730e7eba030f077ac395375f7a42c93023b",
}


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def indexed(rows):
    result = {row["id"]: row for row in rows}
    if len(result) != len(rows):
        raise ValueError("Duplicate record IDs")
    return result


def edge_id(source, relation, target, year):
    return "edge:" + digest("|".join((source, relation, target, year or "")))[:24]


class Graph:
    def __init__(self, folder):
        self.nodes, self.edges, self.evidence = (
            indexed(read_jsonl(folder / name)) for name in ORIGINAL
        )
        self.log = []

    def used_nodes(self):
        return {edge[k] for edge in self.edges.values() for k in ("source", "target")}

    def used_evidence(self):
        return {i for edge in self.edges.values() for i in edge["evidence_ids"]}

    def validate(self):
        bound = set()
        for e in self.edges.values():
            rel = RELATIONS.get(e["type"])
            if not rel or e["source"] == e["target"]:
                raise ValueError(f"Invalid relationship {e['id']}")
            endpoints = [self.nodes[e[k]] for k in ("source", "target")]
            if any(node["type"] not in rel[k] for node, k in zip(endpoints, ("source", "target"))):
                raise ValueError(f"Invalid endpoint label {e['id']}")
            if not any(n["in_vietnam_scope"] for n in endpoints):
                raise ValueError(f"No local endpoint {e['id']}")
            if e["id"] != edge_id(e["source"], e["type"], e["target"], e["event_year"]):
                raise ValueError(f"Invalid semantic edge ID {e['id']}")
            ids = e["evidence_ids"]
            if not ids or len(ids) != len(set(ids)):
                raise ValueError(f"Missing or duplicate evidence {e['id']}")
            for i in ids:
                if i in bound:
                    raise ValueError(f"Evidence bound to multiple edges: {i}")
                bound.add(i)
                ev = self.evidence[i]
                if not ev["raw_excerpt"].strip() or not ev["locator"] or not ev["revision_url"].endswith(f"oldid={ev['revision_id']}"):
                    raise ValueError(f"Missing source provenance {i}")
        if self.used_nodes() != self.nodes.keys():
            raise ValueError("Isolated nodes")
        if any(not n["pages"] and not n.get("mentions") for n in self.nodes.values()):
            raise ValueError("Source-only node lacks naming evidence")

    def stats(self):
        return {"nodes": len(self.nodes), "labels": dict(Counter(n["type"] for n in self.nodes.values())),
                "edges": len(self.edges), "types": dict(Counter(e["type"] for e in self.edges.values())),
                "evidence": len(self.evidence), "referenced_evidence": len(self.used_evidence())}

    def normalize_bindings(self, original):
        owners = defaultdict(list)
        for edge in self.edges.values():
            for i in edge["evidence_ids"]:
                owners[i].append(edge["id"])
        previous = {i: e["id"] for e in original.edges.values() for i in e["evidence_ids"]}
        mappings = []
        for source_id, edges in sorted(owners.items()):
            if len(edges) <= 1:
                continue
            keeper = previous.get(source_id)
            if keeper not in edges:
                keeper = min(edges)
            for eid in sorted(set(edges) - {keeper}):
                binding = "ev:" + digest(f"phase82.binding|{source_id}|{eid}")[:24]
                if binding in self.evidence:
                    raise ValueError(f"Evidence ID collision: {binding}")
                self.evidence[binding] = dict(self.evidence[source_id], id=binding, source_evidence_id=source_id)
                ids = self.edges[eid]["evidence_ids"]
                ids[ids.index(source_id)] = binding
                mappings.append(dict(source_evidence_id=source_id, original_id_owner=keeper,
                                     binding_id=binding, edge_id=eid))
        return mappings

    def observe(self, nid, name, anchor, evid):
        ev = self.evidence[evid]
        if name not in ev["raw_excerpt"]:
            raise ValueError(f"Missing name in {evid}: {name}")
        node = self.nodes[nid]
        obs = {k: ev[k] for k in ("language", "page_id", "revision_id", "revision_url", "locator")}
        obs.update(name_in_source=name, anchor=anchor, type_basis=node["type"] + " relation slot")
        mentions = node.setdefault("mentions", [])
        if obs not in mentions:
            mentions.append(obs)

    def mention(self, name, kind, anchor, evid, local=False):
        identity = anchor if kind == "Person" else "exact_corporate_name"
        key = name_key(name)
        nid = "mention:" + digest("|".join((kind, identity, key)))[:24]
        if nid in self.nodes:
            raise ValueError(f"Expected a new mention: {nid}")
        self.nodes[nid] = dict(id=nid, name=name, type=kind, aliases=[name], pages=[], death_year=None,
                               in_vietnam_scope=local, identity_anchor=identity, normalized_name=key,
                               identity_method="source_typed_name",
                               identity_status="context_qualified" if kind == "Person" else "exact_name_unlinked")
        self.observe(nid, name, anchor, evid)
        self.log.append(dict(node=nid, reason="New typed name in cited relationship field or sentence.", evidence=[evid]))
        return nid

    def scope_from_revision(self, nid, lang, pid, rid, excerpt):
        raw = ROOT / "data/raw_revisions" / lang / f"{pid}-{rid}.json"
        page = json.loads(raw.read_text(encoding="utf-8"))
        if (page["page_id"], page["revision_id"]) != (pid, rid) or excerpt not in page["wikitext"] or digest(page["wikitext"]) != page["sha256"]:
            raise ValueError(f"Local operating sites not established by {raw.name}")
        self.nodes[nid]["in_vietnam_scope"] = True
        self.log.append(dict(node=nid, reason="Reviewed local operating sites for Emotiv founder coverage.",
                             revision_url=page["revision_url"], excerpt=excerpt))

    def rename(self, nid, name, aliases):
        node = self.nodes[nid]
        self.log.append(dict(node=nid, old_name=node["name"], name=name, reason="Normalize the name to its sourced spelling and boundaries.",
                             source_revisions=sorted({m["revision_url"] for m in node["mentions"]})))
        node.update(name=name, aliases=sorted({name, *aliases}), normalized_name=name_key(name))

    def put(self, template, changes, ids):
        row = dict(template, **changes)
        key = edge_id(row["source"], row["type"], row["target"], row["event_year"])
        existing = self.edges.get(key)
        retained = set(existing["evidence_ids"]) if existing else set()
        retained.update(ids)
        if not retained:
            raise ValueError("Empty reviewed edge")
        observations = [self.evidence[i] for i in sorted(retained)]
        if existing and existing["split"] == "development":
            row["split"] = "development"
        row.update(id=key, evidence_ids=sorted(retained), review_status="source_reviewed_phase82",
                   methods=sorted({v["method"] for v in observations}),
                   temporal_status=sorted({v["attributes"]["temporal_status"] for v in observations}))
        self.edges[key] = row
        return key

    def replace(self, key, changes, reason):
        old = self.edges.pop("edge:" + key)
        ids = old["evidence_ids"]
        existing = set(self.edges)
        outputs = [self.put(old, change, ids) for change in changes]
        self.log.append(dict(old_edge=old["id"], old_triple=[old["source"], old["type"], old["target"]],
                             replacement_edges=outputs, coalesced_into=sorted(existing.intersection(outputs)),
                             evidence=ids, reason=reason))

    def split(self, key, side, nids, reason):
        self.replace(key, [{side: nid} for nid in nids], reason)

    def redirect(self, key, side, nid, reason):
        self.split(key, side, [nid], reason)

    def add_from(self, key, *, reason, source=None, relation=None, evidence=None):
        old = self.edges["edge:" + key]
        ids = evidence or old["evidence_ids"]
        if not set(ids) <= set(old["evidence_ids"]):
            raise ValueError("Unexpected supporting evidence")
        changes = {"source": source or old["source"], "type": relation or old["type"]}
        new = self.put(old, changes, ids)
        self.log.append(dict(add_edge=new, reason=reason, evidence=ids))

    def merge(self, old, new, reason, keep_aliases=True):
        other, node = self.nodes[old], self.nodes[new]
        if other["pages"] or other["type"] != node["type"]:
            raise ValueError("Unexpected merge of article or incompatible types")
        if keep_aliases:
            node["aliases"] = sorted(set(node["aliases"] + other["aliases"]))
        for field in ("mentions", "alias_evidence", "identity_cautions"):
            for item in other.get(field, []):
                if item not in node.setdefault(field, []):
                    node[field].append(item)
        node["merged_ids"] = sorted({*node.get("merged_ids", []), old, *other.get("merged_ids", [])})
        node["in_vietnam_scope"] |= other["in_vietnam_scope"]
        for edge in list(self.edges.values()):
            changes = {k: new for k in ("source", "target") if edge[k] == old}
            if changes:
                self.replace(edge["id"].removeprefix("edge:"), [changes], reason)
        self.log.append(dict(merged_node=old, canonical_node=new, reason=reason))


def export_csv(path, rows):
    fields = list(dict.fromkeys(k for row in rows for k in row))
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        for row in rows:
            writer.writerow({k: json.dumps(v, ensure_ascii=False) if isinstance(v, (list, dict)) else v
                             for k, v in row.items()})


def backup():
    BACKUP.mkdir(parents=True, exist_ok=True)
    for name, expected in (ORIGINAL | CSV_ORIGINAL).items():
        target = BACKUP / name
        if not target.exists():
            if name in CSV_ORIGINAL and not (DATA / name).exists():
                continue
            if sha(DATA / name) != expected:
                raise ValueError(f"Unrecognized original {name}; keep the current file")
            with (DATA / name).open("rb") as src, target.open("xb") as dest:
                shutil.copyfileobj(src, dest)
        if sha(target) != expected:
            raise ValueError(f"Unexpected backup hash for {name}")
    if not (BACKUP / "sha256.json").exists():
        save_json(BACKUP / "sha256.json", {p: h for p, h in (ORIGINAL | CSV_ORIGINAL).items() if (BACKUP / p).exists()})


def migration_hashes():
    prior = PRE_BINDINGS / REPORT.name
    if not prior.exists():
        if not REPORT.exists() or sha(REPORT) != PHASE82_REPORT_HASH:
            return {}
        files = json.loads(REPORT.read_text(encoding="utf-8"))["sha256"]
        if any(sha(DATA / name) != value for name, value in files.items()):
            raise ValueError("Cannot checkpoint an unverified Phase 8.2 snapshot")
        PRE_BINDINGS.parent.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(dir=PRE_BINDINGS.parent) as staging:
            archive = Path(staging) / "snapshot"
            archive.mkdir()
            for name in files:
                shutil.copyfile(DATA / name, archive / name)
            shutil.copyfile(REPORT, archive / REPORT.name)
            save_json(archive / "sha256.json", files | {REPORT.name: PHASE82_REPORT_HASH})
            archive.rename(PRE_BINDINGS)
    if sha(prior) != PHASE82_REPORT_HASH:
        raise ValueError("Unexpected Phase 8.2 checkpoint report")
    files = json.loads(prior.read_text(encoding="utf-8"))["sha256"]
    if any(sha(PRE_BINDINGS / name) != value for name, value in files.items()):
        raise ValueError("Phase 8.2 checkpoint hash mismatch")
    return files


def diff(before, after):
    return {"added": sorted(after.keys() - before.keys()), "removed": sorted(before.keys() - after.keys()),
            "modified": sorted(k for k in before.keys() & after.keys() if before[k] != after[k])}


def run():
    backup()
    prior = migration_hashes()
    original = Graph(BACKUP)
    original.validate()
    graph = Graph(BACKUP)
    apply_rules(graph)
    for nid in graph.nodes.keys() - graph.used_nodes():
        del graph.nodes[nid]
    mappings = graph.normalize_bindings(original)
    graph.validate()
    retired = original.used_evidence() - graph.used_evidence()
    intentional = {i for log in graph.log if log.get("replacement_edges") == [] for i in log["evidence"]}
    if retired - intentional:
        raise ValueError("Lost evidence from a retained assertion")
    with TemporaryDirectory(dir=DATA) as stage:
        folder = Path(stage)
        for name, records in (("nodes", graph.nodes), ("edges", graph.edges), ("evidence", graph.evidence)):
            rows = list(records.values()) if name == "evidence" else [records[i] for i in sorted(records)]
            write_jsonl(folder / f"{name}.jsonl", rows)
            export_csv(folder / f"{name}.csv", rows)
        hashes = {p.name: sha(p) for p in sorted(folder.iterdir())}
        # Check all destinations before replacing any; a partial publish may
        # be replayed from the immutable backup without accepting a third state.
        for name, expected in hashes.items():
            path = DATA / name
            if path.exists() and sha(path) not in {(ORIGINAL | CSV_ORIGINAL)[name], prior.get(name), expected}:
                raise ValueError(f"Unexpected working file {name}")
        snapshot = fingerprint(graph)
        report = {"revision": "phase82.1", "parent_sha256": ORIGINAL, "sha256": hashes, "snapshot": snapshot,
                  "before": original.stats(), "after": graph.stats(),
                  "nodes": diff(original.nodes, graph.nodes), "edges": diff(original.edges, graph.edges),
                  "retired_nodes": {k: original.nodes[k]["name"] for k in sorted(original.nodes.keys() - graph.nodes.keys())},
                  "evidence_changes": len(mappings), "binding_mappings": mappings,
                  "newly_unreferenced_archived_evidence": sorted(retired),
                  "operations": graph.log}
        staged_report = folder / REPORT.name
        save_json(staged_report, report)
        if REPORT.exists() and sha(REPORT) not in {PHASE82_REPORT_HASH, sha(staged_report)}:
            raise ValueError("Unexpected remediation report; keep the current file")
        for name, expected in hashes.items():
            if not (DATA / name).exists() or sha(DATA / name) != expected:
                (folder / name).replace(DATA / name)
        if not REPORT.exists() or sha(REPORT) != sha(staged_report):
            staged_report.replace(REPORT)
    return verify()


def fingerprint(graph):
    rows = [[r[i] for i in sorted(r)] for r in (graph.nodes, graph.edges)]
    rows.append(list(graph.evidence.values()))
    return digest(json.dumps(rows, sort_keys=True, ensure_ascii=False))


def verify():
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    for name, expected in report["sha256"].items():
        if sha(DATA / name) != expected:
            raise ValueError(f"Revision checksum mismatch: {name}")
    graph = Graph(DATA)
    graph.validate()
    if graph.stats() != report["after"] or fingerprint(graph) != report["snapshot"]:
        raise ValueError("Snapshot differs from report")
    return graph.stats()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify", action="store_true", help="Read-only verification of the corrected release")
    args = parser.parse_args()
    print(json.dumps(verify() if args.verify else run(), ensure_ascii=False))
