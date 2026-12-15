"""Derived diagnostics for paired protocol 1.1 traces. Never rescore or drop a row."""
import argparse
from collections import Counter
import json
from pathlib import Path

from scripts.evaluate_semantic_understanding import FIXTURES, load_split, summarize
from scripts.semantic_reference import ROOT, sha256
from scripts.semantic_scoring import FAIL, NA, PASS, UNKNOWN
from vnbizgraph.chatbot.entity_linking import normalize


def exact(checks):
    statuses = {checks[key] for key in ("intent", "relations", "ordered_plan", "direction",
                                      "entity_linking", "aggregation", "temporal", "ranking")}
    return FAIL if FAIL in statuses else UNKNOWN if UNKNOWN in statuses else PASS


def mentions(row, case, *, raw=False):
    wanted = [normalize(b["name"]) for b in case["semantic"]["bindings"]]
    if not wanted:
        return NA
    request = row.get("understanding")
    if raw:
        turns = row.get("turns")
        outputs = [c.get("raw") for c in turns[-1]["model_calls"] if c.get("relation_request")] if turns else []
        request = parsed(outputs[-1]) if outputs else None
    if not isinstance(request, dict) or not isinstance(request.get("mentions"), list):
        return UNKNOWN
    if not all(isinstance(m, dict) and isinstance(m.get("text"), str) for m in request["mentions"]):
        return FAIL
    seen = [normalize(m["text"]) for m in request["mentions"]]
    return PASS if seen == wanted else FAIL


def parsed(text):
    try:
        return json.loads(text)
    except (TypeError, ValueError):
        return None


def diagnostics(rows, cases):
    turns = [turn for row in rows for turn in row.get("turns", [])]
    calls = [call for turn in turns for call in turn["model_calls"]]
    drafts = [call for call in calls if call.get("relation_request")]
    metrics = {}
    for row in rows:
        case = cases[row["id"]]
        metrics[row["id"]] = dict(exact=exact(row["checks"]), mentions=mentions(row, case),
                                  raw_mentions=mentions(row, case, raw=True))
    return dict(
        semantic_exact=Counter(m["exact"] for m in metrics.values()),
        normalized_raw_names=Counter(m["raw_mentions"] for m in metrics.values()),
        normalized_names_after_qualification=Counter(m["mentions"] for m in metrics.values()),
        stages=Counter(call["stage"] for call in calls),
        json_objects=sum(isinstance(parsed(c.get("raw")), dict) for c in drafts),
        returned_drafts=sum("raw" in c for c in drafts), draft_requests=len(drafts),
        validated_final=sum(bool(row.get("understanding")) for row in rows),
        extra_http_requests=len(calls)-sum(t["understanding_calls"]+t["expected_answer_calls"] for t in turns),
        per_case=metrics,
    )


def compare(baseline, candidate, cases):
    for key in ("fixture_sha256", "protocol", "evaluator_version", "fixture_format", "config", "harness_hashes", "mode"):
        if baseline[key] != candidate[key]:
            raise ValueError("Incompatible " + key)
    left, right = baseline["rows"], candidate["rows"]
    for run in (baseline, candidate):
        if run["aggregate"] != summarize(run["rows"]) or [r["id"] for r in run["rows"]] != list(cases):
            raise ValueError("Aggregate or membership mismatch")
    pairs = list(zip(left, right, strict=True))
    changes = {}
    for key in baseline["rows"][0]["checks"]:
        changes[key] = {
            "gained": [a["id"] for a,b in pairs if a["checks"][key] != PASS and b["checks"][key] == PASS],
            "lost": [a["id"] for a,b in pairs if a["checks"][key] == PASS and b["checks"][key] != PASS],
        }
    return dict(baseline=diagnostics(left, cases), candidate=diagnostics(right, cases), changes=changes)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    meta, cases = load_split(FIXTURES / "semantic_development.json", args.manifest)
    reports = [json.loads(p.read_text(encoding="utf-8")) for p in (args.baseline, args.candidate)]
    for report in reports:
        if report["fixture_sha256"] != meta["fixture_sha256"] or report["mode"] != "once":
            raise ValueError("Expected a single run of this development split")
        for name in ("semantic_scoring.py", "semantic_reference.py", "evaluate_semantic_understanding.py"):
            if report["harness_hashes"][name] != sha256(ROOT / "scripts" / name):
                raise ValueError("Harness mismatch")
    output = compare(*reports, {case["id"]: case for case in cases})
    output["input_hashes"] = {p.name: sha256(p) for p in (args.baseline, args.candidate, args.manifest)}
    with args.output.open("x", encoding="utf-8") as stream:
        json.dump(output, stream, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
