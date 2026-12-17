"""9.14 supplementary checks only. Never launches the development benchmark."""
import argparse
from collections import Counter
from dataclasses import asdict
import json
from math import ceil
from pathlib import Path
import re
from statistics import median
from unittest.mock import patch
from xml.etree import ElementTree

from scripts.audit_qu_final import common, inspect
from scripts.evaluate_answer_quality import CASES, check_answer
from scripts.evaluate_semantic_understanding import FIXTURES, load_split
from scripts.profile_ag914 import settings
from scripts.semantic_reference import graph_reference, sha256
from scripts.verify_ag98 import audit
from vnbizgraph.chatbot.analytics import answer_analytics
from vnbizgraph.chatbot.database import GraphConnection
from vnbizgraph.chatbot.orchestrator import GraphRAGOrchestrator
from vnbizgraph.chatbot.understanding import Interpretation


OUT = Path("results")


def read(name):
    return json.loads((OUT / (name + ".json")).read_text(encoding="utf-8-sig"))


def save(name, data):
    with (OUT / ("ag914_" + name + ".json")).open("x", encoding="utf8", newline="\n") as out:
        json.dump(data, out, ensure_ascii=False, indent=2)
        out.write("\n")


def distribution(values):
    values = sorted(values)
    if not values:
        return {"n": 0}
    return dict(n=len(values), median=median(values), p95=values[ceil(.95 * len(values))-1], total=sum(values))


def counters(rows):
    return dict(methods=Counter(r["method"] for r in rows),
                fallback_reasons=Counter(r["validation"] for r in rows if r["method"] == "fallback"))


def controlled(rows):
    timings = {key:distribution(r["ms"][key] for r in rows if key in r["ms"])
               for key in sorted({k for r in rows for k in r["ms"]})}
    timings["outside_generation_http"] = distribution(
        r["ms"]["total"] - sum(c["http_ms"] for c in r["calls"]) for r in rows)
    models = {}
    for stage in ("qu", "ag"):
        calls = [c for r in rows for c in r["calls"] if c["stage"] == stage]
        models[stage] = {k:distribution(c[k] for c in calls if k in c)
                         for k in ("http_ms", "load_ms", "prompt_eval_ms", "eval_ms", "input", "output")}
    return dict(ms=timings, inference=models, **counters(rows))


def samples():
    before, after = (read("ag914_" + k) for k in ("before", "after"))
    assert before["after"] == after["before"] == after["after"]
    pairs = []
    for x, y in zip(before["rows"], after["rows"], strict=True):
        assert all(x[k] == y[k] for k in ("key", "signature", "paths", "markers", "status", "question"))
        pairs.append(dict(key=x["key"], saved_ms=x["ms"]["total"]-y["ms"]["total"],
                          saved_adapter_ms=x["ms"].get("ag_adapter", 0)-y["ms"].get("ag_adapter", 0)))
    return dict(pairs=pairs, common_residency=after["after"],
                initially_loaded=[bool(d["before"]) for d in (before, after)],
                **{k:dict(first=controlled(d["rows"][:5]), warm=controlled(d["rows"][5:]),
                          all=controlled(d["rows"])) for k,d in (("before", before), ("after", after))})


def stage_summary(prefix):
    trace, run = read(prefix+"_trace"), read(prefix+"_development")
    turns = trace["turns"]
    last = [r["answer"] for r in run["rows"] if r.get("answer")]
    stats = {k:distribution(t["latency_ms"][k] for t in turns if k in t["latency_ms"])
             for k in ("understanding", "linking", "planning", "compilation", "retrieval")}
    for stage in ("pack", "answer"):
        stats[stage] = distribution(t[stage+"_ms"] for t in turns)
    stats["end_to_end"] = distribution(1000*r["latency_seconds"] for r in run["rows"] if r.get("turns"))
    calls = [c for r in run["rows"] for t in r.get("turns", []) for c in t["model_calls"]]
    usage = {}
    for stage in ("understanding", "answer"):
        group = [c for c in calls if c["stage"] == stage]
        usage[stage] = dict(n=len(group), input=sum(c["input_tokens"] for c in group),
                            output=sum(c["output_tokens"] for c in group))
    return dict(ms=stats, calls=usage, runtime=trace["runtime"], scored_turns=counters(last),
                compiled=sum(t["compiled"] for t in turns), exit=trace["exit"])


def signature(claim):
    return {k:v for k,v in claim.items() if k != "text"}


def rubric(graph, cfg):
    """Hold the archived post-QU input fixed. Preserve the old rubric and the separate 9.8 checks."""
    previous = read("ag98_final_quality")
    specs = {c["id"]:c for c in json.loads(CASES.read_text(encoding="utf8"))}
    app = GraphRAGOrchestrator(graph, cfg)
    rows = []
    for old in previous["cases"]:
        key = old["id"]
        row = dict(id=key, question=old["question"], before=old["text"],
                   old_rubric=old["original_rubric"], old_checks=old["checks"])
        rows.append(row)
        if not old["understanding"]:
            row["unavailable"] = old["status"]
            continue
        request = Interpretation.model_validate(old["understanding"])
        with patch.object(app.understanding, "interpret", return_value=request):
            result = app.answer(old["question"], prefer_deterministic=True)
        a = result.answer
        checks = audit(graph, key, result)
        scores = check_answer(specs[key], a) if key in specs else {}
        claims = json.loads(json.dumps([asdict(c) for c in a.claims]))
        row.update(after=a.text, method=a.method, validation=a.validation, status=a.status,
                   checks=checks, original_rubric=scores, coverage=asdict(a.coverage),
                   old_coverage=old["coverage"], old_status=old["status"],
                   same_facts=[signature(c) for c in claims] == [signature(c) for c in old["claims"]],
                   same_sources=[dict(marker=c.marker, relationship=c.reference.relationship_id,
                                      evidence=c.reference.evidence_id, revision=c.reference.provenance.revision_url)
                                 for c in a.citations] == old["sources"])
        print(key, a.status, a.method, row["same_facts"], row["same_sources"], flush=True)
    scored = [r for r in rows if "checks" in r]
    original = [r for r in scored if r["original_rubric"]]
    req = Interpretation(intent="network_metrics", analytics=["average_path_length"], mentions=[],
                         relationship_hints=[], temporal={"mode":"unspecified"}, aggregation="none",
                         ranking="none", hops=None, analytics_scope="largest_connected_component")
    metric = answer_analytics(req)
    assert metric.status == "success"
    summary = dict(old=previous["summary"], compared=len(scored), rubric_n=len(original),
                   rubric_before=sum(all(r["old_rubric"].values()) for r in original),
                   rubric_after=sum(all(r["original_rubric"].values()) for r in original),
                   supplementary_before=sum(all(r["old_checks"].values()) for r in scored),
                   supplementary_after=sum(all(r["checks"].values()) for r in scored), **counters(scored))
    print(summary)
    return dict(version="9.14", method="Fixed 9.8 validated inputs, live read-only graph, adaptive answer policy. "
                "No QU substitution for absent drafts. Language judgments are in the acceptance document.",
                summary=summary, cases=rows,
                analytics=dict(before=read("remediation_913_diagnostics")["live_probes"]["P2"]["metric_text"],
                               after=metric.text))


def verify_claims(graph, answer):
    """Read the directed edges and source revisions for this answer without consulting its renderer."""
    claims = [c for c in answer["claims"] if c["evidence_id"]]
    keys = [(c["relationship_id"], c["evidence_id"]) for c in claims]
    checks = dict(unique=len(keys) == len(set(keys)),
                  warnings_once=all(answer["text"].count(t) == 1
                                    for t in answer["qualifications"] + answer["limitations"]),
                  claims_visible=all(c["text"] in answer["text"] for c in answer["claims"]))
    citations = answer["citations"]
    refs = {(c["reference"]["relationship_id"], c["reference"]["evidence_id"]): c for c in citations}
    checks["bound"] = (set(keys) == set(refs) and len(refs) == len(citations)
                       and [c["marker"] for c in citations] == list(range(1, len(citations)+1))
                       and {int(x) for x in re.findall(r"\[(\d+)\]", answer["text"])} ==
                       {c["marker"] for c in citations})
    verified = 0
    if claims:
        rows = graph._read(
            "MATCH (s:VNBusinessEntity)-[r]->(t:VNBusinessEntity) "
            "WHERE r.dataset='vnbizgraph' AND r.id IN $edges "
            "RETURN r.id AS id, type(r) AS kind, [s.id,t.id] AS pair, [s.name,t.name] AS names, "
            "r.event_year AS year, r.evidence_ids AS ids, r.evidence_json AS records LIMIT 100",
            {"edges":list({k[0] for k in keys})})
        edges = {e["id"]:e for e in rows}
        for key, claim in zip(keys, claims, strict=True):
            if key not in refs or key[0] not in edges:
                continue
            cite = refs[key]
            edge = edges[key[0]]
            record = next((v for v in json.loads(edge["records"]) if v["id"] == key[1]), {})
            src = cite["reference"]["provenance"]
            year = edge["year"] or record.get("attributes", {}).get("event_year")
            verified += int(bool(record.get("raw_excerpt")) and key[1] in edge["ids"] and
                            all(src.get(k) and record.get(k) == src[k] for k in
                                ("page_id", "revision_id", "url", "title", "revision_url", "locator", "method")) and
                            edge["kind"] == claim["relationship_type"] and edge["pair"] == claim["entity_ids"] and
                            all(n in claim["text"] for n in edge["names"]) and
                            re.findall(r"\[(\d+)\]", claim["text"]) == [str(cite["marker"])] and
                            (not year or str(year) == str(claim["event_year"]) and str(year) in claim["text"]))
    checks["source_direction_marker_year"] = verified == len(keys)
    return checks, verified


def suite(name):
    xml = ElementTree.parse(OUT / (name+".xml")).find("testsuite")
    tests = Counter((t.get("classname"), t.get("name")) for t in xml.iter("testcase"))
    return tests, {k:int(xml.get(k)) for k in ("tests", "errors", "skipped", "failures")}


def grounding(graph):
    meta, items = load_split(FIXTURES/"semantic_development.json", OUT/"semantic_v2_manifest.json")
    cases = {c["id"]:c for c in items}
    old, run = read("remediation_913_development"), read("ag914_development")
    trace = read("ag914_trace")
    assert trace["source_unchanged"] and all(sha256(k) == v for k,v in trace["source"].items())
    assert old["config"] == run["config"] and run["mode"] == "once"
    prev, baseline = inspect(old, cases, meta)
    new, current = inspect(run, cases, meta)
    totals, records, exceptions = Counter(), [], []
    for x, y in zip(old["rows"], run["rows"], strict=True):
        key = y["id"]
        if not y.get("answer"):
            detail = dict(id=key, error=y.get("error"))
            if y.get("error") == "Reference mismatch: " + key:
                ref, _ = graph_reference(graph, cases[key])
                detail.update(locked_paths=len(cases[key]["reference"]["paths"]), live_paths=len(ref["paths"]))
            exceptions.append(detail)
            continue
        a, b = x["answer"], y["answer"]
        checks, verified = verify_claims(graph, b)
        checks.update(same_facts=[signature(c) for c in a["claims"]] == [signature(c) for c in b["claims"]],
                      same_sources=a["citations"] == b["citations"], same_coverage=a["coverage"] == b["coverage"],
                      same_warnings=all(a[k] == b[k] for k in ("qualifications", "limitations")),
                      same_paths=all(x[k] == y[k] for k in ("paths", "uncertain_paths", "aggregation")),
                      same_observed=x["observed"] == y["observed"], same_decision=x["checks"] == y["checks"],
                      no_unsupported_flag=not y["unsupported"])
        coverage = b["coverage"]
        for claim in b["claims"]:
            if claim["count"] is not None:
                totals["counts"] += 1
                checks["numeric"] = (y["checks"]["retrieval_exact"] == "pass" and
                                     claim["count"] == y["aggregation"]["count"] and
                                     str(claim["count"]) in claim["text"])
        totals.update(claims=len(b["claims"]), citations=len(b["citations"]), verified=verified,
                      warnings=len(b["qualifications"])+len(b["limitations"]),
                      paths=coverage["retrieved_paths"], rendered=len(coverage["answered_paths"]),
                      uncertain=len(coverage["uncertain_paths"]), unsupported_flags=len(y["unsupported"]),
                      text_changed=int(a["text"] != b["text"]))
        records.append(dict(id=key, checks=checks, review=y["review"], status=b["status"],
                            method=b["method"], validation=b["validation"]))
    oldtests, _ = suite("remediation_913_backend")
    tests, backend = suite("ag914_backend")
    backend.update(missing_prior=sum((oldtests-tests).values()), new=sum((tests-oldtests).values()))
    multi = Counter(y["checks"]["ordered_plan"] for y in run["rows"] if y["category"] == "multi_hop")
    return dict(version="9.14", population=len(cases), observed=len(records), exceptions=exceptions,
                fixture_sha256=meta["fixture_sha256"], source_verified=True,
                baseline=baseline, candidate=current, comparable=common(prev, new), multi_hop=multi,
                backend=backend, historical=suite("ag914_historical")[1], totals=totals,
                discrepancies={r["id"]:[k for k,v in r["checks"].items() if not v] for r in records
                               if not all(r["checks"].values())}, cases=records)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("quality", "compare"))
    args = parser.parse_args()
    cfg = settings()
    with GraphConnection(cfg) as graph:
        if args.mode == "quality":
            if (OUT/"ag914_quality_comparison.json").exists():
                raise FileExistsError("Keep the existing quality run")
            save("quality_comparison", rubric(graph, cfg))
        else:
            data = grounding(graph)
            print(data["totals"], data["discrepancies"], data["backend"], data["exceptions"])
            perf = dict(unit="ms", p95="nearest rank", controlled=samples(),
                        benchmark={name:stage_summary(name) for name in ("ag98_final", "remediation_913", "ag914")})
            save("grounding", data)
            save("performance", perf)
