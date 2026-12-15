"""Read-only analysis of the three frozen-development runs and the separate 16K timing trace."""
from collections import Counter
import json
from statistics import median
import sys
from pathlib import Path

from scripts.compare_semantic_runs import diagnostics
from scripts.evaluate_semantic_understanding import FIXTURES, load_split, summarize
from scripts.semantic_reference import ROOT, sha256
from scripts.semantic_scoring import PASS, FAIL, semantic_checks
from vnbizgraph.chatbot.understanding import Interpretation


def read(name):
    return json.loads((ROOT/"results"/name).read_text(encoding="utf-8-sig"))


def common(left, right):
    both = (PASS, FAIL)
    result = {}
    for field in next(iter(left.values())):
        ids = [k for k in left if left[k][field] in both and right[k][field] in both]
        result[field] = dict(n=len(ids), before=sum(left[k][field] == PASS for k in ids),
                             after=sum(right[k][field] == PASS for k in ids),
                             lost=[k for k in ids if left[k][field] == PASS and right[k][field] == FAIL],
                             gained=[k for k in ids if left[k][field] == FAIL and right[k][field] == PASS],
                             no_longer_observed=[k for k in left if left[k][field] in both and k not in ids])
    return result


def inspect(run, cases, meta):
    rows = run["rows"]
    if (run["mode"] != "once" or run["fixture_sha256"] != meta["fixture_sha256"]
            or run["aggregate"] != summarize(rows) or [r["id"] for r in rows] != list(cases)):
        raise ValueError("Membership, fixture or aggregate mismatch")
    for name in ("evaluate_semantic_understanding.py", "semantic_scoring.py", "semantic_reference.py"):
        if run["harness_hashes"][name] != sha256(ROOT/"scripts"/name):
            raise ValueError("Modified evaluator")
    diagnostic = diagnostics(rows, cases)
    fields = {r["id"]:dict(r["checks"], **diagnostic["per_case"][r["id"]]) for r in rows}
    calls = [c for r in rows for t in r.get("turns", []) for c in t["model_calls"]]
    tokens = {}
    for stage in ("understanding", "answer"):
        group = [c for c in calls if c["stage"] == stage]
        tokens[stage] = dict(calls=len(group))
        for key in ("input_tokens", "output_tokens"):
            known = [c[key] for c in group if type(c.get(key)) is int]
            tokens[stage][key] = dict(observed=len(known), total=sum(known) if known else None)
    summary = dict(context=run["config"]["model_context_length"], outcomes=run["aggregate"]["outcomes"],
                   fields={k:Counter(values[k] for values in fields.values()) for k in next(iter(fields.values()))},
                   tokens=tokens, latency_seconds=run["aggregate"]["latency_seconds"],
                   coverage={k:diagnostic[k] for k in ("json_objects","draft_requests","validated_final","extra_http_requests")})
    return fields, summary


def audit():
    meta, items = load_split(FIXTURES/"semantic_development.json", ROOT/"results/semantic_v2_manifest.json")
    cases = {c["id"]:c for c in items}
    files = ("semantic_v2_baseline.json", "semantic_v2_revised.json", "qu_verified_development.json")
    baseline, previous, final = [read(n) for n in files]
    trace = read("qu_verified_trace.json")
    if not trace["source_unchanged"] or any(sha256(ROOT/name) != h for name,h in trace["source"].items()):
        raise ValueError("Measured source differs from local source")
    old, a = inspect(baseline, cases, meta)
    revised, b = inspect(previous, cases, meta)
    current, c = inspect(final, cases, meta)
    # Do not feed the supplemental observation into the archived evaluator or its aggregates.
    extra, exceptions, turns = [], [], []
    for row in final["rows"]:
        key = row["id"]
        if row.get("understanding"):
            u = Interpretation.model_validate_json(json.dumps(row["understanding"]))
            if u.degree_definition:
                obs = dict(row["observed"], degree_definition=u.degree_definition)
                checks, _ = semantic_checks(cases[key], obs)
                extra.append(dict(id=key, definition=u.degree_definition, plan=row["plan"]["template"],
                                  status=row["retrieval_status"], frozen=row["checks"]["ranking"],
                                  ranking_with_explicit_definition=checks["ranking"]))
        if row["checks"]["end_to_end"] != PASS:
            exceptions.append(dict(id=key, outcome=row["outcome"], details={k:row.get(k) for k in
                              ("error","review","failures","unsupported","reason") if row.get(k)}))
        turns.extend(row.get("turns", []))
    measured = trace["turns"]
    for turn, r in zip(turns, measured, strict=True):
        if turn["resolved_question"] != r["question"] or r["context"] != trace["context"]:
            raise ValueError("Timing trace mismatch")
    def timing(values):
        return dict(n=len(values), median_ms=median(values), total_ms=sum(values))
    time = dict(understanding=timing([t["latency_ms"]["understanding"] for t in measured]),
                answer=timing([t["answer_ms"] for t in measured]),
                packing=timing([t["pack_ms"] for t in measured]))
    return dict(sha256={n:sha256(ROOT/"results"/n) for n in (*files,"qu_verified_trace.json","semantic_v2_manifest.json")},
                baseline=a, revised=b, final=c, common_baseline_final=common(old,current),
                common_revised_final=common(revised,current), supplemental_degree=extra,
                exceptions=exceptions, stages=time, statuses=Counter(t["status"] for t in measured),
                compiled=sum(t["compiled"] for t in measured),
                compiled_invalid=sum(t["compiled"] and t["status"]=="invalid_plan" for t in measured))


if __name__ == "__main__":
    report = audit()
    with Path(sys.argv[1]).open("x", encoding="utf-8") as out:
        json.dump(report, out, ensure_ascii=False, indent=2)
