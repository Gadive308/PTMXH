"""Evaluate a frozen semantic split through ChatbotService. Local live runs are opt-in."""
import argparse
from collections import Counter
from dataclasses import asdict
from datetime import datetime, timezone
import json
from pathlib import Path
from statistics import median
import subprocess
from time import perf_counter
from unittest.mock import patch

import requests
from neo4j.exceptions import DriverError, Neo4jError

from scripts.semantic_reference import ROOT, behaviors, checked_reference, sha256
from scripts.semantic_scoring import METRICS, NA, PASS, FAIL, UNKNOWN, score, stage_relations
from vnbizgraph.chatbot.config import Settings
from vnbizgraph.chatbot.database import GraphConnection
from vnbizgraph.chatbot.entity_linking import normalize
from vnbizgraph.chatbot.orchestrator import GraphRAGOrchestrator, GraphRAGResult
from vnbizgraph.chatbot.service import ChatbotService

FIXTURES=ROOT/"tests/fixtures"
SCORING_VERSION = "1.1"


def load_split(fixture, manifest, *, verification=False):
    meta=json.loads(manifest.read_text(encoding="utf-8-sig"))
    if sha256(fixture)!=meta["fixture_sha256"]:
        raise ValueError("Fixture digest mismatch")
    spec=json.loads(fixture.read_text(encoding="utf-8-sig"))
    if (spec["protocol_version"] != meta["fixture_format_version"] or spec["protocol_version"] != "1.0"
            or meta["protocol_version"] != SCORING_VERSION or meta["evaluator_version"] != SCORING_VERSION):
        raise ValueError("Protocol mismatch")
    if spec["split"]!=meta["split"] or (not verification and not meta.get(spec["split"]+"_frozen")):
        raise ValueError("Split has not been frozen")
    cases=spec["cases"]
    quota=dict(direct=6,semantic=10,direction=6,multi_hop=8,aggregation=6,temporal=4,session=4,boundary=4)
    if spec["split"]=="holdout":
        quota=dict(direct=4,semantic=6,direction=4,multi_hop=6,aggregation=4,temporal=2,session=2,boundary=4)
    if meta["distribution"]!=quota or spec["split"] not in ("development","holdout"):
        raise ValueError("Unexpected split distribution")
    if (len({c["id"] for c in cases})!=len(cases)
            or Counter(c["category"] for c in cases)!=meta["distribution"]
            or {c["id"]:c["group"] for c in cases}!=meta["groups"]):
        raise ValueError("Case membership mismatch")
    for name,digest in meta["snapshot_hashes"].items():
        if sha256(ROOT/name)!=digest:
            raise ValueError("Snapshot mismatch: "+name)
    if not set(meta["stability_subset"]) <= set(meta["groups"]) or meta["stability_repetitions"]<2:
        raise ValueError("Invalid stability definition")
    return meta,cases


def isolation_keys(cases):
    keys=set()
    for c in (option for case in cases for option in behaviors(case)):
        keys.add(("group",c["group"]))
        s=c["semantic"]
        for binding in s["bindings"]:
            for step in s["steps"]:
                keys.add(("pair",binding["id"] or binding["name"],step["relationship"]))
        if c["reference"]:
            for p in c["reference"]["paths"]:
                edges=tuple(p["relationships"])
                keys.add(("path",min(edges,edges[::-1])))
    return keys


def verify_cases(db,cases,split):
    if split=="holdout":
        dev=json.loads((FIXTURES/"semantic_development.json").read_text(encoding="utf-8"))["cases"]
        if isolation_keys(dev) & isolation_keys(cases):
            raise ValueError("Development/holdout semantic collision")
    directory=db.entity_directory()
    identities={n["id"]:(n["labels"],{normalize(v) for v in [n["name"],*(n["aliases"] or [])] if v}) for n in directory}
    all_names=set().union(*(names for _,names in identities.values()))
    rows=[]
    for c in (option for case in cases for option in behaviors(case)):
        for b in c["semantic"]["bindings"]:
            if b["id"] is None:
                if normalize(b["name"]) in all_names:
                    raise ValueError("Unknown anchor now matches a name or alias: "+c["id"])
            else:
                labels,names=identities[b["id"]]
                if b["label"] not in labels or normalize(b["name"]) not in names:
                    raise ValueError("Anchor mismatch: "+c["id"])
        checked_reference(db, c)
        ref = c["reference"]
        if ref is not None or c["action"] == "unsupported_schema":
            rows.append(dict(id=c["id"], behavior=c["action"], paths=len(ref["paths"]) if ref else None,
                             count=ref["count"] if ref else None))
    return rows


class TracedCore(GraphRAGOrchestrator):
    def answer(self,*args,**kwargs):
        self.last=super().answer(*args,**kwargs)
        return self.last


class GenerationMeter:
    """Count actual Ollama generation requests including transport retries, excluding tokenization."""
    def __init__(self, base):
        self.urls={base.rstrip("/")+"/api/generate":"understanding",base.rstrip("/")+"/api/chat":"answer"}
        self.calls=[]
        original=requests.sessions.Session.request
        def request(session,method,url,**kwargs):
            if url not in self.urls:
                return original(session,method,url,**kwargs)
            call=dict(stage=self.urls[url],input_tokens=None,output_tokens=None)
            payload = kwargs.get("json")
            schema = payload.get("format", {}) if isinstance(payload, dict) else {}
            call["relation_request"] = (call["stage"] == "understanding" and isinstance(schema, dict)
                                        and "relationship_hints" in schema.get("properties", {}))
            self.calls.append(call)
            reply=original(session,method,url,**kwargs)
            call["http_status"]=reply.status_code
            if reply.ok:
                payload=reply.json()
                call.update(input_tokens=payload.get("prompt_eval_count"),output_tokens=payload.get("eval_count"))
                if call["stage"]=="understanding":
                    call["raw"]=payload.get("response")
            return reply
        self.patch=patch.object(requests.sessions.Session,"request",request)


def evaluate_case(service,case,db,session_id):
    options = behaviors(case)
    references = {option["expected"]["retrieval"]: checked_reference(db, option) for option in options}
    meter=GenerationMeter(service.core.settings.ollama_base_url)
    turns=[]
    started=perf_counter()
    try:
        understanding = service.core.understanding
        model = understanding.model
        interpret_question = understanding.interpret
        validated = None

        def capture_understanding(*args, **kwargs):
            nonlocal validated
            value = interpret_question(*args, **kwargs)
            validated = list(value.relationship_hints)
            return value

        with (meter.patch, patch.object(understanding, "interpret", side_effect=capture_understanding),
              patch.object(model,"generate_json",wraps=model.generate_json) as interpret):
            for text in [*case["prefix_questions"],case["question"]]:
                offset=len(meter.calls)
                before=interpret.call_count
                service.core.last = None
                validated = None
                reply=service.ask(session_id,text)
                r=service.core.last
                turns.append(dict(question=text,resolved_question=reply.resolved_question,status=reply.answer.status,
                                  orchestrator_executed=r is not None,
                                  ids=list(reply.answer.entity_ids),understanding_calls=interpret.call_count-before,
                                  expected_answer_calls=reply.answer.answer_model_calls,model_calls=meter.calls[offset:]))
                if r and (r.status=="database_error" or r.error and r.error.cause in
                        {"ConnectionError","HTTPError","ReadTimeout","ServiceUnavailable","SessionExpired"}
                        or r.evidence and any(i.kind=="lookup_error" for i in r.evidence.issues)):
                    raise ConnectionError("Runtime unavailable at "+r.status)
        elapsed=perf_counter()-started
        early = r is None
        status = reply.answer.status if early else r.status
        case = next((option for option in options if option["expected"]["retrieval"] == status), case)
        schema_support = None
        if any(option["action"] == "unsupported_schema" for option in options):
            schema_support = bool(service.core.schema.patterns_for(case["semantic"]["steps"][-1]["relationship"]))
        if early:
            # This shell carries only the public reply. All internal fields are absent.
            r = GraphRAGResult(reply.resolved_question, answer=reply.answer)
        result=score(case,r,db,references[case["expected"]["retrieval"]],early_session=early,
                     schema_support=schema_support)
        result["behavior"] = case["action"]
        result["runtime_supports_relation"] = schema_support
        result["relation_stages"] = stage_relations(case, turns[-1]["model_calls"], validated, r.plan)
        expected_ids=[b["id"] for b in case["semantic"]["bindings"] if b["id"]]
        prefix_specs=case.get("prefix_expected",[dict(status="success",ids=expected_ids) for _ in case["prefix_questions"]])
        prefix_ok=(len(prefix_specs)==len(turns)-1 and all(t["status"]==spec["status"] and set(t["ids"])==set(spec["ids"])
                   for t,spec in zip(turns[:-1],prefix_specs)))
        if not prefix_ok:
            result["checks"]["end_to_end"]=FAIL
            result["outcome"]="session_setup_failure"
        if result["outcome"]=="success" and case["action"] in ("defer_analytics","unsupported_schema"):
            result["outcome"]="expected_unsupported"
        expected_calls = sum(t.get("expected_answer_calls",0) for t in turns)
        instrumented = (service.core.settings.model_provider.casefold()=="ollama"
                        and sum(c["stage"]=="answer" for c in meter.calls)>=expected_calls
                        and sum(c["stage"]=="understanding" for c in meter.calls)>=interpret.call_count)
        recorded=instrumented and all(type(c[k]) is int for c in meter.calls for k in ("input_tokens","output_tokens"))
        result["accounting_status"]="observed" if recorded else "unobserved"
        result.update(turns=turns,prefix_ok=prefix_ok,latency_seconds=elapsed,model_calls=len(meter.calls) if instrumented else None,
                      input_tokens=sum(c["input_tokens"] for c in meter.calls) if recorded else None,
                      output_tokens=sum(c["output_tokens"] for c in meter.calls) if recorded else None,
                      orchestrator_executed=not early, retrieval_status=None if early else r.status,
                      reason=r.retrieval.reason if r.retrieval else None,
                      paths=r.retrieval.paths if r.retrieval else None,
                      uncertain_paths=reply.graph.uncertain_paths,
                      aggregation=r.retrieval.aggregation if r.retrieval else None,
                      plan=None if not r.plan else dict(state=r.plan.state,template=r.plan.template,
                                                        steps=[s.model_dump() for s in r.plan.steps],reason=r.plan.reason),
                      understanding=r.understanding.model_dump() if r.understanding else None,
                      error=asdict(r.error) if r.error else None,answer=asdict(reply.answer))
        return result
    finally:
        service.reset(session_id)


def summarize(rows):
    stats={}
    for name in METRICS:
        counts=Counter(r["checks"][name] for r in rows)
        observed=counts[PASS]+counts[FAIL]
        numerator=counts[FAIL] if name in ("invalid_plan","unsupported_claims") else counts[PASS]
        stats[name]=dict(counts=dict(counts),numerator=numerator,observed=observed,
                         rate=numerator/observed if observed else None)
    def ratio(n,d):
        return n/d if d else None
    def relation_micro(values):
        observed = [v for v in values if v is not None]
        tp,fp,fn = (sum(v[key] for v in observed) for key in ("tp", "fp", "fn"))
        return dict(tp=tp, fp=fp, fn=fn, precision=ratio(tp,tp+fp), recall=ratio(tp,tp+fn),
                    f1=ratio(2*tp,2*tp+fp+fn), observed=len(observed), missing=len(rows)-len(observed))
    stats["relation_micro"] = relation_micro(r.get("relations") for r in rows)
    stats["relation_stages"] = {stage:relation_micro(r.get("relation_stages", {}).get(stage) for r in rows)
                                for stage in ("raw", "validated", "planned")}
    stats["accounting"] = dict(Counter(r.get("accounting_status","unobserved") for r in rows))
    for name in ("latency_seconds","model_calls","input_tokens","output_tokens"):
        vals=[r[name] for r in rows if r.get(name) is not None]
        stats[name]=dict(observed=len(vals),missing=len(rows)-len(vals),total=sum(vals) if vals else None,
                         median=median(vals) if vals else None)
    stats["outcomes"]=dict(Counter(r["outcome"] for r in rows))
    return stats


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fixture",type=Path,default=FIXTURES/"semantic_development.json")
    parser.add_argument("--manifest",type=Path,default=FIXTURES/"semantic_manifest.json")
    parser.add_argument("--mode",choices=["verify","once","stability"],required=True)
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    meta,cases=load_split(args.fixture,args.manifest,verification=args.mode=="verify")
    repeats=meta["stability_repetitions"] if args.mode=="stability" else 1
    if args.mode=="stability":
        cases=[c for c in cases if c["id"] in meta["stability_subset"]]
    settings=Settings.load()
    cfg={k:getattr(settings,k) for k in ("model_name","model_provider","model_context_length","model_temperature",
          "max_hops","max_query_results","answer_output_reserve","context_safety_margin","model_max_retries","model_timeout_seconds")}
    report=dict(protocol=meta["protocol_version"],evaluator_version=SCORING_VERSION,fixture_format=meta["fixture_format_version"],
                fixture_sha256=meta["fixture_sha256"],baseline=meta["baseline_commit"],
                revision=subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip(),
                started_utc=datetime.now(timezone.utc).isoformat(),config=cfg,mode=args.mode,
                harness_hashes={p.name:sha256(p) for p in [Path(__file__),Path(__file__).with_name("semantic_scoring.py"),
                                                           Path(__file__).with_name("semantic_reference.py")]},rows=[])
    with args.output.open("x",encoding="utf-8") as stream, GraphConnection(settings) as db:
        if args.mode=="verify":
            report["reference_checks"]=verify_cases(db,cases,meta["split"])
            json.dump(report,stream,ensure_ascii=False,indent=2)
            return 0
        try:
            service=ChatbotService(TracedCore(db,settings))
        except (DriverError,Neo4jError,OSError,requests.RequestException) as exc:
            json.dump(dict(report,infrastructure_error=type(exc).__name__),stream,ensure_ascii=False,indent=2)
            return 2
        for rep in range(1,repeats+1):
            for case in cases:
                key=case["id"]
                try:
                    row=evaluate_case(service,case,db,f"semantic-{rep}-{key}")
                except (DriverError,Neo4jError,OSError,requests.RequestException) as exc:
                    row=dict(outcome="infrastructure_failure",checks=dict.fromkeys(METRICS,UNKNOWN),error=str(exc))
                except (ValueError,KeyError,TypeError,IndexError,AttributeError) as exc:
                    row=dict(outcome="evaluation_error",checks=dict.fromkeys(METRICS,UNKNOWN),error=str(exc))
                report["rows"].append(dict(row,id=key,category=case["category"],repeat=rep))
        rows=report["rows"]
        report["aggregate"]=summarize(rows)
        report["by_category"]={k:summarize([r for r in rows if r["category"]==k]) for k in sorted({c["category"] for c in cases})}
        if repeats>1:
            report["stability"]={c["id"]:[(r["outcome"],r.get("retrieval_status"),r["checks"]["end_to_end"]) for r in rows if r["id"]==c["id"]] for c in cases}
        json.dump(report,stream,ensure_ascii=False,indent=2)
    return 2 if any(r["outcome"] in ("infrastructure_failure","evaluation_error") for r in rows) else int(any(r["checks"]["end_to_end"]!=PASS for r in rows))


if __name__=="__main__":
    raise SystemExit(main())

