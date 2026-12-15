"""Answer-quality rubric checks against a live GraphRAG orchestrator."""
import argparse
import json
import re
from pathlib import Path
from time import perf_counter

from vnbizgraph.chatbot.config import Settings
from vnbizgraph.chatbot.database import GraphConnection
from vnbizgraph.chatbot.orchestrator import GraphRAGOrchestrator


CASES = Path(__file__).resolve().parents[1] / "tests/fixtures/answer_quality_v2.json"


def check_answer(case, answer):
    checks = {}

    def check(name, condition):
        checks[name] = bool(condition)

    check("status", answer.status == case["expected_status"])
    check("non_empty", bool(answer.text.strip()))
    check(
        "no_caveat_in_text",
        all(item not in answer.text for item in (*answer.qualifications, *answer.limitations))
        and "Lưu ý" not in answer.text,
    )
    cited = {citation.reference.evidence_id for citation in answer.citations}
    check(
        "citations_match_claims",
        {claim.evidence_id for claim in answer.claims if claim.evidence_id} <= cited,
    )
    if case.get("min_citations") is not None:
        check("min_citations", len(answer.citations) >= case["min_citations"])
    if case.get("must_contain"):
        text = answer.text.casefold()
        check("must_contain", all(term.casefold() in text for term in case["must_contain"]))
    if case.get("starts_with"):
        check("starts_with", answer.text.startswith(case["starts_with"]))
    if case.get("has_number"):
        check("has_number", any(char.isdigit() for char in answer.text))
    if case.get("claims_in_text"):
        markers = [
            match[1] for claim in answer.claims
            for match in [re.search(r"\[(\d+)\]", claim.text)] if match
        ]
        check("claims_in_text", bool(answer.claims) and bool(markers)
              and all(f"[{marker}]" in answer.text for marker in markers))
    if case.get("caveat_present"):
        check("caveat_present", bool(answer.qualifications))
    return checks


def evaluate(app, case):
    started = perf_counter()
    result = app.answer(case["question"])
    elapsed = perf_counter() - started
    answer = result.answer
    checks = check_answer(case, answer)
    return {
        "id": case["id"],
        "category": case["category"],
        "question": case["question"],
        "status": answer.status,
        "method": answer.method,
        "validation": answer.validation,
        "citations": len(answer.citations),
        "claims": len(answer.claims),
        "latency_seconds": round(elapsed, 3),
        "checks": checks,
        "failures": [name for name, passed in checks.items() if not passed],
        "text": answer.text,
        "qualifications": list(answer.qualifications),
        "limitations": list(answer.limitations),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--cases", type=Path, default=CASES)
    args = parser.parse_args()
    cases = json.loads(args.cases.read_text(encoding="utf-8"))
    settings = Settings.load()
    rows = []
    with GraphConnection(settings) as graph:
        app = GraphRAGOrchestrator(graph, settings)
        for case in cases:
            row = evaluate(app, case)
            rows.append(row)
            print(f"{row['id']} {row['category']}: "
                  f"{'PASS' if not row['failures'] else 'FAIL ' + ','.join(row['failures'])} "
                  f"({row['status']}, {row['method']}, {row['latency_seconds']}s)")
    summary = {
        "model": settings.model_name,
        "context_length": settings.model_context_length,
        "total": len(rows),
        "passed": sum(1 for row in rows if not row["failures"]),
        "by_method": {
            method: sum(1 for row in rows if row["method"] == method)
            for method in sorted({row["method"] for row in rows})
        },
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps({"summary": summary, "cases": rows}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(summary, ensure_ascii=False))


if __name__ == "__main__":
    main()
