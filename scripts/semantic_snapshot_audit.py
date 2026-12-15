"""Isolate snapshot drift without changing the frozen evaluator or its scores."""
import argparse
import json
from pathlib import Path

import requests

from scripts.evaluate_semantic_understanding import (
    FIXTURES, GenerationMeter, TracedCore, load_split, verify_cases,
)
from scripts.semantic_reference import ROOT, graph_reference, sha256
from scripts.semantic_scoring import observe, semantic_checks
from vnbizgraph.chatbot.config import Settings
from vnbizgraph.chatbot.database import GraphConnection
from vnbizgraph.chatbot.service import ChatbotService


def diagnose(service, case):
    session = "snapshot-audit-" + case["id"]
    meter = GenerationMeter(service.core.settings.ollama_base_url)
    turns = []
    try:
        with meter.patch:
            for text in [*case["prefix_questions"], case["question"]]:
                service.core.last = None
                reply = service.ask(session, text)
                turns.append(dict(question=text, resolved=reply.resolved_question,
                                  status=reply.answer.status, ids=reply.answer.entity_ids))
        result = service.core.last
        obs = observe(result) if result else {}
        checks, _ = semantic_checks(case, obs)
        return dict(turns=turns, calls=meter.calls, observed=obs,
                    semantic_only=checks, paths=result.retrieval.paths if result and result.retrieval else None)
    finally:
        service.reset(session)


def source_hashes():
    return {p.name: sha256(p) for p in sorted((ROOT / "src/vnbizgraph/chatbot").glob("*.py"))}


def main(source=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    original = json.loads((FIXTURES / "semantic_manifest.json").read_text(encoding="utf-8-sig"))
    meta, cases = load_split(FIXTURES / "semantic_development.json", args.manifest)
    hashes = {name: sha256(ROOT / name) for name in original["snapshot_hashes"]}
    if meta != dict(original, snapshot_hashes=hashes):
        raise ValueError("Only snapshot hashes may differ")
    settings = Settings.load()
    url = settings.ollama_base_url.rstrip("/")
    tags = requests.get(url + "/api/tags", timeout=5).json()["models"]
    report = dict(manifest=sha256(args.manifest), fixture=meta["fixture_sha256"],
                  model_digest=next(m["digest"] for m in tags if m["name"] == settings.model_name),
                  ollama=requests.get(url + "/api/version", timeout=5).json()["version"],
                  source=source or source_hashes(),
                  verified=[], drift=[])
    with args.output.open("x", encoding="utf-8") as stream, GraphConnection(settings) as db:
        service = ChatbotService(TracedCore(db, settings))
        report["snapshot"] = db._read("MATCH (n:VNBusinessEntity) RETURN n.snapshot AS snapshot, count(*) AS nodes", {})
        for case in cases:
            try:
                verify_cases(db, [case], meta["split"])
            except ValueError as error:
                if str(error) != "Reference mismatch: " + case["id"]:
                    raise
                actual, _ = graph_reference(db, case)
                report["drift"].append(dict(id=case["id"], frozen=case["reference"], live=actual,
                                            diagnostic=diagnose(service, case)))
            else:
                report["verified"].append(case["id"])
        json.dump(report, stream, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
