"""Paired local chat check. Run at the repository root with python -m scripts.ag_restoration."""
from dataclasses import asdict, replace
import json
from pathlib import Path
import re
import subprocess
import sys
from types import ModuleType

from vnbizgraph.chatbot import answers
from vnbizgraph.chatbot.config import Settings
from vnbizgraph.chatbot.database import GraphConnection
from vnbizgraph.chatbot.orchestrator import GraphRAGOrchestrator
from vnbizgraph.chatbot.session import SessionResolver, capture_turn, related_history


BASE = "ca0fae7d61fb3d8e42663c8342bb4247b2ce9710"
CASES = [
    ("overview", "VinFast là tổ chức nào?"),
    ("followup", "Công ty mẹ của công ty đó là gì?"),
    ("direct", "Ai sáng lập Elite Model Management?"),
    ("common", "Ai là nhà sáng lập chung của VinSmart và WinMart?"),
    ("roles", "Đỗ Việt Hùng và Trương Gia Bình cùng giữ chức vụ tại tổ chức nào?"),
    ("path", "Alain Kittler và The Society Management có liên hệ gì với nhau qua tối đa 2 bước?"),
    ("typed", "Ai sáng lập công ty mẹ của VinFast?"),
    ("temporal", "Ai đang là tổng giám đốc của TNI King Coffee?"),
    ("count", "VinFast có bao nhiêu công ty mẹ?"),
    ("count_alt", "Có bao nhiêu công ty mẹ của VinFast?"),
    ("empty", "Alain Kittler có sáng lập VinFast không?"),
    ("source", "Ai sáng lập Emotiv?"),
]


def baseline():
    mod = ModuleType("vnbizgraph.chatbot._baseline_ag")
    mod.__package__ = answers.__package__
    sys.modules[mod.__name__] = mod
    source = subprocess.check_output(["git", "show", BASE + ":src/vnbizgraph/chatbot/answers.py"])
    exec(compile(source, BASE + "/answers.py", "exec"), mod.__dict__)
    return mod


def verify(db, answer):
    direct = db._read(
        "MATCH (s)-[r]->(t) WHERE r.dataset='vnbizgraph' AND r.id IN $ids "
        "RETURN r.id AS id, s.id AS src, type(r) AS kind, t.id AS dst, r.evidence_ids AS refs",
        {"ids": list(answer.relationship_ids)}) if answer.relationship_ids else []
    edges = {row["id"]: row for row in direct}
    markers = {int(m) for m in re.findall(r"\[(\d+)\]", answer.text)}
    assert markers == set(range(1, len(answer.citations) + 1))
    mapping = {}
    for cite in answer.citations:
        ref = cite.reference
        row = edges[ref.relationship_id]
        assert ref.evidence_id in row["refs"]
        assert any(c.relationship_id == row["id"] and c.evidence_id == ref.evidence_id
                   and c.entity_ids == (row["src"], row["dst"]) and c.relationship_type == row["kind"]
                   and f"[{cite.marker}]" in c.text for c in answer.claims)
        mapping[cite.marker] = [ref.relationship_id, ref.evidence_id, ref.provenance.revision_url]
    assert set(answer.cited_evidence_ids) == {c.evidence_id for c in answer.claims if c.evidence_id}
    return dict(text=answer.text, status=answer.status, method=answer.method, validation=answer.validation,
                calls=answer.answer_model_calls, ms=round(answer.latency_ms, 3), markers=mapping)


def compare(db, core, old, history, kind, question):
    if kind != "followup":
        history.clear()
    resolved = SessionResolver().resolve(question, history)
    memory = related_history(history, resolved, core.schema.relationship_types) if resolved.bindings else ()
    r = core.run(resolved.text, resolution=resolved, memory=memory, system_instructions=answers.INSTRUCTIONS)
    assert not r.error, r.error
    before = core.context_manager.prepare(r, memory=memory, system_instructions=old.INSTRUCTIONS)
    assert before.text == r.context.text and before.evidence_ids == r.context.evidence_ids
    model = core.understanding.model
    a = old.HybridAnswerGenerator(model, prefer_deterministic=True).generate(replace(r, context=before))
    b = answers.HybridAnswerGenerator(model, prefer_deterministic=True).generate(r)
    r.answer = b
    history.append(capture_turn(r))
    p, data = r.plan, r.retrieval
    nodes = {n["id"]: n["name"] for n in data.nodes}
    for path in data.uncertain_paths:
        nodes.update((n["id"], n["name"]) for n in path["nodes"])
    count = None
    if kind.startswith("count"):
        count = db._read("MATCH (:Organization {name:$name})-[r:SUBSIDIARY_OF]->(p:Organization) "
                         "WHERE r.dataset='vnbizgraph' RETURN count(DISTINCT p) AS n", {"name": "VinFast"})[0]["n"]
        if data.aggregation is not None:
            assert a.claims[0].count == b.claims[0].count == count
    return dict(case=kind, question=question, resolved=resolved.text, intent=r.understanding.intent,
                hints=r.understanding.relationship_hints, time=r.understanding.temporal.mode,
                entities=[(l.resolved.id, l.resolved.name) for l in r.links if l.resolved],
                plan=p.template, state=p.state, reason=p.reason, unit=p.count_target, reference_count=count,
                steps=[(s.direction, s.relationship) for s in p.steps], max_hops=p.max_hops,
                status=r.status, nodes=nodes, paths=[asdict(x) for x in r.evidence.paths],
                edges=[asdict(x) for x in r.evidence.edges], aggregate=data.aggregation,
                selected=[dict(id=x.evidence_id, edge=x.relationship_id, title=x.provenance.title,
                               excerpt=x.excerpt[:240]) for x in r.evidence.selected],
                packed=r.context.evidence_ids, before=verify(db, a), after=verify(db, b))


def main():
    settings = Settings.load()
    if (settings.model_provider != "ollama" or settings.model_name != "qwen3:4b-instruct"
            or settings.ollama_base_url.rstrip("/") != "http://127.0.0.1:11434"
            or settings.neo4j_uri != "bolt://127.0.0.1:17687" or settings.model_context_length != 16384):
        raise RuntimeError("Expected local checkpoint configuration")
    old, history, rows = baseline(), [], []
    report = dict(baseline=BASE, model=settings.model_name, context=settings.model_context_length, rows=rows)
    with GraphConnection(settings) as db:
        core = GraphRAGOrchestrator(db, settings)
        for kind, question in CASES:
            row = compare(db, core, old, history, kind, question)
            rows.append(row)
            print(kind, row["plan"], row["after"]["validation"], row["after"]["ms"], flush=True)
            Path("results/ag_restoration.json").write_text(
                json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
