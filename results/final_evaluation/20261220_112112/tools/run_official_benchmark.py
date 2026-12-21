"""Official 48-case live benchmark for the current working tree.

Uses the unchanged evaluator functions (load_split, evaluate_case, TracedCore,
summarize, semantic_scoring) and appends checkpoints after every case so an
interrupted session can resume. Does not alter evaluator, fixture, scorer,
production code, prompts, model, database or historical artifacts.
"""
from __future__ import annotations

import argparse
from collections import Counter
from dataclasses import asdict, is_dataclass
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from time import perf_counter

ROOT = Path(__file__).resolve().parents[4]
RUN = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))

import requests
from neo4j.exceptions import DriverError, Neo4jError

from scripts.evaluate_semantic_understanding import (
    GenerationMeter, TracedCore, evaluate_case, load_split, summarize, FIXTURES,
    SCORING_VERSION,
)
from scripts.semantic_reference import sha256
from scripts.semantic_scoring import METRICS, UNKNOWN
from vnbizgraph.chatbot.config import Settings
from vnbizgraph.chatbot.database import GraphConnection
from vnbizgraph.chatbot.service import ChatbotService


def json_safe(value):
    if is_dataclass(value):
        return json_safe(asdict(value))
    if isinstance(value, dict):
        return {str(k): json_safe(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [json_safe(v) for v in value]
    if isinstance(value, (str, int, float, bool)) or value is None:
        return value
    if isinstance(value, Path):
        return str(value)
    return str(value)


class InstrumentedCore(TracedCore):
    """TracedCore + read-only timing hooks; returns the same GraphRAGResult."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.run_logs = []
        self._pending_evidence_ms = None
        self._pending_context_ms = None
        original_bundle = self.evidence_manager.bundle
        original_prepare = self.context_manager.prepare

        def timed_bundle(*a, **k):
            t = perf_counter()
            out = original_bundle(*a, **k)
            ms = (perf_counter() - t) * 1000
            self._pending_evidence_ms = (self._pending_evidence_ms or 0.0) + ms
            return out

        def timed_prepare(*a, **k):
            t = perf_counter()
            out = original_prepare(*a, **k)
            ms = (perf_counter() - t) * 1000
            self._pending_context_ms = (self._pending_context_ms or 0.0) + ms
            return out

        self.evidence_manager.bundle = timed_bundle
        self.context_manager.prepare = timed_prepare

    def answer(self, *args, **kwargs):
        self._pending_evidence_ms = None
        self._pending_context_ms = None
        result = super().answer(*args, **kwargs)
        answer = result.answer
        ctx = result.context
        ev = result.evidence
        ctx_info = None
        if ctx is not None:
            ctx_info = {
                "text_chars": len(ctx.text or ""),
                "text_sha256": hashlib.sha256((ctx.text or "").encode("utf-8")).hexdigest(),
                "token_count": ctx.token_count,
                "truncated": ctx.truncated,
                "system_chars": len(ctx.system or ""),
                "evidence_ids_count": len(ctx.evidence_ids or ()),
                "messages_count": len(ctx.messages()) if hasattr(ctx, "messages") else None,
                "diagnostics": json_safe(ctx.diagnostics),
            }
        ev_info = None
        if ev is not None:
            ev_info = {
                "graph_status": ev.graph_status,
                "state": ev.state,
                "evaluated_at": str(ev.evaluated_at),
                "selected": len(ev.selected or ()),
                "references": len(ev.references or ()),
                "edges": len(ev.edges or ()),
                "issues": [json_safe(i) for i in (ev.issues or ())],
                "paths": len(ev.paths or ()),
                "limitations": list(ev.limitations or ()),
                "elapsed_ms": getattr(ev, "elapsed_ms", None),
            }
        self.run_logs.append({
            "latency_ms": {str(k): v for k, v in (result.latency_ms or {}).items()},
            "evidence_ms": self._pending_evidence_ms,
            "context_ms": self._pending_context_ms,
            "answer_generation_ms": getattr(answer, "latency_ms", None) if answer else None,
            "answer_method": getattr(answer, "method", None) if answer else None,
            "answer_model_calls": getattr(answer, "answer_model_calls", None) if answer else None,
            "answer_validation": getattr(answer, "validation", None) if answer else None,
            "status": getattr(answer, "status", None) if answer else None,
            "pipeline_status": result.status,
            "error": json_safe(result.error) if result.error else None,
            "context": ctx_info,
            "evidence": ev_info,
        })
        return result


def make_report_header(meta, settings, fixture, manifest):
    cfg = {k: getattr(settings, k) for k in (
        "model_name", "model_provider", "model_context_length", "model_temperature",
        "max_hops", "max_query_results", "answer_output_reserve", "context_safety_margin",
        "model_max_retries", "model_timeout_seconds",
    )}
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    status = subprocess.check_output(["git", "status", "--short"], cwd=ROOT, text=True)
    dirty = bool(status.strip())
    evaluator_path = ROOT / "scripts/evaluate_semantic_understanding.py"
    harness = {p.name: sha256(p) for p in (
        evaluator_path, evaluator_path.with_name("semantic_scoring.py"),
        evaluator_path.with_name("semantic_reference.py"),
    )}
    return {
        "protocol": meta["protocol_version"],
        "evaluator_version": SCORING_VERSION,
        "fixture_format": meta["fixture_format_version"],
        "fixture_sha256": meta["fixture_sha256"],
        "baseline": meta["baseline_commit"],
        "revision": head,
        "started_utc": datetime.now(timezone.utc).isoformat(),
        "config": cfg,
        "mode": "once",
        "harness_hashes": harness,
        "rows": [],
        "working_tree_dirty": dirty,
        "git_head_subject": subprocess.check_output(["git", "log", "-1", "--format=%s"], cwd=ROOT, text=True).strip(),
        "git_status_short": status,
        "fixture_input_used": str(fixture.relative_to(ROOT)).replace("\\", "/"),
        "manifest_input_used": str(manifest.relative_to(ROOT)).replace("\\", "/"),
        "working_tree_source_hashes": {
            f: sha256(ROOT / f) for f in (
                "src/vnbizgraph/chatbot/answers.py", "src/vnbizgraph/chatbot/service.py",
                "src/vnbizgraph/chatbot/orchestrator.py", "src/vnbizgraph/chatbot/understanding.py",
                "src/vnbizgraph/chatbot/analytics.py", "src/vnbizgraph/chatbot/config.py",
            )
        },
        "instrumentation": "InstrumentedCore subclasses TracedCore; evaluate_case, scorer, prompts, fixture and production behavior unchanged.",
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--reset", action="store_true")
    args = ap.parse_args()
    fixture = RUN / "inputs/semantic_development.json"
    manifest = RUN / "inputs/semantic_manifest.json"
    meta, cases = load_split(fixture, manifest)
    settings = Settings.load()

    # Hard safety gates for the requested evaluation environment.
    gates = {
        "provider_local_ollama": settings.model_provider.casefold() == "ollama" and not settings.remote,
        "model_name_expected": settings.model_name == "qwen3:4b-instruct",
        "context_16384": settings.model_context_length == 16384,
        "enforce_parameter_limit": bool(settings.enforce_parameter_limit),
        "max_model_parameters_9b": settings.max_model_parameters == 9_000_000_000,
        "no_remote_credentials": not bool(settings.openai_api_key.get_secret_value()),
    }
    if not all(gates.values()):
        raise SystemExit(f"Configuration gate failed: {gates}")

    partial_rows = RUN / "partial_rows.jsonl"
    partial_traces = RUN / "partial_traces.jsonl"
    if args.reset:
        for p in (partial_rows, partial_traces):
            if p.exists(): p.unlink()
    completed = {}
    if partial_rows.exists():
        for line in partial_rows.read_text(encoding="utf-8").splitlines():
            if line.strip():
                row = json.loads(line)
                completed[row["id"]] = row
    traces = {}
    if partial_traces.exists():
        for line in partial_traces.read_text(encoding="utf-8").splitlines():
            if line.strip():
                t = json.loads(line)
                traces[t["id"]] = t

    report = make_report_header(meta, settings, fixture, manifest)
    started = perf_counter()
    progress_path = RUN / "benchmark_progress.log"

    def progress(msg):
        line = f"[{datetime.now().strftime('%H:%M:%S')}] {msg}"
        print(line, flush=True)
        with progress_path.open("a", encoding="utf-8") as f:
            f.write(line + "\n")

    progress(f"Benchmark start run={RUN.name} cases={len(cases)} already_completed={len(completed)} settings={report['config']}")
    with GraphConnection(settings) as db:
        core = InstrumentedCore(db, settings)
        service = ChatbotService(core)
        for idx, case in enumerate(cases, 1):
            key = case["id"]
            if key in completed:
                progress(f"[{idx}/48] skip completed {key}")
                continue
            core.run_logs = []
            t0 = perf_counter()
            try:
                row = evaluate_case(service, case, db, f"semantic-1-{key}")
            except (DriverError, Neo4jError, OSError, requests.RequestException) as exc:
                row = dict(outcome="infrastructure_failure", checks=dict.fromkeys(METRICS, UNKNOWN), error=str(exc))
            except (ValueError, KeyError, TypeError, IndexError, AttributeError) as exc:
                row = dict(outcome="evaluation_error", checks=dict.fromkeys(METRICS, UNKNOWN), error=str(exc))
            elapsed_case = perf_counter() - t0
            logs = json_safe(core.run_logs)
            row_out = dict(row, id=key, category=case["category"], repeat=1, instrumentation=logs)
            row_out["evaluation_wall_seconds"] = elapsed_case
            trace = {
                "id": key,
                "category": case["category"],
                "group": case["group"],
                "action": case["action"],
                "question": case["question"],
                "prefix_questions": case["prefix_questions"],
                "wall_seconds": elapsed_case,
                "outcome": row_out.get("outcome"),
                "understanding": json_safe(row_out.get("understanding")),
                "plan": json_safe(row_out.get("plan")),
                "paths": json_safe(row_out.get("paths")),
                "uncertain_paths": json_safe(row_out.get("uncertain_paths")),
                "aggregation": json_safe(row_out.get("aggregation")),
                "error": row_out.get("error"),
                "checks": row_out.get("checks"),
                "relation_stages": json_safe(row_out.get("relation_stages")),
                "turns": json_safe(row_out.get("turns")),
                "answer": json_safe(row_out.get("answer")),
                "instrumentation": logs,
            }
            with partial_rows.open("a", encoding="utf-8") as f:
                f.write(json.dumps(row_out, ensure_ascii=False) + "\n")
                f.flush()
            with partial_traces.open("a", encoding="utf-8") as f:
                f.write(json.dumps(trace, ensure_ascii=False) + "\n")
                f.flush()
            completed[key] = row_out
            traces[key] = trace
            outcome = row_out.get("outcome")
            status = (row_out.get("answer") or {}).get("status")
            method = (row_out.get("answer") or {}).get("method")
            elapsed_total = perf_counter() - started
            progress(f"[{idx}/48] {key} {case['category']} outcome={outcome} answer_status={status} method={method} wall={elapsed_case:.2f}s total_elapsed={elapsed_total:.1f}s")

    rows = [completed[c["id"]] for c in cases]
    report["rows"] = rows
    report["aggregate"] = summarize(rows)
    report["by_category"] = {k: summarize([r for r in rows if r["category"] == k]) for k in sorted({c["category"] for c in cases})}
    report["finished_utc"] = datetime.now(timezone.utc).isoformat()
    report["total_wall_seconds"] = perf_counter() - started
    report["progress_log"] = "benchmark_progress.log"
    report["partial_rows_file"] = "partial_rows.jsonl"
    with (RUN / "benchmark_results.json").open("w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    order = [c["id"] for c in cases]
    trace_payload = {
        "run_id": RUN.name,
        "protocol": meta["protocol_version"],
        "evaluator_version": SCORING_VERSION,
        "fixture_sha256": meta["fixture_sha256"],
        "revision": report["revision"],
        "working_tree_dirty": report["working_tree_dirty"],
        "traces": [traces[k] for k in order],
    }
    with (RUN / "benchmark_trace.json").open("w", encoding="utf-8") as f:
        json.dump(trace_payload, f, ensure_ascii=False, indent=2)
    progress(f"Benchmark complete: saved benchmark_results.json and benchmark_trace.json rows={len(rows)} wall={report['total_wall_seconds']:.1f}s")
    exit_code = 2 if any(r["outcome"] in ("infrastructure_failure", "evaluation_error") for r in rows) else int(any(r["checks"]["end_to_end"] != "pass" for r in rows))
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
