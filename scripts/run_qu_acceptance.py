"""Reproduce the two isolated acceptance runs without editing fixtures or the graph."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from unittest.mock import patch

import requests

from scripts import evaluate_semantic_understanding as runner


def historical(output):
    import pytest

    manifest = json.loads((runner.FIXTURES/"semantic_manifest.json").read_text(encoding="utf-8-sig"))
    with tempfile.TemporaryDirectory(prefix="qu-historical-") as folder:
        root = Path(folder)
        for name, expected in manifest["snapshot_hashes"].items():
            path = root/name
            if not path.resolve().is_relative_to(root.resolve()):
                raise ValueError("Snapshot file outside temporary root")
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("xb") as stream:
                ref = manifest["baseline_commit"] + ":" + name
                with subprocess.Popen(["git", "cat-file", "blob", ref], stdout=subprocess.PIPE) as proc:
                    for line in proc.stdout:
                        # The two JSON files were frozen with Windows line endings.
                        stream.write(line.replace(b"\n", b"\r\n") if path.suffix == ".json" else line)
            if proc.returncode or runner.sha256(path) != expected:
                raise ValueError("Historical snapshot mismatch: " + name)
            print(name, expected, flush=True)
        # Only the snapshot resolver changes. The fixture and tests remain in the workspace.
        with patch.object(runner, "ROOT", root):
            return pytest.main(["-q", "tests/test_semantic_evaluation.py", "--tb=short",
                                "--junitxml=" + str(output)])


def development(output):
    settings = runner.Settings.load()
    base = settings.ollama_base_url.rstrip("/")
    if (settings.remote or settings.model_provider.casefold() != "ollama" or settings.model_context_length != 16384
            or base != "http://127.0.0.1:11434" or settings.model_name != "qwen3:4b-instruct"):
        raise ValueError("Requires the local 16K runtime")
    files = [*sorted(Path("src/vnbizgraph/chatbot").glob("*.py")), Path("scripts/launcher.py"),
             Path("src/vnbizgraph/analysis.py"), Path("src/vnbizgraph/network_metrics.py"),
             Path("src/vnbizgraph/api.py"), Path("scripts/run_qu_acceptance.py")]

    def hashes():
        return {str(p):runner.sha256(p) for p in files}

    meta = dict(source=hashes(), turns=[], model=settings.model_name, context=settings.model_context_length,
                qu_reserve=settings.understanding_output_reserve, memory=settings.memory_budget_tokens,
                history=settings.session_history_turns)
    original = runner.TracedCore.answer

    def trace(self, *args, **kwargs):
        result = original(self, *args, **kwargs)
        d = result.context.diagnostics
        meta["turns"].append(dict(question=result.question, latency_ms=result.latency_ms,
                                  answer_ms=result.answer.latency_ms, pack_ms=d.elapsed_ms,
                                  compiled=bool(result.execution and result.execution.compiled), status=result.status,
                                  history=[result.history_available, result.understanding_history_used],
                                  context=d.context_window))
        print(len(meta["turns"]), result.status, flush=True)
        return result

    args = ["evaluate_semantic_understanding", "--manifest", "results/semantic_v2_manifest.json",
            "--mode", "once", "--output", str(output)]
    with (output.with_name(output.stem.removesuffix("_development")+"_trace.json").open("x", encoding="utf8") as stream,
          patch.object(runner.TracedCore, "answer", trace), patch.object(sys, "argv", args)):
        code = runner.main()
        meta["source_unchanged"] = hashes() == meta["source"]
        meta["runtime"] = [{k:m[k] for k in ("name","digest","context_length","size","size_vram")}
                           for m in requests.get(base+"/api/ps", timeout=5).json()["models"]]
        meta["exit"] = code
        json.dump(meta, stream, ensure_ascii=False, indent=2)
    return code


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("historical", "development"))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Choose an unused output path")
    raise SystemExit((historical if args.mode == "historical" else development)(args.output))
