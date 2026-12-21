"""Collect environment, code, fixture and dataset provenance for the final evaluation."""
from __future__ import annotations

import ctypes
from ctypes import wintypes
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import subprocess
import sys
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[4]
RUN = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))

import networkx as nx
import neo4j as neo4j_driver
import requests

from vnbizgraph.chatbot.config import Settings
from vnbizgraph.chatbot.database import GraphConnection
from vnbizgraph.storage import read_jsonl, digest


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def run(cmd, timeout=60):
    p = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, timeout=timeout)
    return {"returncode": p.returncode, "stdout": p.stdout.strip(), "stderr": p.stderr.strip()}


def ps_json(script):
    out = subprocess.check_output(
        ["powershell.exe", "-NoProfile", "-Command", script], text=True, timeout=40
    ).strip()
    return json.loads(out) if out else None


def memory_status():
    class MEMORYSTATUSEX(ctypes.Structure):
        _fields_ = [
            ("dwLength", wintypes.DWORD), ("dwMemoryLoad", wintypes.DWORD),
            ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
            ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
            ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
            ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
        ]
    m = MEMORYSTATUSEX()
    m.dwLength = ctypes.sizeof(m)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
    gb = 1024 ** 3
    return {
        "total_physical_gb": round(m.ullTotalPhys / gb, 2),
        "available_physical_gb": round(m.ullAvailPhys / gb, 2),
        "memory_load_percent": m.dwMemoryLoad,
    }


def ollama_json(path, **kwargs):
    try:
        r = requests.post("http://127.0.0.1:11434" + path, timeout=15, **kwargs)
        r.raise_for_status()
        return r.json()
    except Exception as exc:
        return {"error": f"{type(exc).__name__}: {exc}"}


def main():
    settings = Settings.load()
    system = ps_json(
        "$cs=Get-CimInstance Win32_ComputerSystem; $os=Get-CimInstance Win32_OperatingSystem; "
        "$cpu=Get-CimInstance Win32_Processor | Select-Object -First 1; "
        "$gpu=Get-CimInstance Win32_VideoController | Select-Object Name,AdapterRAM,DriverVersion; "
        "[pscustomobject]@{os_caption=$os.Caption; os_version=$os.Version; os_build=$os.BuildNumber; "
        "cpu_name=$cpu.Name; cpu_cores=$cpu.NumberOfCores; cpu_logical=$cpu.NumberOfLogicalProcessors; "
        "total_physical_memory_raw=$cs.TotalPhysicalMemory; gpus=@($gpu)} | ConvertTo-Json -Depth 4"
    )
    nvidia = run(["nvidia-smi", "--query-gpu=name,memory.total,memory.used,driver_version,utilization.gpu,temperature.gpu", "--format=csv,noheader"])
    try:
        nv = requests.get("http://127.0.0.1:11434/api/version", timeout=5).json()
    except Exception as exc:
        nv = {"error": str(exc)}
    tags = ollama_json("/api/tags", method="GET") if False else None
    try:
        tags = requests.get("http://127.0.0.1:11434/api/tags", timeout=10).json()
    except Exception as exc:
        tags = {"error": str(exc)}
    try:
        ps = requests.get("http://127.0.0.1:11434/api/ps", timeout=10).json()
    except Exception as exc:
        ps = {"error": str(exc)}
    show = ollama_json("/api/show", json={"model": settings.model_name})

    # versions / packages
    import pydantic, fastapi, uvicorn, requests as req_mod
    packages = {
        "python": sys.version.split()[0],
        "networkx": nx.__version__,
        "neo4j_driver": neo4j_driver.__version__,
        "fastapi": fastapi.__version__,
        "pydantic": pydantic.VERSION,
        "uvicorn": uvicorn.__version__,
        "requests": req_mod.__version__,
    }

    # dataset provenance
    rows = {n: read_jsonl(ROOT / f"data/processed/{n}.jsonl") for n in ("nodes", "edges", "evidence")}
    snapshot_digest = digest(json.dumps([rows["nodes"], rows["edges"], rows["evidence"]], sort_keys=True, ensure_ascii=False))
    network = json.loads((ROOT / "results/network_analysis.json").read_text(encoding="utf-8-sig"))
    verification = json.loads((ROOT / "results/neo4j_verification.json").read_text(encoding="utf-8-sig"))
    dataset = {
        "processed_counts": {k: len(v) for k, v in rows.items()},
        "node_types": dict(sorted(__import__("collections").Counter(n.get("type") for n in rows["nodes"]).items())),
        "relationship_types": len({e["type"] for e in rows["edges"]}),
        "computed_snapshot_digest": snapshot_digest,
        "network_analysis_snapshot": network.get("snapshot"),
        "neo4j_verification_snapshot": verification.get("snapshot"),
        "snapshot_consistent": snapshot_digest == network.get("snapshot") == verification.get("snapshot"),
        "network_analysis_counts": {"nodes": network.get("nodes"), "edges": network.get("edges")},
        "network_analysis_generated_at": network.get("generated_at"),
        "neo4j_verification_checked_at": verification.get("checked_at"),
    }

    # Neo4j current state
    neo4j = {}
    try:
        with GraphConnection(settings) as db:
            neo4j["components"] = db._read("CALL dbms.components() YIELD name, versions, edition RETURN name, versions, edition", {})
            neo4j["labels"] = [r["label"] for r in db._read("CALL db.labels() YIELD label RETURN label", {})]
            neo4j["relationship_types_count"] = len(db._read("CALL db.relationshipTypes() YIELD relationshipType RETURN relationshipType", {}))
            neo4j["node_count"] = db._read("MATCH (n:VNBusinessEntity) RETURN count(n) AS n", {})[0]["n"]
            neo4j["edge_count"] = db._read("MATCH (:VNBusinessEntity)-[r]->(:VNBusinessEntity) WHERE r.dataset='vnbizgraph' RETURN count(r) AS n", {})[0]["n"]
            neo4j["snapshot_values"] = db._read("MATCH (n:VNBusinessEntity) RETURN DISTINCT n.snapshot AS snapshot LIMIT 5", {})
            neo4j["server"] = db._read("CALL dbms.queryJmx('java.lang:type=Runtime') YIELD attributes RETURN attributes.VmName AS vm_name, attributes.VmVendor AS vm_vendor, attributes.VmVersion AS vm_version, attributes.Uptime AS uptime_ms", {})
    except Exception as exc:
        neo4j["error"] = f"{type(exc).__name__}: {exc}"

    # git state (read only)
    git = {
        "status_short_branch": run(["git", "status", "--short", "--branch"]).get("stdout"),
        "head": run(["git", "rev-parse", "HEAD"]).get("stdout"),
        "head_subject": run(["git", "log", "-1", "--format=%s"]).get("stdout"),
        "head_date": run(["git", "log", "-1", "--format=%aI"]).get("stdout"),
        "branch": run(["git", "rev-parse", "--abbrev-ref", "HEAD"]).get("stdout"),
        "describe_dirty": run(["git", "describe", "--tags", "--always", "--dirty"]).get("stdout"),
        "diff_stat": run(["git", "diff", "--stat"]).get("stdout"),
        "diff_numstat": run(["git", "diff", "--numstat"]).get("stdout"),
        "status_porcelain_lines": run(["git", "status", "--porcelain"]).get("stdout").splitlines(),
    }
    # save raw diff as evidence (read-only extraction)
    diff_text = subprocess.check_output(["git", "diff", "--", "src", "tests", ".env.example", "Setup.ps1"], cwd=ROOT, text=True, encoding="utf-8", errors="replace")
    (RUN / "working_tree_changes.patch").write_text(diff_text, encoding="utf-8")

    production_files = [
        "src/vnbizgraph/chatbot/answers.py", "src/vnbizgraph/chatbot/service.py",
        "src/vnbizgraph/chatbot/orchestrator.py", "src/vnbizgraph/chatbot/understanding.py",
        "src/vnbizgraph/chatbot/analytics.py", "src/vnbizgraph/chatbot/config.py",
        "src/vnbizgraph/chatbot/query_planning.py", "src/vnbizgraph/chatbot/entity_linking.py",
        "src/vnbizgraph/chatbot/evidence.py", "src/vnbizgraph/chatbot/context_budget.py",
        "src/vnbizgraph/chatbot/cypher.py", "src/vnbizgraph/chatbot/graph_view.py",
        "src/vnbizgraph/chatbot/database.py", "src/vnbizgraph/chatbot/models.py",
        "src/vnbizgraph/chatbot/schema.py", "src/vnbizgraph/chatbot/session.py",
        "src/vnbizgraph/chatbot/contracts.py", "src/vnbizgraph/chatbot/temporal_evidence.py",
        "src/vnbizgraph/chatbot/question_forms.py", "src/vnbizgraph/chatbot/semantic_trace.py",
        "src/vnbizgraph/chatbot/runner_tokens.py", "src/vnbizgraph/chatbot/inspect_core.py",
        "src/vnbizgraph/api.py", "src/vnbizgraph/api_models.py", "src/vnbizgraph/web.py",
        "src/vnbizgraph/portrait.py", "src/vnbizgraph/analysis.py", "src/vnbizgraph/network_metrics.py",
    ]
    evaluation_files = [
        "scripts/evaluate_semantic_understanding.py", "scripts/semantic_scoring.py",
        "scripts/semantic_reference.py", "scripts/audit_chatbot_core.py",
        "scripts/verify_ag914.py", "scripts/verify_remediation_913.py",
        "scripts/evaluate_answer_quality.py", "tests/fixtures/semantic_development.json",
        "tests/fixtures/semantic_manifest.json", "results/semantic_v2_manifest.json",
    ]
    hashes = {
        "production": {f: sha256_file(ROOT / f) for f in production_files if (ROOT / f).is_file()},
        "evaluation": {f: sha256_file(ROOT / f) for f in evaluation_files if (ROOT / f).is_file()},
        "analytics_and_schema": {f: sha256_file(ROOT / f) for f in [
            "results/network_analysis.json", "results/node_metrics.json", "results/neo4j_verification.json",
            "results/chatbot_schema.json", "results/ag914_development.json", "results/ag914_grounding.json",
            "results/ag914_performance.json", "results/ag914_quality_comparison.json",
            "results/milestone_9_10.json", "data/evaluation/review_sample.csv", "data/evaluation/sample_manifest.json",
        ] if (ROOT / f).is_file()},
    }

    model_info = show.get("model_info", {}) if isinstance(show, dict) else {}
    env = {
        "collected_at_utc": datetime.now(timezone.utc).isoformat(),
        "hostname": platform.node(),
        "os": system,
        "memory": memory_status(),
        "gpu_nvidia_smi": nvidia.get("stdout"),
        "gpu_nvidia_smi_error": nvidia.get("stderr") or None,
        "python": {"executable": sys.executable, "version": platform.python_version(), "implementation": platform.python_implementation(), "packages": packages},
        "process": {"pid": os.getpid(), "cwd": os.getcwd()},
        "ollama": {
            "version": nv,
            "models": tags.get("models") if isinstance(tags, dict) else tags,
            "loaded_models_at_collection": ps,
            "show_model": {
                "digest": next((m.get("digest") for m in (tags.get("models") or []) if m.get("name") == settings.model_name), None) if isinstance(tags, dict) else None,
                "details": show.get("details") if isinstance(show, dict) else None,
                "general.parameter_count": model_info.get("general.parameter_count"),
                "general.basename": model_info.get("general.basename"),
                "general.size_label": model_info.get("general.size_label"),
                "qwen3.context_length": model_info.get("qwen3.context_length"),
                "qwen3.block_count": model_info.get("qwen3.block_count"),
                "capabilities": show.get("capabilities") if isinstance(show, dict) else None,
                "runtime_parameters": show.get("parameters") if isinstance(show, dict) else None,
                "model_metadata_digest": hashlib.sha256(json.dumps({"details": show.get("details"), "model_info": model_info}, sort_keys=True, ensure_ascii=False).encode()).hexdigest(),
            },
        },
        "settings": {
            "model_provider": settings.model_provider,
            "model_name": settings.model_name,
            "model_display_name": settings.model_display_name,
            "model_context_length": settings.model_context_length,
            "model_temperature": settings.model_temperature,
            "model_timeout_seconds": settings.model_timeout_seconds,
            "model_max_retries": settings.model_max_retries,
            "enforce_parameter_limit": settings.enforce_parameter_limit,
            "max_model_parameters": settings.max_model_parameters,
            "max_hops": settings.max_hops,
            "max_query_results": settings.max_query_results,
            "answer_output_reserve": settings.answer_output_reserve,
            "understanding_output_reserve": settings.understanding_output_reserve,
            "auxiliary_output_reserve": settings.auxiliary_output_reserve,
            "context_safety_margin": settings.context_safety_margin,
            "memory_budget_tokens": settings.memory_budget_tokens,
            "session_history_turns": settings.session_history_turns,
            "snapshot_analytics_answers": settings.snapshot_analytics_answers,
            "remote": settings.remote,
            "remote_credentials_present": bool(settings.openai_api_key.get_secret_value()),
            "neo4j_uri": settings.neo4j_uri,
            "neo4j_database": settings.neo4j_database,
        },
        "model_policy": {
            "parameter_count": model_info.get("general.parameter_count"),
            "parameter_count_verified": model_info.get("general.parameter_count") is not None and model_info.get("general.parameter_count") <= settings.max_model_parameters,
            "max_model_parameters": settings.max_model_parameters,
            "academic_compliant": model_info.get("general.parameter_count") is not None and model_info.get("general.parameter_count") <= 9_000_000_000,
            "remote_fallback_used": False,
            "model_configuration_source": "working-tree .env (local Ollama; no credentials) + Settings.load()",
        },
        "neo4j": neo4j,
        "dataset": dataset,
        "git": git,
        "file_sha256": hashes,
        "notes": [
            "Environment evaluated from current working tree; no checkout/reset/stash was performed.",
            "No remote model/API was called. Model digest and counts come from local Ollama /api/tags and /api/show.",
            "Working tree contains pre-existing changes relative to HEAD; raw patch saved as working_tree_changes.patch.",
        ],
    }
    (RUN / "environment.json").write_text(json.dumps(env, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("wrote", RUN / "environment.json")
    print("snapshot consistent:", dataset["snapshot_consistent"], snapshot_digest)
    print("model params:", model_info.get("general.parameter_count"), "ollama version:", nv)


if __name__ == "__main__":
    main()
