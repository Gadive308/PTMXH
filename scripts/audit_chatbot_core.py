"""Replay the frozen Phase 4.7 cases. Write to a new file to preserve the initial run."""
import argparse
from collections import Counter, defaultdict
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
from time import perf_counter

from vnbizgraph.chatbot.config import Settings
from vnbizgraph.chatbot.database import GraphConnection
from vnbizgraph.chatbot.inspect_core import CoreInspector


CASES = Path(__file__).resolve().parents[1] / "tests/fixtures/chatbot_core_audit_cases.json"
# Only the reviewed, fixed read queries in this fixture may go to the reference driver.
FROZEN = "d38839b204dd3056c5fd8fc254e8ac00a77385e2d2b827c2efc4afcf5f99fd57"
HOLDOUT = CASES.with_name("chatbot_core_remediation_holdout.json")
HOLDOUT_HASH = "4a4acf82a168d512c644fe4df346d14ade30a29c362aa76507201d6fa7be6d60"
FINAL_SUITES = {
    "operator": ("chatbot_core_operator_manual.json", "ba5becb1cce1db7a0d2fe708eb5c00540b74da263ca636c86e249b22d47ec314"),
    "manual": ("chatbot_core_final_manual.json", "6cc84db3188bfc173ac73d5ed4112530749d3ca77d617473d7ec36f262cdbb48"),
    "unseen": ("chatbot_core_final_holdout.json", "0289e10a0c981b60c357d4842c7af79aa6831aef59381b6d3e6ff071f44fce4e"),
}
NODE = "MATCH (n:VNBusinessEntity {name:$a}) RETURN n.id AS id,n.name AS name,labels(n) AS labels"
CANDIDATES = """MATCH (n:VNBusinessEntity) WHERE n.name=$a OR $a IN n.aliases
RETURN DISTINCT n.id AS id,n.name AS name,labels(n) AS labels ORDER BY id"""
PATH_DATA = """
WHERE all(edge IN relationships(audit_path) WHERE edge.dataset='vnbizgraph')
RETURN [v IN nodes(audit_path) | {id:v.id,name:v.name,labels:labels(v)}] AS nodes,
 [e IN relationships(audit_path) | {id:e.id,type:type(e),source:startNode(e).id,target:endNode(e).id,
 event_year:e.event_year,temporal_status:e.temporal_status,review_status:e.review_status,
 evidence_ids:e.evidence_ids,embedded:e.evidence_json}] AS edges LIMIT 1001"""


def reference(graph, case, year):
    statements = []

    def read(query, params):
        statements.append(dict(statement=query, parameters=params))
        return graph._read(query, params)

    result = {"statements": statements, "bindings": [], "rows": [], "evidence_problems": []}
    for name in case.get("canonical", []):
        matches = read(NODE, {"a": name})
        if len(matches) != 1:
            raise ValueError(f"Reference name no longer unique: {name}")
        result["bindings"].append(matches[0]["id"])
    spec = case.get("reference")
    if not spec:
        return result
    kind, params = spec["kind"], spec["params"]
    if kind != "paths":
        query = {"candidates": CANDIDATES, "node": NODE, "count": spec.get("query")}[kind]
        result["rows"] = read(query, params)
        return result
    rows = read("MATCH audit_path=" + spec["match"] + PATH_DATA, params)
    if len(rows) >= 1001:
        raise ValueError("Fixture exceeds comparison budget")
    result["display_cap"] = min(case.get("limit") or graph.settings.max_query_results, graph.settings.max_query_results)
    for row in rows:
        verdicts = []
        for edge in row["edges"]:
            embedded = json.loads(edge.pop("embedded") or "[]")
            ids = {record.get("id") for record in embedded
                   if record.get("revision_url") and record.get("raw_excerpt")}
            if not edge["evidence_ids"] or set(edge["evidence_ids"]) != ids:
                result["evidence_problems"].append(edge["id"])
            event = int(edge["event_year"]) if edge["event_year"] else None
            mode = case.get("temporal")
            if mode == "current":
                verdicts.append(None)
            elif mode == "historical":
                past = "historical" in (edge["temporal_status"] or []) or (event and event < year)
                verdicts.append(True if past else None)
            elif mode == "as_of":
                verdicts.append(None if event is None else event == case["year"])
            else:
                verdicts.append(True)
        if False not in verdicts:
            result["rows"].append(dict(**row, uncertain=None in verdicts))
    return result


def normalized(record):
    record = dict(record)
    for field in ("labels", "evidence_ids", "temporal_status", "review_status"):
        if isinstance(record.get(field), list):
            record[field] = sorted(record[field])
    return record


def path_key(nodes, edges):
    return (tuple(nodes), tuple(edges))


def compare(case, ref, trace):
    problems = defaultdict(list)

    def check(stage, condition, reason):
        if not condition:
            problems[stage].append(reason)

    if trace["error"]:
        error = trace["error"]
        problems[error["stage"]].append(str(error))
        return problems
    request, links, plan = trace["understanding"], trace["linking"], trace["plan"]
    result = trace["retrieval"]
    for field, expected in {"intent": case["intent"], "temporal": case.get("temporal", "unspecified"),
                            "aggregation": case.get("aggregation", "none"), "ranking": case.get("ranking", "none"),
                            "limit": case.get("limit")}.items():
        actual = request["temporal"]["mode"] if field == "temporal" else request[field]
        check("understanding", actual == expected, f"{field}: {actual!r} != {expected!r}")
    for field, key in (("relationship_hints", "hints"), ("analytics", "analytics")):
        check("understanding", sorted(request[field]) == sorted(case.get(key, [])), f"{field}: {request[field]}")
    for field in ("expected_label", "hops"):
        if field in case:
            check("understanding", request[field] == case[field], f"{field}: {request[field]}")
    mentions = [m["text"] for m in request["mentions"]]
    check("understanding", mentions == case.get("mentions", []), f"mentions: {mentions}")
    check("linking", list(plan["entity_ids"]) == ref["bindings"], f"bindings: {plan['entity_ids']}")
    if "method" in case and links:
        check("linking", links[0]["candidates"] and links[0]["candidates"][0]["method"] == case["method"],
              "alias method mismatch")
    if "link" in case:
        candidates = {row["id"] for row in ref["rows"]}
        cardinality = len(candidates) > 1 if case["link"] == "ambiguous" else not candidates
        check("reference", cardinality, "candidate population changed")
        check("linking", len(links) == 1 and links[0]["status"] == case["link"] and
              {c["id"] for c in links[0]["candidates"]} == candidates, "unresolved candidates differ")
    status = case["status"]
    should_read = status in {"success", "empty", "insufficient_temporal_evidence"}
    if should_read:
        check("planning", plan["state"] == "ready", plan["reason"] or "not ready")
    check("compilation", (trace["compiled"] is not None) == should_read, "read decision differs")
    check("retrieval", result["status"] == status, f"status: {result['status']} != {status}")
    if "refs" in case:
        check("understanding", request.get("context_references") == case["refs"], "referential spans/number differ")
    if "clarification_kind" in case:
        check("retrieval", result.get("clarification_kind") == case["clarification_kind"] and bool(result["reason"]),
              "incorrect clarification category or missing explanation")
    if case["intent"] == "path_search" and result["paths"]:
        lengths = [len(p["relationships"]) for p in result["paths"]]
        check("retrieval", lengths == sorted(lengths), "shorter supported paths should appear first")
    if "count_target" in case:
        check("planning", plan.get("count_target") == case["count_target"], "incorrect aggregation target")
    if "existence" in case:
        check("retrieval", result.get("existence") == case["existence"], "incorrect evidence verdict")
    kind = case.get("reference", {}).get("kind")
    rows = ref["rows"]
    if kind == "count":
        check("retrieval", result["aggregation"] == rows[0], f"count: {result['aggregation']} != {rows[0]}")
    if kind == "node":
        actual = [{k: row[k] for k in ("id", "name", "labels")} for row in result["nodes"]]
        check("retrieval", [normalized(n) for n in actual] == [normalized(n) for n in rows], "node mismatch")
    if kind == "paths":
        check("reference", not ref["evidence_problems"], "missing embedded revision/excerpt for evidence ID")
        check("reference", bool(rows) == (status != "empty"), "fixture population changed")
        cap = ref.get("display_cap", len(rows))
        if len(rows) > cap:
            # Production orders by evidence certainty then length. All ties at the
            # last display slot are valid; compare each returned trail in full.
            def priority(row):
                return row["uncertain"], len(row["edges"])

            def identity(row):
                return path_key((n["id"] for n in row["nodes"]), (e["id"] for e in row["edges"]))

            cutoff = sorted(map(priority, rows))[cap-1]
            chosen = {path_key(p["nodes"], p["relationships"]) for p in result["paths"]}
            chosen.update(path_key((n["id"] for n in p["nodes"]), (e["id"] for e in p["relationships"]))
                          for p in result["uncertain_paths"])
            check("retrieval", len(chosen) == cap, "incorrect number of distinct displayed trails")
            check("retrieval", all(identity(row) in chosen for row in rows if priority(row) < cutoff),
                  "a shorter or better-supported trail was omitted")
            rows = [row for row in rows if identity(row) in chosen and priority(row) <= cutoff]
        for uncertain in (False, True):
            subset = [r for r in rows if r["uncertain"] == uncertain]
            expected_nodes = {n["id"]: normalized(n) for r in subset for n in r["nodes"]}
            expected_edges = {e["id"]: normalized(e) for r in subset for e in r["edges"]}
            expected_paths = Counter(path_key((n["id"] for n in r["nodes"]), (e["id"] for e in r["edges"]))
                                     for r in subset)
            if uncertain:
                paths = result["uncertain_paths"]
                nodes = [n for p in paths for n in p["nodes"]]
                edges = [e for p in paths for e in p["relationships"]]
                actual_paths = Counter(path_key((n["id"] for n in p["nodes"]), (e["id"] for e in p["relationships"]))
                                       for p in paths)
            else:
                nodes, edges = result["nodes"], result["relationships"]
                actual_paths = Counter(path_key(p["nodes"], p["relationships"]) for p in result["paths"])
            check("retrieval", {n["id"]: normalized(n) for n in nodes} == expected_nodes, "node records differ")
            check("retrieval", {e["id"]: normalized(e) for e in edges} == expected_edges,
                  "directed edge records, evidence or temporal fields differ")
            check("retrieval", actual_paths == expected_paths, f"ordered paths differ (uncertain={uncertain})")
    return problems


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    suites = parser.add_mutually_exclusive_group()
    suites.add_argument("--holdout", action="store_true", help="Run the separate frozen remediation set")
    suites.add_argument("--final-suite", choices=FINAL_SUITES)
    args = parser.parse_args()
    output = args.output
    if output.exists():
        parser.error("Choose a new output path")
    path, expected_digest = (HOLDOUT, HOLDOUT_HASH) if args.holdout else (CASES, FROZEN)
    if args.final_suite:
        filename, expected_digest = FINAL_SUITES[args.final_suite]
        path = CASES.with_name(filename)
    fixture = path.read_text(encoding="utf-8")
    digest = hashlib.sha256(fixture.encode()).hexdigest()
    if digest != expected_digest:
        raise ValueError("Frozen case manifest changed")
    cases = json.loads(fixture)
    settings = Settings.load()
    start = datetime.now(timezone.utc)
    report = dict(started=start.isoformat(), model=settings.model_name, fixture_sha256=digest, cases=[])
    package = CASES.parents[2] / "src/vnbizgraph/chatbot"
    report["implementation_sha256"] = {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                                       for p in sorted(package.glob("*.py"))}
    with GraphConnection(settings) as graph:
        references = [reference(graph, c, start.year) for c in cases]
        report["references_frozen_at"] = datetime.now(timezone.utc).isoformat()
        runner = CoreInspector(graph, settings)
        for case, ref in zip(cases, references, strict=True):
            then = perf_counter()
            trace = runner.inspect(case["question"])
            seconds = round(perf_counter() - then, 3)
            problems = compare(case, ref, trace)
            report["cases"].append(dict(id=case["id"], category=case["category"], expected=case,
                                        **trace, reference=ref, passed=not problems, failures=problems,
                                        elapsed_seconds=seconds))
            print(case["id"], "FAIL " + ", ".join(problems) if problems else "PASS", flush=True)
    categories = defaultdict(Counter)
    first_failure = Counter()
    for row in report["cases"]:
        categories[row["category"]]["passed" if row["passed"] else "failed"] += 1
        if row["failures"]:
            first_failure[next(iter(row["failures"]))] += 1
    passed = sum(r["passed"] for r in report["cases"])
    report["summary"] = dict(passed=passed, failed=len(cases)-passed, categories=categories,
                             first_failed_check=first_failure)
    report["finished"] = datetime.now(timezone.utc).isoformat()
    with output.open("x", encoding="utf-8") as stream:
        json.dump(report, stream, ensure_ascii=False, indent=2)
        stream.write("\n")
    print(report["summary"])
    return int(passed != len(cases))


if __name__ == "__main__":
    raise SystemExit(main())
