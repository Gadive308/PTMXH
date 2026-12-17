"""Small local service profile. No model unload, external provider, prompt logging or answer cache."""
import argparse
from collections import Counter
from contextlib import contextmanager
from hashlib import sha256
import json
from pathlib import Path
from time import perf_counter
from unittest.mock import patch

import requests

from vnbizgraph.chatbot import context_budget, semantic_trace
from vnbizgraph.chatbot.config import Settings
from vnbizgraph.chatbot.database import GraphConnection
from vnbizgraph.chatbot.orchestrator import GraphRAGOrchestrator
from vnbizgraph.chatbot.service import ChatbotService


SAMPLE = {
    "single": "Giám đốc tài chính của FPT Shop là ai?",
    "list": "Những ai sáng lập Elite Model Management?",
    "chain": "Ai sáng lập công ty mẹ của Bách Hóa Xanh?",
    "path": "Tìm đường đi giữa Alain Kittler và The Society Management trong tối đa 2 bước?",
    "count": "Tập đoàn Novaland có bao nhiêu thành viên HĐQT trong đồ thị?",
}


class Capture(GraphRAGOrchestrator):
    def answer(self, *args, **kwargs):
        self.last = super().answer(*args, **kwargs)
        return self.last


def settings():
    cfg = Settings.load()
    if (cfg.remote or cfg.model_provider != "ollama" or cfg.model_name != "qwen3:4b-instruct"
            or cfg.ollama_base_url.rstrip("/") != "http://127.0.0.1:11434" or cfg.model_context_length != 16384
            or cfg.neo4j_uri != "bolt://127.0.0.1:17687"):
        raise ValueError("Expected local 16K acceptance runtime")
    return cfg


def residency(cfg):
    models = requests.get(cfg.ollama_base_url.rstrip("/") + "/api/ps", timeout=5, allow_redirects=False).json()
    return [{k:m.get(k) for k in ("name", "digest", "context_length", "size", "size_vram")}
            for m in models["models"] if m["name"] == cfg.model_name]


@contextmanager
def measured(core, calls, times):
    original = requests.Session.request

    def request(session, method, url, **kwargs):
        start = perf_counter()
        response = original(session, method, url, **kwargs)
        elapsed = (perf_counter() - start) * 1000
        if url.endswith(("/api/generate", "/api/chat")):
            body = response.json()
            fmt = kwargs["json"].get("format") or {}
            choices = [len(p.get("enum", [])) for p in fmt.get("properties", {}).values()]
            calls.append(dict(stage="ag" if url.endswith("/api/chat") else "qu", http_ms=elapsed,
                              input=body["prompt_eval_count"], output=body["eval_count"], choices=choices,
                              **{k+"_ms":body[k+"_duration"]/1e6 for k in ("total", "load", "prompt_eval", "eval")
                                 if k+"_duration" in body}))
        return response

    def clock(fn, key):
        def timed(*args, **kwargs):
            start = perf_counter()
            try:
                return fn(*args, **kwargs)
            finally:
                times[key] += (perf_counter() - start) * 1000
        return timed

    with (patch.object(requests.Session, "request", request),
          patch.object(context_budget, "_json", clock(context_budget._json, "context_json")),
          patch.object(core.evidence_manager, "bundle", clock(core.evidence_manager.bundle, "evidence")),
          patch.object(core.understanding.model, "answer_chat", clock(core.understanding.model.answer_chat, "ag_adapter"))):
        yield


def profile(cfg, graph):
    before = residency(cfg)
    core = Capture(graph, cfg)
    service = ChatbotService(core)
    rows = []
    for i, key in enumerate([*SAMPLE, *reversed(SAMPLE)]):
        calls, times = [], Counter()
        with measured(core, calls, times):
            start = perf_counter()
            answer = service.ask(str(i), SAMPLE[key]).answer
            times["total"] = (perf_counter() - start) * 1000
        r = core.last
        times.update(r.latency_ms)
        times.update(context=r.context.diagnostics.elapsed_ms, answer=answer.latency_ms,
                     render_validate=answer.latency_ms - times["ag_adapter"])
        # Isolate diagnostic projection cost on a fixed plan, outside all timed requests.
        for active in (False, True):
            start = perf_counter()
            for _ in range(100):
                if active:
                    with semantic_trace.capture_semantics():
                        semantic_trace.planned(r.plan)
                else:
                    semantic_trace.planned(r.plan)
            times["trace_plan_on" if active else "trace_plan_off"] = (perf_counter() - start) * 10
        signature = [(c.entity_ids, c.relationship_id, c.relationship_type, c.evidence_id, c.temporal,
                      c.recorded_time, c.event_year, c.count, c.count_unit) for c in answer.claims]
        rows.append(dict(key=key, question=SAMPLE[key], status=answer.status, method=answer.method,
                         validation=answer.validation, text=answer.text, calls=calls, ms=times,
                         signature=sha256(json.dumps(signature).encode()).hexdigest(),
                         paths=answer.coverage.answered_paths, markers=answer.cited_evidence_ids))
        print(i, key, answer.status, answer.method, round(times["total"]), flush=True)
    return dict(before=before, after=residency(cfg), rows=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    cfg = settings()
    with GraphConnection(cfg) as graph, args.output.open("x", encoding="utf8") as out:
        json.dump(profile(cfg, graph), out, ensure_ascii=False, indent=2)
