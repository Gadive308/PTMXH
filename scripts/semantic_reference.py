"""Independent, parameterized read oracle for reviewed semantic cases."""
from datetime import date
import hashlib
from pathlib import Path

from scripts.audit_chatbot_core import reference
from vnbizgraph.schema import RELATIONS

ROOT = Path(__file__).resolve().parents[1]
LABELS = {"Person", "Organization", "VNBusinessEntity"}
SYMMETRIC = {"CODESHARES_WITH"}


def behaviors(case):
    """Resolve pre-registered outcomes. Each alternative owns its reference."""
    options = [case]
    for alternative in case.get("accepted_behaviors", []):
        if not {"action", "expected", "reference"} <= alternative.keys():
            raise ValueError("An alternative needs an action, expectation and independent reference")
        options.append(dict(case, **alternative))
    statuses = [option["expected"]["retrieval"] for option in options]
    if len(set(statuses)) != len(statuses):
        raise ValueError("Ambiguous behavior status")
    return options


def checked_reference(db, case):
    """Check snapshot facts independently of the runtime's supported operations."""
    expected = case["reference"]
    if case["action"] == "unsupported_schema":
        steps = case["semantic"]["steps"]
        path_pattern(steps)
        role = steps[-1]["relationship"]
        counts = db._read("MATCH ()-[e]->() WHERE e.dataset='vnbizgraph' AND type(e)=$role "
                          "RETURN count(e) AS n", {"role": role})
        if expected is not None or counts[0]["n"] != 0:
            raise ValueError("Unsupported-schema branch needs a zero-edge premise and a null reference")
    if case["action"] == "empty" and expected != {"paths": [], "count": None}:
        raise ValueError("Empty branch needs an explicit empty path reference")
    if expected is None:
        return []
    actual, rows = graph_reference(db, case)
    if actual != expected:
        raise ValueError("Reference mismatch: " + case["id"])
    return rows


def sha256(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def path_pattern(steps):
    if not 1 <= len(steps) <= 4:
        raise ValueError("Reference depth out of bounds")
    pattern = "(a:VNBusinessEntity {id:$anchor})"
    for index, step in enumerate(steps):
        role, label, direction = (step[k] for k in ("relationship", "target_label", "direction"))
        if role not in RELATIONS or label not in LABELS:
            raise ValueError("Unknown reference type")
        if direction == "both" and role not in SYMMETRIC:
            raise ValueError("Undirected semantics not declared")
        connector = {"outgoing": f"-[:{role}]->", "incoming": f"<-[:{role}]-", "both": f"-[:{role}]-"}[direction]
        pattern += connector + f"(n{index}:{label})"
    return pattern


def graph_reference(db, case):
    sem = case["semantic"]
    pattern = path_pattern(sem["steps"])
    params = {"anchor": sem["bindings"][0]["id"]}
    spec = {"kind": "paths", "match": pattern, "params": params}
    ref = reference(db, {"reference": spec, "year": sem["temporal"].get("year"),
                         "temporal": sem["temporal"]["mode"]}, date.today().year)
    if ref["evidence_problems"]:
        raise ValueError(f"Unbound evidence in reference {case['id']}")
    paths = [dict(nodes=[n["id"] for n in row["nodes"]], relationships=[e["id"] for e in row["edges"]],
                  uncertain=row["uncertain"]) for row in ref["rows"]]
    paths.sort(key=lambda p: (p["nodes"], p["relationships"]))
    count = None
    if sem["aggregation"] == "count":
        if sem["temporal"]["mode"] != "unspecified":
            raise ValueError("An independent temporal aggregate oracle is required")
        count = db._read("MATCH p=" + pattern + " WHERE all(e IN relationships(p) WHERE e.dataset='vnbizgraph') "
                         "RETURN count(DISTINCT last(nodes(p)).id) AS n", params)[0]["n"]
    return {"paths": paths, "count": count}, ref["rows"]

