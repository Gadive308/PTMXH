"""Read-only Milestone 9.8 checks. Keep the teammate rubric separate from source binding."""
import argparse
from dataclasses import asdict
from datetime import date
import json
from pathlib import Path
import re

from scripts.audit_chatbot_core import reference
from scripts.evaluate_answer_quality import CASES, check_answer
from scripts.evaluate_chatbot_answers import validate_paths
from vnbizgraph.chatbot.config import Settings
from vnbizgraph.chatbot.database import GraphConnection
from vnbizgraph.chatbot.orchestrator import GraphRAGOrchestrator

EXTRA = {
    "D01": "FPT Software đã mua lại công ty nào?",
    "D04": "Hiện nay ai là tổng giám đốc của Vingroup?",
    "P01": "Alain Kittler và The Society Management có liên hệ gì với nhau trong đồ thị?",
}
# Independent patterns for the direct demos. Values and IDs come only from the snapshot.
DIRECT = {
    "D01": ("(a:Organization {name:$a})-[:ACQUIRED]->(b:Organization)", "FPT Software"),
    "Q02": ("(a:Organization {name:$a})<-[:FOUNDED]-(b:Person)", "Elite Model Management"),
    "Q03": ("(a:Organization {name:$a})<-[:CEO_OF]-(b:Person)", "VinFast"),
    "D04": ("(a:Organization {name:$a})<-[:CEO_OF]-(b:Person)", "Tập đoàn Vingroup"),
    "Q08": ("(a:Organization {name:$a})-[:SUBSIDIARY_OF]->(b:Organization {name:$b})", "VinFast"),
}


def audit(graph, key, result):
    answer = result.answer
    markers = {c.marker: (c.reference.relationship_id, c.reference.evidence_id) for c in answer.citations}
    cited = [c for c in answer.claims if c.evidence_id]
    pairs = [(c.relationship_id, c.evidence_id) for c in cited]
    checks = dict(
        reportable_status=answer.status not in ("stage_error", "database_error", "invalid_plan"),
        visible_warnings=all(answer.text.count(w) == 1 for w in (*answer.qualifications, *answer.limitations)),
        no_duplicate_claims=len(pairs) == len(set(pairs)),
        marker_sequence=list(markers) == list(range(1, len(answer.citations)+1)),
        citation_bindings=(set(markers.values()) == set(pairs)
                           and tuple(e for _, e in markers.values()) == answer.cited_evidence_ids
                           and set(re.findall(r"\[(\d+)\]", answer.text)) == set(map(str, markers))
                           and all(c.text in answer.text and re.findall(r"\[(\d+)\]", c.text) == [str(m)]
                                   for c, pair in zip(cited, pairs) for m, p in markers.items() if p == pair)),
    )
    if key in DIRECT:
        pattern, name = DIRECT[key]
        params = {"a": name}
        if key == "Q08":
            params["b"] = "Tập đoàn Vingroup"
        mode = {"D04": "current", "D01": "historical"}.get(key, "unspecified")
        spec = dict(intent="direct_relationship", temporal=mode,
                    reference=dict(kind="paths", match=pattern, params=params))
        ref = reference(graph, spec, date.today().year)
        problems = list(ref["evidence_problems"])
        if result.evidence:
            validate_paths(graph, spec, result, ref["rows"], lambda ok, msg: None if ok else problems.append(msg))
        checks["independent_paths_and_sources"] = bool(ref["rows"] and result.evidence and not problems)
        checks["direct_status"] = answer.status == ("insufficient_temporal_evidence" if key == "D04" else "success")
        if key == "Q08":
            checks["affirmative"] = answer.text.startswith("Có.") and bool(ref["rows"])
        if key == "D01":
            years = {e["id"]: e["event_year"] for row in ref["rows"] for e in row["edges"]}
            checks["event_years"] = all(not years.get(c.relationship_id) or
                                        str(years[c.relationship_id]) in c.text for c in cited)
    elif key == "Q01":
        nodes = graph._read("MATCH (n:Organization {name:$name}) RETURN n.id AS id, n.aliases AS aliases LIMIT 2",
                            {"name": "VinFast"})
        checks["identity"] = (len(nodes) == 1 and answer.entity_ids == (nodes[0]["id"],)
                              and "VinFast" in answer.text and "tổ chức" in answer.text and not answer.citations)
    elif key == "P01":
        rows = graph._read("MATCH (a:Person {name:$a})-[r:FOUNDED]->(m:Organization)"
                           "<-[s:SUBSIDIARY_OF]-(b:Organization {name:$b}) "
                           "WHERE r.dataset='vnbizgraph' AND s.dataset='vnbizgraph' "
                           "RETURN r.id AS first, s.id AS second LIMIT 2",
                           {"a": "Alain Kittler", "b": "The Society Management"})
        checks["ordered_two_hop"] = any(
            any(row["first"] == c.relationship_id and row["second"] == d.relationship_id
                and c.entity_ids[1] == d.entity_ids[1] and c.text + " " + d.text in answer.text
                for c in cited for d in cited) for row in rows)
    if result.evidence and result.evidence.paths:
        paths = result.evidence.paths
        # An indented branch inherits only the preceding explicitly cited prefix.
        explanations, prefix = [], ""
        for line in answer.text.splitlines():
            if line.startswith("  "):
                explanations.append(prefix + " " + line.strip())
            else:
                prefix = line
                explanations.append(line)
        checks["complete_explanations"] = bool(answer.coverage.answered_paths) and all(
            any(all(any(c.relationship_id == rid and c.text in line for c in cited)
                    for rid in paths[i].relationship_ids) for line in explanations)
            for i in answer.coverage.answered_paths)
        checks["disclosed_omissions"] = (len(answer.coverage.answered_paths) == len(paths)
                                         and not result.at_row_limit) or bool(answer.limitations)
    return checks


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    settings = Settings.load()
    if (settings.model_provider != "ollama" or settings.ollama_base_url.rstrip("/") != "http://127.0.0.1:11434"
            or settings.model_context_length != 16384 or settings.neo4j_uri != "bolt://127.0.0.1:17687"):
        raise ValueError("Requires local Ollama 16K and local Neo4j")
    if args.output.exists():
        raise FileExistsError(args.output)
    cases = json.loads(CASES.read_text(encoding="utf8"))
    rows = []
    with GraphConnection(settings) as graph:
        app = GraphRAGOrchestrator(graph, settings)
        for case in cases + [dict(id=k, question=q) for k, q in EXTRA.items()]:
            result = app.answer(case["question"])
            answer = result.answer
            rubric = check_answer(case, answer) if case["id"] not in EXTRA else {}
            checks = audit(graph, case["id"], result)
            row = dict(id=case["id"], question=case["question"], checks=checks, original_rubric=rubric,
                       status=answer.status, method=answer.method, validation=answer.validation, text=answer.text,
                       error=asdict(result.error) if result.error else None,
                       understanding=result.understanding.model_dump() if result.understanding else None,
                       retrieval=result.status, template=result.plan.template if result.plan else None,
                       coverage=asdict(answer.coverage), claims=[asdict(c) for c in answer.claims],
                       sources=[dict(marker=c.marker, relationship=c.reference.relationship_id,
                                     evidence=c.reference.evidence_id, revision=c.reference.provenance.revision_url)
                                for c in answer.citations])
            rows.append(row)
            print(row["id"], row["status"], [k for k, ok in checks.items() if not ok], flush=True)
    summary = dict(model=settings.model_name, context=settings.model_context_length,
                   original_total=len(cases), original_passed=sum(all(r["original_rubric"].values())
                                                                  for r in rows[:len(cases)]),
                   audit_total=len(rows), audit_passed=sum(all(r["checks"].values()) for r in rows))
    with args.output.open("x", encoding="utf8") as stream:
        json.dump(dict(summary=summary, cases=rows), stream, ensure_ascii=False, indent=2)
    print(summary)


if __name__ == "__main__":
    main()
