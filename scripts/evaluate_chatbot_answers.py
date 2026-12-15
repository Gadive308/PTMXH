"""Evaluate answers against independent reads from the frozen Phase 4.7 audit."""
import argparse
from dataclasses import asdict
from datetime import date
import hashlib
import json
from pathlib import Path
from time import perf_counter
from unittest.mock import patch

from scripts.audit_chatbot_core import CASES, FINAL_SUITES, FROZEN, reference
from vnbizgraph.chatbot.config import Settings
from vnbizgraph.chatbot.database import GraphConnection
from vnbizgraph.chatbot.orchestrator import GraphRAGOrchestrator


UNSEEN = "8de07dfbd7abc3a87a57099cc473c3a8e54762c2c3cc7cbe9abf617090b575f6"
REMEDIATION_UNSEEN = "e70ba7c622a35094ff5f6a126af9daf523cc8aa15665bc924badfade999f5030"


def manifest(filename, digest):
    text = CASES.with_name(filename).read_text(encoding="utf-8")
    if hashlib.sha256(text.encode()).hexdigest() != digest:
        raise ValueError(f"Frozen fixture changed: {filename}")
    return json.loads(text)


def load_cases(suite):
    manual = {c["id"]: c for c in manifest(*FINAL_SUITES["operator"])}
    if suite == "unseen":
        frozen = manifest("chatbot_answer_unseen.json", UNSEEN)
        return [dict(manual[c["reference"]], question=c["question"], id=c["id"]) for c in frozen]
    other = {c["id"]: c for c in manifest(*FINAL_SUITES["unseen"])}
    if suite == "remediation-unseen":
        originals = {c["id"]: c for c in manifest(CASES.name, FROZEN)}
        references = {**originals, **manual, **other}
        cases = []
        for row in manifest("chatbot_answer_remediation_unseen.json", REMEDIATION_UNSEEN):
            case = dict(references[row["reference"]], id=row["id"], question=row["question"])
            if "count_target" in row:
                case["count_target"] = row["count_target"]
            cases.append(case)
        return cases
    return [manual[k] for k in ("02", "05", "06A")] + [
        other["N10"], manual["07A"], other["N11"], manual["09A"], manual["09C"],
        dict(other["N11"], id="limit", status="resource_limit", cap=2)]


def validate_paths(graph, case, result, rows, check):
    a = result.answer
    expected = {tuple(e["id"] for e in row["edges"]) for row in rows}
    paths = result.evidence.paths if result.evidence else ()
    presented = {paths[i].relationship_ids for i in a.coverage.answered_paths}
    check(a.coverage.retrieved_paths == len(rows), "independent retrieval size")
    check(presented <= expected, "unexpected path")
    if case["intent"] != "path_search":
        check(presented == expected, "list or candidate incomplete")
    elif rows:
        check(bool(presented), "no path explanation")
    if len(presented) < len(expected):
        check(bool(a.limitations), "undisclosed omission")
    edges = {e["id"]: e for row in rows for e in row["edges"]}
    nodes = {n["id"]: n["name"] for row in rows for n in row["nodes"]}
    claims = {c.relationship_id for c in a.claims}
    check(claims == {eid for path in presented for eid in path}, "missing or extra hop claim")
    citations = {item.reference.evidence_id: item for item in a.citations}
    check(set(citations) == {c.evidence_id for c in a.claims}, "unbound citation")
    for c in a.claims:
        edge, cite = edges.get(c.relationship_id), citations.get(c.evidence_id)
        check(edge and cite and (edge["source"], edge["target"]) == c.entity_ids and
              c.relationship_type == edge["type"] and c.evidence_id in edge["evidence_ids"] and
              cite.reference.relationship_id == edge["id"] and f"[{cite.marker}]" in c.text and
              all(nodes[n] in a.text for n in c.entity_ids) and f"[{cite.marker}]" in a.text,
              "incorrect directed claim or citation")
    examples = []
    if citations:
        records = graph._read("MATCH ()-[r]->() WHERE r.dataset='vnbizgraph' AND r.id IN $ids "
                              "RETURN r.id AS id,r.evidence_json AS records LIMIT 100", {"ids": list(claims)})
        originals = {(row["id"], v["id"]): v for row in records for v in json.loads(row["records"])}
        for item in citations.values():
            ref = item.reference
            original = originals.get((ref.relationship_id, ref.evidence_id), {})
            check(original.get("raw_excerpt") and all(original.get(k) == getattr(ref.provenance, k)
                  for k in ("page_id", "revision_id", "title", "revision_url", "url", "locator", "method")),
                  "wrong original source metadata")
            examples.append(dict(marker=item.marker, evidence_id=ref.evidence_id,
                                 excerpt=(original.get("raw_excerpt") or "")[:420]))
    if case.get("temporal") == "current":
        check(a.qualifications and all(c.temporal == "uncertain" for c in a.claims)
              and "hiện nay" in " ".join(a.qualifications),
              "present-day validity overstated")
    return examples


def evaluate(app, graph, case):
    ref = reference(graph, case, date.today().year)
    started = perf_counter()
    with patch.object(app.understanding.model, "generate_json", wraps=app.understanding.model.generate_json) as interpret:
        result = app.answer(case["question"])
    elapsed = perf_counter() - started
    a, d = result.answer, result.context.diagnostics
    failures = []

    def check(ok, detail):
        if not ok:
            failures.append(detail)

    kind = case.get("reference", {}).get("kind")
    rows = ref["rows"]
    expected = case.get("clarification_kind") or case["status"]
    check(a.status == expected, f"expected {expected}, got {a.status}")
    check(result.understanding and result.understanding.intent == case["intent"], "unexpected intent")
    check(not ref["evidence_problems"], "reference evidence record mismatch")
    excerpts = []
    if kind == "count":
        count = rows[0]["count"]
        if expected == "resource_limit":
            check(count > case["cap"] and not a.claims, "incomplete count returned")
        else:
            check(len(a.claims) == 1 and (a.claims[0].count, a.claims[0].count_unit) ==
                  (count, case["count_target"]) and str(count) in a.text and not a.citations, "aggregate mismatch")
    elif kind == "node":
        check({v["id"] for v in rows} == set(a.entity_ids) and all(v["name"] in a.text for v in rows),
              "entity metadata mismatch")
    elif kind == "paths":
        excerpts = validate_paths(graph, case, result, rows, check)
    if expected == "success" and kind in ("paths", "node") and rows:
        check(a.method in ("model", "hybrid") and a.validation == "validated", "no validated model realization")
    else:
        check(a.answer_model_calls == 0, "unnecessary answer call")
    if a.answer_model_calls:
        check(a.input_tokens and a.output_tokens and a.input_tokens <= result.context.token_count and
              (d.exact_input_tokens is None or a.input_tokens == d.exact_input_tokens) and
              a.output_tokens <= d.reserved_output_tokens and
              result.context.token_count + d.reserved_output_tokens + d.safety_margin <= d.context_window,
              "runtime budget mismatch")
    return dict(id=case["id"], question=case["question"], expected=expected, failures=failures, answer=asdict(a),
                reference_rows=len(rows), reference_count=rows[0]["count"] if kind == "count" else None,
                source_excerpts=excerpts, prompt_charged=result.context.token_count, counting=d.counting_method,
                reserve=d.reserved_output_tokens, margin=d.safety_margin, window=d.context_window,
                elapsed_seconds=round(elapsed, 3), understanding_calls=interpret.call_count)


def run_case(graph, app, case):
    if "cap" in case:
        app = GraphRAGOrchestrator(graph, graph.settings.model_copy(update={"max_query_results":case["cap"]}))
    return evaluate(app, graph, case)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--suite", choices=("known", "unseen", "remediation-unseen"), required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    cases = load_cases(args.suite)
    settings = Settings.load()
    with GraphConnection(settings) as graph:
        app = GraphRAGOrchestrator(graph, settings)
        with args.output.open("x", encoding="utf-8") as out:
            rows = []
            for case in cases:
                row = run_case(graph, app, case)
                rows.append(row)
                print(row["id"], row["answer"]["method"], row["failures"] or "PASS", flush=True)
            json.dump(dict(suite=args.suite, model=settings.model_name, cases=rows), out, ensure_ascii=False, indent=2)
    return int(any(r["failures"] for r in rows))


if __name__ == "__main__":
    raise SystemExit(main())
