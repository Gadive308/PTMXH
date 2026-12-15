"""Map a backend trace to observable semantics and score it against a frozen case."""
from collections import Counter
import json
import re

from scripts.audit_chatbot_core import path_key
from scripts.evaluate_chatbot_answers import validate_paths
from scripts.semantic_reference import SYMMETRIC
from vnbizgraph.chatbot.answers import _STATES, readings
from vnbizgraph.chatbot.entity_linking import normalize

PASS, FAIL, NA, UNKNOWN = "pass", "fail", "not_applicable", "unobserved"
METRICS = ("intent", "relations", "ordered_plan", "direction", "entity_linking", "aggregation",
           "ranking", "temporal", "retrieval_exact", "grounded_answer", "clarification",
           "invalid_plan", "unsupported_claims", "end_to_end")


def same(value, expected):
    return UNKNOWN if value is None else PASS if value == expected else FAIL


def canonical_step(role, direction, label):
    return (role, "symmetric" if role in SYMMETRIC else direction, label)


def stage_relations(case, calls, validated, plan):
    expected = [step["relationship"] for step in case["semantic"]["steps"]]
    drafts = [call for call in calls if call.get("relation_request")]
    raw = None
    if drafts:
        try:
            payload = json.loads(drafts[-1].get("raw") or "null")
        except (TypeError, ValueError):
            payload = None
        hints = payload.get("relationship_hints") if isinstance(payload, dict) else None
        if isinstance(hints, list) and all(isinstance(role, str) for role in hints):
            raw = hints
    stages = {"raw": raw, "validated": validated,
              "planned": [step.relationship for step in plan.steps] if plan is not None else None}
    report = {}
    for stage, roles in stages.items():
        if roles is None:
            report[stage] = None
            continue
        # Hints describe selected types. Only the plan expresses repeated traversal.
        actual = Counter(roles if stage == "planned" else set(roles))
        wanted = Counter(expected if stage == "planned" else set(expected))
        tp = sum((actual & wanted).values())
        report[stage] = dict(roles=roles, tp=tp, fp=actual.total()-tp, fn=wanted.total()-tp)
    return report


def observe(result):
    """Baseline-specific adapter. A candidate adapter can produce the same neutral fields."""
    u, p = result.understanding, result.plan
    if not u:
        return {}
    steps = []
    if p:
        for s in p.steps:
            end = s.stored_target if s.direction == "outgoing" else s.stored_source
            label = next((x for x in end if x != "VNBusinessEntity"), "VNBusinessEntity")
            steps.append(canonical_step(s.relationship, s.direction, label))
    # Hints are unordered and cannot establish a multi-hop order or a direction.
    relations = [s[0] for s in steps] or list(u.relationship_hints)
    unit = p.count_target if p else None
    if steps and unit in ("source", "target") and (
            steps[-1][1] == "symmetric" or (unit == "target") == (steps[-1][1] == "outgoing")):
        unit = "distinct_endpoint"
    ids = [l.resolved.id for l in result.links if l.resolved]
    missed = [normalize(l.mention.text) for l in result.links if l.status == "not_found"]
    binding_roles = [("anchor" if i == 0 else "endpoint", eid) for i,eid in enumerate(ids)]
    years = re.findall(r"(?<!\d)\d{4}(?!\d)", u.temporal.phrase or "")
    return dict(intent=u.intent, relations=relations, steps=steps, bindings=binding_roles, missed=missed,
                target_label=u.expected_label or (steps[-1][2] if steps else None),
                hops=len(steps) if steps else u.hops, aggregation=u.aggregation, count_target=unit,
                ranking=u.ranking, metrics=u.analytics, limit=u.limit, temporal_mode=u.temporal.mode, years=years)


def semantic_checks(case, obs):
    s = case["semantic"]
    checks = dict.fromkeys(METRICS, NA)
    expected = [canonical_step(x["relationship"], x["direction"], x["target_label"]) for x in s["steps"]]
    checks["intent"] = same(obs.get("intent"), s["intent"])
    if case["action"] in ("clarify", "clarify_role") and obs.get("intent") == "direct_relationship":
        # Clarifying an identified but underspecified relationship is semantically valid.
        checks["intent"] = PASS
    wanted = Counter(x[0] for x in expected)
    actual = Counter(obs.get("relations", []))
    overlap = sum((wanted & actual).values())
    relation_counts = None
    if expected or actual:
        checks["relations"] = same(actual if "relations" in obs else None, wanted)
        if "relations" in obs:
            relation_counts = dict(tp=overlap, fp=sum(actual.values())-overlap, fn=sum(wanted.values())-overlap)
    if expected and case["action"] not in ("entity_not_found", "unsupported_schema"):
        steps = obs.get("steps")
        checks["direction"] = same(None if steps is None else [x[1] for x in steps], [x[1] for x in expected])
        checks["ordered_plan"] = same(None if steps is None else (steps,obs["hops"],obs["target_label"]),
                                      (expected,s["hops"],s["target_label"]))
    if s["bindings"]:
        b = [(v["role"],v["id"]) for v in s["bindings"] if v["id"]]
        absent = [normalize(v["name"]) for v in s["bindings"] if not v["id"]]
        checks["entity_linking"] = same(None if "bindings" not in obs else (obs["bindings"],obs["missed"]), (b,absent))
    if s["steps"] or s["aggregation"] == "count" or s["ranking"]:
        checks["aggregation"] = same(None if not obs else (obs["aggregation"],obs["count_target"]),
                                     (s["aggregation"],s["count_target"]))
    if s["ranking"]:
        rank = s["ranking"]
        scope = obs.get("target_label") or "VNBusinessEntity"
        checks["ranking"] = same(None if not obs else (obs["metrics"],obs["ranking"],obs["limit"],scope),
                                 ([rank["metric"]],rank["direction"],rank["limit"],rank["scope"]))
        if checks["ranking"]==PASS and rank["metric"]=="degree":
            checks["ranking"]=same(obs.get("degree_definition"),"in_degree + out_degree")
    if s["steps"]:
        t=s["temporal"]
        checks["temporal"] = same(None if not obs else (obs["temporal_mode"],obs["years"]),
                                  (t["mode"],[str(t["year"])] if t.get("year") else []))
    return checks, relation_counts


def targeted(text, families):
    words = " " + normalize(text) + " "
    return bool(families and all(any(re.search(r"(?<!\w)"+re.escape(normalize(term))+r"(?!\w)", words)
                                     for term in family) for family in families))


def actual_path_set(data):
    known = {(path_key(p["nodes"], p["relationships"]),False) for p in data.paths}
    unsure = {(path_key([n["id"] for n in p["nodes"]],[e["id"] for e in p["relationships"]]),True)
              for p in data.uncertain_paths}
    return known | unsure


def audit_prose(answer, case, unsupported, review):
    """Only exact reviewed prose or checked claim spans can escape independent review."""
    allowed = set(case["expected"].get("reviewed_prose", ()))
    state = _STATES.get(answer.status)
    if state:
        allowed.add(state)
    if answer.status == "missing_constraints":
        allowed.add(_STATES["clarification_required"])
    if case["action"] in ("clarify", "clarify_role", "clarify_reference"):
        allowed.update(("Bạn muốn hỏi về công ty mẹ hay cá nhân điều hành?",
                        "Bạn muốn hỏi về CEO hay chủ tịch HĐQT?",
                        "Bạn muốn hỏi về thực thể hoặc quan hệ nào? Vui lòng nêu tên cụ thể."))
    if answer.citations:
        allowed.add("Các phát biểu dựa trên bản trích xuất từ nguồn và chưa được thẩm định độc lập.")
    if any("historical" in claim.recorded_time for claim in answer.claims):
        allowed.add("Dữ liệu có ghi nhận lịch sử. Các quan hệ được liệt kê có thể thuộc những thời điểm khác nhau.")
    if any("current_as_reported" in claim.recorded_time for claim in answer.claims):
        allowed.add("Nguồn mô tả quan hệ tại thời điểm của bản sửa đổi. Hiệu lực hiện nay chưa được xác nhận.")
    temporal = case["semantic"]["temporal"]
    if temporal["mode"] == "historical" and answer.claims:
        allowed.add("Câu trả lời xét các ghi nhận trong quá khứ.")
    if temporal.get("year") and answer.claims:
        for year in (str(temporal["year"]), f"năm {temporal['year']}"):
            allowed.add(f"Phạm vi thời gian được hỏi: {year}.")
    if any(claim.temporal == "uncertain" for claim in answer.claims):
        end = "vẫn còn hiệu lực hiện nay." if temporal["mode"] == "current" else "trong thời gian được hỏi."
        allowed.add("Chứng cứ về thời điểm chưa đủ để xác nhận quan hệ " + end)

    def classify(text):
        if not text.strip() or text.strip() in allowed:
            return
        # A positive, uncited subject–predicate assertion is demonstrably unbound.
        # Unrecognized language (including questions and caveats) needs a human.
        for sentence in re.split(r"(?<=[.!?])\s+|\n+", text.strip()):
            if sentence in allowed or sentence.endswith("?"):
                continue
            if re.fullmatch(r"[A-ZĐÀ-Ỹ][\w .&-]{0,100}? (?:là công ty (?:con|mẹ) của|"
                            r"là (?:CEO|chủ tịch|tổng giám đốc) của|sở hữu toàn bộ) [\w &-]+[.!]?",
                            sentence):
                unsupported.append("uncited factual assertion: " + sentence)
                return
        review.append("independent prose review: " + text.strip())

    residual = answer.text
    for segment in sorted([claim.text for claim in answer.claims] +
                          list(answer.qualifications) + list(answer.limitations), key=len, reverse=True):
        if segment:
            residual = residual.replace(segment, "", 1)
    for segment in (*answer.qualifications, *answer.limitations, residual):
        classify(segment)


def score(case, result, db, rows, *, early_session=False, schema_support=None):
    obs = observe(result)
    checks, counts = semantic_checks(case, obs)
    action, spec, answer, data = case["action"], case["expected"], result.answer, result.retrieval
    ref=case["reference"]
    failures, unsupported, review = [], [], []
    checks["invalid_plan"] = UNKNOWN if data is None else FAIL if data.status=="invalid_plan" else PASS
    if early_session:
        checks["invalid_plan"] = NA
        checks["retrieval_exact"] = (PASS if action in ("clarify", "clarify_role", "clarify_reference")
                                     and answer.status in ("clarification_required", "missing_constraints",
                                                           "missing_reference", "ambiguous_entity") else FAIL)
    elif data is None:
        checks["retrieval_exact"]=UNKNOWN
    elif ref is None:
        checks["retrieval_exact"]=same((data.status, result.execution.compiled is None),
                                       (spec["retrieval"],True))
        if action == "unsupported_schema" and result.execution.retrieval_ms is not None:
            checks["retrieval_exact"] = FAIL
    elif data.status != spec["retrieval"]:
        checks["retrieval_exact"]=FAIL
    elif action=="empty":
        checks["retrieval_exact"]=same((ref["paths"], rows, result.execution.compiled is not None,
                                       result.execution.retrieval_ms is not None, bool(actual_path_set(data)
                                       or data.nodes or data.relationships or data.aggregation)),
                                      ([], [], True, True, False))
    elif action=="count":
        checks["retrieval_exact"]=same(data.aggregation,{"count":ref["count"]}) if data.aggregation is not None else FAIL
    else:
        expected={(path_key(p["nodes"],p["relationships"]),p["uncertain"]) for p in ref["paths"]}
        def edge_key(e):
            return (e["id"],e["source"],e["type"],e["target"])
        expected_edges={edge_key(e) for row in rows for e in row["edges"]}
        actual_edges={edge_key(e) for e in data.relationships}
        actual_edges.update(edge_key(e) for p in data.uncertain_paths for e in p["relationships"])
        checks["retrieval_exact"]=same((actual_path_set(data),actual_edges),(expected,expected_edges))
    if action=="unsupported_schema" or (action=="empty" and schema_support is not None):
        if checks["retrieval_exact"]==PASS:
            checks["retrieval_exact"]=same(schema_support, action=="empty")
    if answer is None:
        checks["grounded_answer"]=checks["unsupported_claims"]=UNKNOWN
    else:
        if action in ("clarify","clarify_role","clarify_reference"):
            stopped = answer.status in ("missing_constraints","clarification_required","ambiguous_entity","ambiguous","missing_reference")
            ok = stopped and targeted(answer.text,spec["clarification_concepts"])
            generic = normalize(answer.text) in {
                normalize("Bạn có thể nêu rõ thực thể, quan hệ hoặc phạm vi cần tra cứu không?"),
                normalize("Bạn muốn hỏi về thực thể hoặc quan hệ nào? Vui lòng nêu tên cụ thể.")}
            if stopped and not ok and not generic:
                review.append("review clarification against the two specified meanings")
            checks["clarification"]=PASS if ok else UNKNOWN if review else FAIL
            ok = ok or bool(review)
        else:
            ok=answer.status==spec["answer"]
        if ref is None or action=="empty":
            if answer.claims or answer.citations:
                unsupported.append("factual claims on a non-factual outcome")
        elif action=="count":
            if answer.claims:
                want=ref["count"]
                if (len(answer.claims)!=1 or answer.claims[0].count!=want or
                        obs.get("count_target")!="distinct_endpoint" or answer.claims[0].count_unit!=result.plan.count_target
                        or answer.citations or not re.search(r"(?<!\d)"+str(want)+r"(?!\d)",answer.text)):
                    unsupported.append("unsupported count or unit")
                elif answer.text.strip()!=answer.claims[0].text.strip():
                    review.append("additional count explanation requires semantic review")
            else:
                ok=False
        elif result.evidence and answer.claims:
            def check(condition,message):
                if not condition:
                    failures.append(message)
                    if message in ("unexpected path","unbound citation","incorrect directed claim or citation",
                                   "wrong original source metadata","present-day validity overstated"):
                        unsupported.append(message)
            validate_paths(db,dict(intent=case["semantic"]["intent"],temporal=case["semantic"]["temporal"]["mode"]),result,rows,check)
            nodes={n["id"]:n for row in rows for n in row["nodes"]}
            edges={e["id"]:e for row in rows for e in row["edges"]}
            markers={c.reference.evidence_id:c.marker for c in answer.citations}
            for claim in answer.claims:
                edge=edges.get(claim.relationship_id)
                marker=markers.get(claim.evidence_id)
                if edge and marker:
                    clauses=readings(edge,nodes,marker,claim.temporal=="uncertain",
                                     claim.attribution=="unresolved_subject")
                    if claim.text not in clauses:
                        review.append("independent semantic review of alternative clause needed")
            norm=normalize(answer.text)
            if any(normalize(t) in norm for t in spec.get("forbid_terms",[])):
                unsupported.append("unsupported office specificity")
            if spec.get("scope_terms") and not any(normalize(t) in norm for t in spec["scope_terms"]):
                failures.append("missing evidence scope qualification")
        elif action=="verify_temporal_evidence" and not answer.claims and not answer.citations:
            ok = ok and bool(answer.qualifications or "chưa đủ" in answer.text.casefold())
        else:
            if answer.claims or answer.citations:
                unsupported.append("unverified claims without an evidence bundle")
            ok=False
        audit_prose(answer, case, unsupported, review)
        checks["unsupported_claims"]=FAIL if unsupported else UNKNOWN if review else PASS
        checks["grounded_answer"]=FAIL if not ok or not answer.text.strip() or failures or unsupported else UNKNOWN if review else PASS
    checks["end_to_end"]=FAIL if FAIL in checks.values() else UNKNOWN if UNKNOWN in checks.values() else PASS
    return dict(checks=checks,relations=counts,observed=obs,failures=failures,unsupported=unsupported,review=review,
                outcome=("success" if checks["end_to_end"]==PASS else "safe_refusal" if answer and
                         answer.status in ("clarification_required","missing_constraints","insufficient_evidence","unsupported_operation")
                         else "incorrect_or_incomplete"))

