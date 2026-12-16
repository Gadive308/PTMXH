"""Offline development replay and comparison. Only --probes uses local services."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
from unittest.mock import Mock
from xml.etree import ElementTree

from scripts.audit_qu_final import common, inspect
from scripts.compare_semantic_runs import exact
from scripts.evaluate_semantic_understanding import FIXTURES, load_split
from scripts.semantic_reference import sha256
from scripts.semantic_scoring import observe, semantic_checks
from vnbizgraph.chatbot.config import Settings
from vnbizgraph.chatbot.entity_linking import normalize
from vnbizgraph.chatbot.orchestrator import GraphRAGOrchestrator, GraphRAGResult
from vnbizgraph.chatbot.semantic_trace import capture_semantics


RESULTS = Path("results")


def read(name):
    return json.loads((RESULTS / (name + ".json")).read_text(encoding="utf-8-sig"))


def matched(u, s):
    rank = s["ranking"]
    time = s["temporal"]
    target = u.get("expected_label") or ("VNBusinessEntity" if rank else None)
    return dict(intent=u["intent"] == s["intent"],
                entities=[normalize(m["text"]) for m in u["mentions"]] ==
                         [normalize(b["name"]) for b in s["bindings"]],
                relation_types=set(u["relationship_hints"]) == {x["relationship"] for x in s["steps"]},
                hops=u["hops"] == s["hops"], target=target == s["target_label"],
                aggregation=u["aggregation"] == s["aggregation"],
                ranking=u["ranking"] == (rank["direction"] if rank else "none"),
                limit=u.get("limit") == (rank["limit"] if rank else None),
                analytics=u["analytics"] == ([rank["metric"]] if rank else []),
                temporal=u["temporal"]["mode"] == time["mode"] and
                         re.findall(r"\d{4}", u["temporal"].get("phrase") or "") ==
                         ([str(time["year"])] if time.get("year") else []))


def replay(pairs, side):
    graph, model = Mock(), Mock()
    directory = {b["id"]: dict(id=b["id"], name=b["name"], aliases=[],
                               labels=["VNBusinessEntity", b["label"]])
                 for p in pairs for b in p["expected"]["bindings"] if b["id"]}
    graph.entity_directory.return_value = list(directory.values())
    app = GraphRAGOrchestrator(graph, Settings(), model=model)
    records = []
    for pair in pairs:
        saved = pair[side]
        if not saved.get("raw_draft"):
            continue
        question = saved["context"][-1]["resolved"]
        model.generate_json.return_value = saved["raw_draft"]
        with capture_semantics() as events:
            u = app.understanding.interpret(question)
            u, links = app.planner.link_mentions(u, question)
            plan = app.planner.plan_linked(u, links, question)
            params = None
            if plan.state == "ready" and plan.template != "analytics":
                params = app.compiler.compile(plan).parameters["expected"]
        result = GraphRAGResult(question, understanding=u, plan=plan, links=links)
        checks, _ = semantic_checks(dict(semantic=pair["expected"], action=pair["expected_action"]), observe(result))
        for stage, key in (("raw", "raw_draft"), ("validated", "validated")):
            assert matched(saved[key], pair["expected"]) == saved[stage + "_fields"]
        fields = matched(u.model_dump(), pair["expected"])
        old = saved["validated"]
        changed = [k for k, v in u.model_dump().items() if v != old.get(k)]
        records.append(dict(id=pair["id"], exact=exact(checks), before=exact(saved["checks"]),
                            changed=changed, compiled_expected=params, fields=fields, events=events))
    graph._read.assert_not_called()
    assert model.generate_json.call_count == len(records)
    return dict(n=len(records), exact=Counter(r["exact"] for r in records),
                before=Counter(r["before"] for r in records),
                matched={k:sum(r["fields"][k] for r in records) for k in records[0]["fields"]},
                prior_matched={k:sum(p[side]["validated_fields"][k] for p in pairs if p[side].get("raw_draft"))
                               for k in records[0]["fields"]},
                changes={r["id"]:r["changed"] for r in records if r["changed"]}, records=records)


def diagnostics():
    pairs = read("mp911_comparison")["pairs"]
    data = dict(method="Resolved last turns. Stub directory from development bindings. No retrieval or AG.",
                population=len(pairs), replay={side:replay(pairs, side) for side in ("local", "remote")})
    for side, replayed in data["replay"].items():
        print(side, {k:v for k,v in replayed.items() if k != "records"})
    return data



def probes():
    """Two previously failed 9.10 questions, outside the locked benchmark."""
    from vnbizgraph.chatbot.database import GraphConnection

    settings = Settings.load()
    if (settings.remote or settings.model_provider != "ollama" or settings.model_context_length != 16384
            or settings.ollama_base_url.rstrip("/") != "http://127.0.0.1:11434"
            or settings.model_name != "qwen3:4b-instruct" or settings.neo4j_uri != "bolt://127.0.0.1:17687"):
        raise ValueError("Expected the local acceptance configuration")
    settings = settings.model_copy(update={"snapshot_analytics_answers": True})
    prior = read("architecture_audit_912")["probes"]
    results = {}
    with GraphConnection(settings) as graph:
        app = GraphRAGOrchestrator(graph, settings)
        for group in ("P1", "P2"):
            with capture_semantics() as events:
                result = app.answer(prior[group][0]["question"])
            results[group] = dict(retrieval=result.status, answer=result.answer.status, events=events,
                                  paths=len(result.retrieval.paths) if result.retrieval else 0,
                                  citations=len(result.answer.citations),
                                  metric_text=result.answer.text if group == "P2" and
                                  result.answer.status == "success" else None)
            print(group, {k:v for k,v in results[group].items() if k != "events"})
    return results


def measurement(prefix, cases, meta):
    run, trace = read(prefix + "_development"), read(prefix + "_trace")
    assert trace["source_unchanged"] and trace["context"] == 16384
    if prefix == "remediation_913":
        assert all(sha256(path) == digest for path, digest in trace["source"].items())
    checks, stats = inspect(run, cases, meta)
    stats.update(config=run["config"], model_runtime=trace["runtime"], exit=trace["exit"],
                 compiled_turns=sum(t["compiled"] for t in trace["turns"]),
                 total_turns=len(trace["turns"]), aggregate=run["aggregate"])
    stats["stage_seconds"] = {stage:sum(t["latency_ms"].get(stage, 0) for t in trace["turns"]) / 1000
                              for stage in ("understanding", "linking", "planning", "compilation", "retrieval")}
    for stage in ("pack", "answer"):
        stats["stage_seconds"][stage] = sum(t[stage + "_ms"] for t in trace["turns"]) / 1000
    stats["unconfirmed"] = {}
    stats["details"] = {}
    compiled = citations = valid = paths = 0
    multi = Counter()
    offset = 0
    for row in run["rows"]:
        key = row["id"]
        if row["checks"]["end_to_end"] != "pass":
            stats["unconfirmed"][key] = dict(error=row.get("error"), review=row.get("review"),
                                              checks={k:v for k,v in checks[key].items()
                                                      if v not in ("pass", "not_applicable")})
        offset += len(row.get("turns", []))
        if not row.get("turns"):
            continue
        compiled += trace["turns"][offset - 1]["compiled"]
        if row["category"] == "multi_hop":
            multi[row["checks"]["ordered_plan"]] += 1
        paths += len(row.get("paths") or []) + len(row.get("uncertain_paths") or [])
        answer = row.get("answer") or {}
        for cite in answer.get("citations", []):
            citations += 1
            ref = cite["reference"]
            # Require both an explicit claim binding and the locked original-source checks.
            valid += not row["failures"] and not row["unsupported"] and any(
                claim["evidence_id"] == ref["evidence_id"] and
                claim["relationship_id"] == ref["relationship_id"] and
                f"[{cite['marker']}]" in claim["text"] for claim in answer["claims"])
        calls = [c for c in row["turns"][-1]["model_calls"] if c.get("relation_request") and c.get("raw")]
        if calls and row.get("understanding"):
            expected = cases[key]["semantic"]
            stats["details"][key] = dict(raw=matched(json.loads(calls[-1]["raw"]), expected),
                                          validated=matched(row["understanding"], expected))
    assert offset == len(trace["turns"])
    stats.update(compiled_last=compiled, multi_hop=multi, paths=paths,
                 citations=dict(bound_and_verified=valid, observed=citations))
    details = list(stats["details"].values())
    stats["diagnostic_fields"] = {k:dict(
        raw=sum(r["raw"][k] for r in details), validated=sum(r["validated"][k] for r in details),
        regressed=sum(r["raw"][k] and not r["validated"][k] for r in details),
        n=len(details)) for k in details[0]["validated"]}
    return checks, stats


def regressions():
    results = {}
    for name in ("ag98_final_backend", "remediation_913_backend", "remediation_913_historical"):
        suite = ElementTree.parse(RESULTS / (name + ".xml")).find("testsuite")
        results[name] = {key:int(suite.attrib[key]) for key in ("tests", "skipped", "errors", "failures")}
        tests = Counter((t.get("classname"), t.get("name")) for t in suite.iter("testcase"))
        if name == "ag98_final_backend":
            baseline = tests
        elif name == "remediation_913_backend":
            results[name]["baseline_missing"] = sum((baseline - tests).values())
            results[name]["added"] = sum((tests - baseline).values())
    return results


def comparison():
    meta, items = load_split(FIXTURES / "semantic_development.json", RESULTS / "semantic_v2_manifest.json")
    cases = {c["id"]:c for c in items}
    before, baseline = measurement("ag98_final", cases, meta)
    after, candidate = measurement("remediation_913", cases, meta)
    assert baseline["config"] == candidate["config"]
    paired = common(before, after)
    replayed = read("remediation_913_diagnostics")["replay"]
    report = dict(checkpoint="e2af30c", population=len(cases), fixture_sha256=meta["fixture_sha256"],
                  observed_both=sum(k in candidate["details"] for k in baseline["details"]),
                  method="Locked scorer. Diagnostic fields follow mp911, distinct from semantic exact.",
                  offline={s:{k:v for k,v in r.items() if k != "records"} for s,r in replayed.items()},
                  baseline=baseline, candidate=candidate, paired=paired, regressions=regressions(),
                  delta={k:candidate["aggregate"][k]["total"] - baseline["aggregate"][k]["total"]
                         for k in ("input_tokens", "output_tokens", "model_calls", "latency_seconds")})
    report["delta"]["median_seconds"] = (candidate["latency_seconds"]["median"] -
                                         baseline["latency_seconds"]["median"])
    report["raw_field_transitions"] = {}
    for field in candidate["diagnostic_fields"]:
        old, new = baseline["details"], candidate["details"]
        changes = {k:new[k]["raw"][field] for k in old if k in new and
                   old[k]["raw"][field] != new[k]["raw"][field]}
        report["raw_field_transitions"][field] = dict(gained=[k for k in changes if changes[k]],
                                                      lost=[k for k in changes if not changes[k]])
    for result in (baseline, candidate):
        result.pop("details")
        print(result["fields"]["exact"], result["fields"]["end_to_end"], result["citations"],
              result["latency_seconds"], result["tokens"], result["compiled_last"])
    print("Lost", {k:v["lost"] for k,v in paired.items() if v["lost"]})
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--compare", action="store_true", help="Use an existing live run, never start one")
    mode.add_argument("--probes", action="store_true", help="Run two local 9.10 probes outside the benchmark")
    args = parser.parse_args()
    name = "comparison" if args.compare else "diagnostics"
    path = RESULTS / f"remediation_913_{name}.json"
    data = comparison() if args.compare else diagnostics()
    if not args.compare:
        existing = read(path.stem) if path.exists() else {}
        if "live_probes" in existing:
            data["live_probes"] = existing["live_probes"]
        elif args.probes:
            data["live_probes"] = probes()
    path.write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf8")
