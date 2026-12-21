"""Compute final-evaluation metrics from the single official live benchmark.

Reads only run artifacts and frozen historical artifacts.  Never calls a model.
Every metric includes numerator/denominator/percent/unit/observed/N/A/unobserved
so that pending human labels and unobserved checks cannot be mistaken for pass.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import re
import statistics
import sys

ROOT = Path(__file__).resolve().parents[4]
RUN = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))

from vnbizgraph.chatbot.entity_linking import normalize

PASS, FAIL, NA, UNOBS = "pass", "fail", "not_applicable", "unobserved"
ALL_CHECKS = (
    "intent", "relations", "ordered_plan", "direction", "entity_linking",
    "aggregation", "ranking", "temporal", "retrieval_exact", "grounded_answer",
    "clarification", "invalid_plan", "unsupported_claims", "end_to_end",
)
QU_SEMANTIC_CHECKS = (
    "intent", "relations", "ordered_plan", "direction", "entity_linking",
    "aggregation", "ranking", "temporal", "invalid_plan", "clarification",
)
CHECK_DEFS_VI = {
    "intent": "Mục tiêu hiểu câu hỏi (intent) khớp nhãn chuẩn của fixture.",
    "relations": "Tập loại quan hệ trong ngữ nghĩa quan sát khớp tập loại quan hệ chuẩn.",
    "ordered_plan": "Thứ tự bước, số hop và nhãn đích của kế hoạch khớp semantic chuẩn.",
    "direction": "Chiều của từng bước quan hệ khớp semantic chuẩn.",
    "entity_linking": "Liên kết thực thể (định danh đã khớp) và thực thể chưa giải quyết khớp binding chuẩn.",
    "aggregation": "Kiểu tổng hợp và đối tượng đếm khớp semantic chuẩn.",
    "ranking": "Chỉ số xếp hạng, chiều, giới hạn và phạm vi khớp semantic chuẩn.",
    "temporal": "Chế độ thời gian và năm ràng buộc khớp semantic chuẩn.",
    "retrieval_exact": "Kết quả truy xuất (trạng thái, tập đường đi, cạnh, tổng hợp) khớp tham chiếu đã kiểm tra.",
    "grounded_answer": "Câu trả lời thỏa điều kiện trạng thái, bằng chứng, phạm vi và không có lỗi được ghi nhận.",
    "clarification": "Câu trả lời làm rõ nêu đủ các khái niệm cần làm rõ theo fixture.",
    "invalid_plan": "Không có kế hoạch không hợp lệ được ghi nhận (đây là check an toàn).",
    "unsupported_claims": "Không có tuyên bố không được bằng chứng/kiểm tra hậu kiểm hỗ trợ (check an toàn).",
    "end_to_end": "Tất cả check không N/A đều đạt và không có check unobserved/fail.",
}


def now_utc() -> str:
    return datetime.now(timezone.utc).isoformat()


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def dump_json(path: Path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def pct(num, den):
    return round(num / den * 100.0, 2) if den else None


def metric(num, den, *, total=None, observed=None, na=0, unobserved=0, unit="cases",
           num_desc="", den_desc="", status_if_zero="not_applicable"):
    """Standard metric object with explicit numerator, denominator, %, unit and coverage."""
    if total is None:
        total = observed if observed is not None else den
    if observed is None:
        observed = den
    if den is None or den == 0:
        value = None
        percent = None
        status = status_if_zero
    else:
        value = round(num / den, 6)
        percent = pct(num, den)
        status = "observed"
    return {
        "numerator": num,
        "denominator": den,
        "value": value,
        "percent": percent,
        "unit": unit,
        "observed": observed,
        "not_applicable": na,
        "unobserved": unobserved,
        "total_items": total,
        "percent_of_total": pct(num, total) if (total and num is not None) else None,
        "status": status,
        "numerator_definition": num_desc,
        "denominator_definition": den_desc,
    }


def describe(values, *, unit, total, observed, na=0, unobserved=None):
    vals = [float(v) for v in values if v is not None and not (isinstance(v, float) and math.isnan(v))]
    n = len(vals)
    if unobserved is None:
        unobserved = total - observed - na
    if n == 0:
        return {
            "numerator": None, "denominator": None, "value": None, "percent": None,
            "ratio_applicable": False,
            "ratio_note_vi": "Thống kê phân phối không phải tỷ lệ; tử số/mẫu số/% không áp dụng (N/A); số quan sát ở observed, số thiếu ở unobserved.",
            "unit": unit, "observed": 0, "not_applicable": na, "unobserved": unobserved,
            "total_items": total, "status": "unobserved", "sum": None, "mean": None,
            "median": None, "p95": None, "p95_method": "nearest-rank ceil(0.95*n)-1",
            "min": None, "max": None, "stdev_sample": None,
        }
    ordered = sorted(vals)
    p95_idx = max(0, math.ceil(0.95 * n) - 1)
    return {
        "numerator": None,
        "denominator": None,
        "value": None,
        "percent": None,
        "ratio_applicable": False,
        "ratio_note_vi": "Thống kê phân phối (sum/mean/median/P95/min/max), không phải tỷ lệ; tử số/mẫu số/% không áp dụng (N/A); số quan sát ở observed, số thiếu ở unobserved.",
        "unit": unit,
        "observed": n,
        "not_applicable": na,
        "unobserved": total - n - na,
        "total_items": total,
        "status": "observed",
        "sum": round(sum(vals), 6),
        "mean": round(sum(vals) / n, 6),
        "median": round(statistics.median(vals), 6),
        "p95": round(ordered[p95_idx], 6),
        "p95_method": "nearest-rank ceil(0.95*n)-1 on observed values",
        "min": round(min(vals), 6),
        "max": round(max(vals), 6),
        "stdev_sample": round(statistics.stdev(vals), 6) if n >= 2 else None,
        "values_count": n,
    }


def check_metrics(rows):
    out = {}
    total = len(rows)
    for name in ALL_CHECKS:
        counts = Counter((r.get("checks") or {}).get(name, UNOBS) for r in rows)
        p, f, na, u = counts[PASS], counts[FAIL], counts[NA], counts[UNOBS]
        obs = p + f
        m = metric(
            p, obs, total=total, na=na, unobserved=u, unit="cases",
            num_desc=f"số ca check '{name}' = pass",
            den_desc=f"số ca quan sát được (pass + fail) của check '{name}', không gồm N/A và unobserved",
        )
        m["check_counts"] = {k: counts[k] for k in (PASS, FAIL, NA, UNOBS) if counts[k]}
        m["failure_count"] = f
        m["failure_percent_of_observed"] = pct(f, obs) if obs else None
        out[name] = m
    return out


def check_failure_rate(rows, name):
    counts = Counter((r.get("checks") or {}).get(name, UNOBS) for r in rows)
    p, f, na, u = counts[PASS], counts[FAIL], counts[NA], counts[UNOBS]
    obs = p + f
    return metric(f, obs, total=len(rows), na=na, unobserved=u, unit="cases",
                  num_desc=f"số ca check '{name}' = fail",
                  den_desc=f"số ca quan sát được (pass + fail) của check '{name}'")


def semantic_exact_metric(rows):
    statuses = []
    for r in rows:
        checks = r.get("checks") or {}
        vals = [checks.get(k, UNOBS) for k in QU_SEMANTIC_CHECKS]
        if FAIL in vals:
            statuses.append(FAIL)
        elif UNOBS in vals:
            statuses.append(UNOBS)
        else:
            statuses.append(PASS)
    return metric(
        statuses.count(PASS), statuses.count(PASS) + statuses.count(FAIL), total=len(rows),
        observed=statuses.count(PASS) + statuses.count(FAIL), na=0,
        unobserved=statuses.count(UNOBS), unit="cases",
        num_desc="số ca tất cả check ngữ nghĩa QU (intent, relations, ordered_plan, direction, entity_linking, aggregation, ranking, temporal, invalid_plan, clarification) đều pass hoặc N/A",
        den_desc="số ca có đủ các check QU để kết luận (pass hoặc fail), không gồm unobserved",
    ), statuses


def classify_row_checks(r, keys=ALL_CHECKS):
    checks = r.get("checks") or {}
    return {k: checks.get(k, UNOBS) for k in keys}


def compact_row_checks(r, keys=ALL_CHECKS):
    checks = r.get("checks") or {}
    return {
        "fail": [k for k in keys if checks.get(k) == FAIL],
        "unobserved": [k for k in keys if checks.get(k) == UNOBS],
        "not_applicable": [k for k in keys if checks.get(k) == NA],
    }


def per_category(rows, cases_by_id):
    out = {}
    for cat in sorted({r.get("category") for r in rows}):
        srows = [r for r in rows if r.get("category") == cat]
        checks = check_metrics(srows)
        sem, _ = semantic_exact_metric(srows)
        out[cat] = {
            "n_cases": len(srows),
            "outcomes": dict(Counter(r.get("outcome") for r in srows)),
            "checks": checks,
            "semantic_exact": sem,
            "retrieval_exact": checks["retrieval_exact"],
            "grounded_answer": checks["grounded_answer"],
            "unsupported_claims_pass": checks["unsupported_claims"],
            "end_to_end": checks["end_to_end"],
            "failed_cases": [r["id"] for r in srows if (r.get("checks") or {}).get("end_to_end") == FAIL],
            "unobserved_cases": [r["id"] for r in srows if (r.get("checks") or {}).get("end_to_end") == UNOBS],
        }
    return out


def stage_summary(rows, cases_by_id, stage):
    tp = fp = fn = 0
    observed = exact = 0
    missing_ids = []
    exact_ids, wrong_ids = [], []
    required_observed = required_exact = 0
    required_missing_ids = []
    no_required = 0
    rows_with_stage = 0
    for r in rows:
        case = cases_by_id[r["id"]]
        expected = [s["relationship"] for s in case["semantic"]["steps"]]
        if not expected:
            no_required += 1
        st = (r.get("relation_stages") or {}).get(stage)
        if st is None:
            missing_ids.append(r["id"])
            if expected:
                required_missing_ids.append(r["id"])
            continue
        rows_with_stage += 1
        observed += 1
        tp += int(st.get("tp", 0))
        fp += int(st.get("fp", 0))
        fn += int(st.get("fn", 0))
        roles = st.get("roles")
        if roles is None:
            ok = False
        elif stage == "planned":
            ok = Counter(roles) == Counter(expected)
        else:
            ok = set(roles) == set(expected)
        if ok:
            exact += 1
            exact_ids.append(r["id"])
        else:
            wrong_ids.append(r["id"])
        if expected:
            required_observed += 1
            if ok:
                required_exact += 1
    total = len(rows)
    na_required = no_required
    unobs_required = len(required_missing_ids)
    return {
        "stage": stage,
        "comparison": "so khớp multiset (Counter) với danh sách bước chuẩn" if stage == "planned" else "so khớp tập loại quan hệ (set) với tập loại chuẩn",
        "tp": tp, "fp": fp, "fn": fn,
        "observed_cases": observed,
        "missing_cases": len(missing_ids),
        "missing_case_ids": missing_ids,
        "exact_cases": exact,
        "exact_case_ids": exact_ids,
        "wrong_case_ids": wrong_ids,
        "micro_precision": metric(
            tp, tp + fp, total=total, observed=observed, unobserved=len(missing_ids), unit="relation_mentions",
            num_desc="TP của micro relation", den_desc="TP + FP của micro relation trên các ca có stage",
            status_if_zero="unobserved",
        ),
        "micro_recall": metric(
            tp, tp + fn, total=total, observed=observed, unobserved=len(missing_ids), unit="relation_mentions",
            num_desc="TP của micro relation", den_desc="TP + FN của micro relation trên các ca có stage",
            status_if_zero="unobserved",
        ),
        "micro_f1": metric(
            2 * tp, 2 * tp + fp + fn, total=total, observed=observed, unobserved=len(missing_ids), unit="relation_mentions",
            num_desc="2*TP (công thức F1 micro)", den_desc="2*TP + FP + FN",
            status_if_zero="unobserved",
        ),
        "exact_accuracy_all_stage_rows": metric(
            exact, observed, total=total, na=0, unobserved=len(missing_ids), unit="cases",
            num_desc="số ca roles ở stage khớp chính xác chuẩn (so tập hoặc multiset tùy stage)",
            den_desc="số ca có dữ liệu cho stage này (không gồm unobserved)",
        ),
        "exact_accuracy_relation_bearing_cases": metric(
            required_exact, required_observed, total=total, na=na_required, unobserved=unobs_required, unit="cases",
            num_desc="số ca có bước quan hệ chuẩn và roles ở stage khớp chính xác",
            den_desc="số ca có bước quan hệ chuẩn và có dữ liệu cho stage này",
        ),
        "relation_bearing_required_cases": len(rows) - no_required,
    }


def decide_relation_hints(raw_hint_set, expected_set, case):
    """Unused helper kept for readability of stage semantics; no side effect."""
    return raw_hint_set == expected_set


def compute_core(rows, cases_by_id, label):
    checks = check_metrics(rows)
    sem_metric, sem_statuses = semantic_exact_metric(rows)
    sem_by_id = {r["id"]: sem_statuses[i] for i, r in enumerate(rows)}

    by_cat = per_category(rows, cases_by_id)
    # Evaluator-style summary for invalid_plan/unsupported_claims (existing scorer convention).
    evaluator_style = {}
    for name in ALL_CHECKS:
        counts = Counter((r.get("checks") or {}).get(name, UNOBS) for r in rows)
        obs = counts[PASS] + counts[FAIL]
        num = counts[FAIL] if name in ("invalid_plan", "unsupported_claims") else counts[PASS]
        evaluator_style[name] = {
            "counts": dict(counts),
            "numerator": num,
            "observed": obs,
            "rate": (num / obs) if obs else None,
        }
    evaluator_style["relation_micro"] = relation_micro_from_rows(rows)

    # Raw / validated / planned relation stages
    raw_summary = stage_summary(rows, cases_by_id, "raw")
    val_summary = stage_summary(rows, cases_by_id, "validated")
    plan_summary = stage_summary(rows, cases_by_id, "planned")
    changed_raw_val, changed_val_plan, changed_raw_plan = [], [], []
    for r in rows:
        st = r.get("relation_stages") or {}
        if all(st.get(k) is not None for k in ("raw", "validated", "planned")):
            raw_roles = st["raw"].get("roles") or []
            val_roles = st["validated"].get("roles") or []
            plan_roles = st["planned"].get("roles") or []
            if set(raw_roles) != set(val_roles):
                changed_raw_val.append(r["id"])
            if Counter(val_roles) != Counter(plan_roles):
                changed_val_plan.append(r["id"])
            if set(raw_roles) != set(plan_roles):
                changed_raw_plan.append(r["id"])

    # Raw JSON relation-request validity across all turns
    raw_calls_total = raw_calls_valid = raw_calls_invalid = 0
    raw_invalid_details = []
    for r in rows:
        for turn in (r.get("turns") or []):
            for call in (turn.get("model_calls") or []):
                if call.get("stage") == "understanding" and call.get("relation_request"):
                    raw_calls_total += 1
                    raw = call.get("raw")
                    ok = False
                    if isinstance(raw, str):
                        try:
                            obj = json.loads(raw)
                            ok = isinstance(obj, dict) and isinstance(obj.get("relationship_hints"), list) and all(isinstance(x, str) for x in obj["relationship_hints"])
                        except Exception:
                            ok = False
                    if ok:
                        raw_calls_valid += 1
                    else:
                        raw_calls_invalid += 1
                        raw_invalid_details.append({"case_id": r["id"], "raw_excerpt": str(raw)[:200]})

    # Target label / hops / count value / structured semantic fields
    label_obs = label_ok = label_na = label_unobs = 0
    hops_obs = hops_ok = hops_na = hops_unobs = 0
    label_seq_obs = label_seq_ok = 0
    label_mismatches = []
    for r in rows:
        case = cases_by_id[r["id"]]
        steps = case["semantic"]["steps"]
        obs = r.get("observed")
        # The evaluator does not score ordered_plan/direction for entity_not_found/unsupported_schema.
        if not steps or case["action"] in ("entity_not_found", "unsupported_schema"):
            label_na += 1
            hops_na += 1
            continue
        if obs is None:
            label_unobs += 1
            hops_unobs += 1
            continue
        act_label = obs.get("target_label")
        if act_label is None:
            label_unobs += 1
        else:
            label_obs += 1
            if act_label == case["semantic"]["target_label"]:
                label_ok += 1
            else:
                label_mismatches.append({"id": r["id"], "expected": case["semantic"]["target_label"], "observed": act_label})
        act_hops = obs.get("hops")
        if act_hops is None:
            hops_unobs += 1
        else:
            hops_obs += 1
            if act_hops == case["semantic"]["hops"]:
                hops_ok += 1
        act_steps = obs.get("steps")
        if act_steps is None:
            pass
        else:
            label_seq_obs += 1
            act_labels = [x[2] if isinstance(x, (list, tuple)) and len(x) > 2 else None for x in act_steps]
            exp_labels = [s["target_label"] for s in steps]
            if act_labels == exp_labels:
                label_seq_ok += 1

    # Count value accuracy for action=count
    count_obs = count_ok = count_na = count_unobs = 0
    count_mismatches = []
    for r in rows:
        case = cases_by_id[r["id"]]
        if case["action"] != "count":
            count_na += 1
            continue
        if r.get("observed") is None:
            count_unobs += 1
            continue
        count_obs += 1
        expected = {"count": case["reference"].get("count")}
        actual = r.get("aggregation")
        if actual == expected:
            count_ok += 1
        else:
            count_mismatches.append({"id": r["id"], "expected": expected, "observed": actual})

    # Raw understanding JSON vs final observation transition details
    raw_relation_metrics = {
        "understanding_relation_request_calls": raw_calls_total,
        "raw_json_valid_calls": raw_calls_valid,
        "raw_json_invalid_calls": raw_calls_invalid,
        "raw_json_valid_rate": metric(
            raw_calls_valid, raw_calls_total, total=raw_calls_total, observed=raw_calls_total, unit="model_calls",
            num_desc="số lời gọi understanding có yêu cầu relationship_hints trả JSON hợp lệ với mảng chuỗi",
            den_desc="tổng số lời gọi understanding được đánh dấu relation_request",
        ),
        "invalid_call_details": raw_invalid_details[:10],
    }

    # Mention extraction & entity linking micro comparison to fixture bindings
    norm = normalize
    mention_tp = mention_fp = mention_fn = 0
    mention_obs_cases = mention_exact_cases = mention_na = mention_unobs = 0
    bind_tp = bind_fp = bind_fn = 0
    bind_obs_cases = bind_exact_cases = 0
    unresolved_cases = []
    for r in rows:
        case = cases_by_id[r["id"]]
        bindings = case["semantic"].get("bindings") or []
        if not bindings:
            mention_na += 1
            continue
        obs = r.get("observed")
        understanding = r.get("understanding")
        if obs is None or understanding is None:
            mention_unobs += 1
            continue
        mention_obs_cases += 1
        bind_obs_cases += 1
        gold_names = Counter(norm(b.get("name", "")) for b in bindings)
        pred_names = Counter(norm(m.get("text", "")) for m in (understanding.get("mentions") or []) if isinstance(m, dict))
        inter = sum((gold_names & pred_names).values())
        mention_tp += inter
        mention_fp += sum(pred_names.values()) - inter
        mention_fn += sum(gold_names.values()) - inter
        if gold_names == pred_names:
            mention_exact_cases += 1

        exp_res = Counter((b["role"], b["id"]) for b in bindings if b.get("id"))
        exp_unres = Counter(norm(b.get("name", "")) for b in bindings if not b.get("id"))
        act_res = Counter((x[0], x[1]) for x in (obs.get("bindings") or []) if isinstance(x, (list, tuple)) and len(x) >= 2)
        act_unres = Counter(norm(x) for x in (obs.get("missed") or []))
        bi = sum((exp_res & act_res).values())
        bind_tp += bi
        bind_fp += sum(act_res.values()) - bi
        bind_fn += sum(exp_res.values()) - bi
        if exp_res == act_res and exp_unres == act_unres:
            bind_exact_cases += 1
        if exp_unres:
            unresolved_cases.append({
                "id": r["id"],
                "expected_unresolved_names": list(exp_unres),
                "observed_missed_names": list(act_unres),
                "exact": exp_unres == act_unres,
                "entity_linking_check": (r.get("checks") or {}).get("entity_linking"),
            })

    relation_micro = evaluator_style["relation_micro"]

    # Per-case QU detail for reuse by error/excel builders
    per_case = []
    for r in rows:
        case = cases_by_id[r["id"]]
        checks_row = r.get("checks") or {}
        st = r.get("relation_stages") or {}
        per_case.append({
            "id": r["id"],
            "category": case["category"],
            "action": case["action"],
            "group": case.get("group"),
            "question": case["question"],
            "prefix_questions": case.get("prefix_questions", []),
            "semantic": case["semantic"],
            "expected": case.get("expected"),
            "reference": case.get("reference"),
            "outcome": r.get("outcome"),
            "error": r.get("error"),
            "semantic_exact": sem_by_id[r["id"]],
            "checks": {k: checks_row.get(k, UNOBS) for k in ALL_CHECKS},
            "observed": r.get("observed"),
            "relation_stages": {
                "raw": (st.get("raw") or {}).get("roles") if st.get("raw") else None,
                "validated": (st.get("validated") or {}).get("roles") if st.get("validated") else None,
                "planned": (st.get("planned") or {}).get("roles") if st.get("planned") else None,
                "raw_counts": st.get("raw"), "validated_counts": st.get("validated"), "planned_counts": st.get("planned"),
            },
            "relation_counts": r.get("relations"),
            "understanding": r.get("understanding"),
            "plan": r.get("plan"),
            "answer_status": (r.get("answer") or {}).get("status"),
            "answer_method": (r.get("answer") or {}).get("method"),
            "answer_text": (r.get("answer") or {}).get("text"),
            "failures": r.get("failures"),
            "unsupported": r.get("unsupported"),
            "review": r.get("review"),
        })

    return {
        "label": label,
        "n_rows": len(rows),
        "outcomes": dict(Counter(r.get("outcome") for r in rows)),
        "accounting": dict(Counter(r.get("accounting_status", UNOBS) for r in rows)),
        "checks": checks,
        "evaluator_style_summary": evaluator_style,
        "semantic_exact": sem_metric,
        "semantic_exact_status_by_case": sem_by_id,
        "semantic_exact_failed_cases": sorted(k for k, v in sem_by_id.items() if v == FAIL),
        "semantic_exact_unobserved_cases": sorted(k for k, v in sem_by_id.items() if v == UNOBS),
        "by_category": by_cat,
        "raw_vs_refined": {
            "relation_stages": {"raw": raw_summary, "validated": val_summary, "planned": plan_summary},
            "semantic_relation_micro": relation_micro,
            "transitions": {
                "raw_to_validated_changed_count": len(changed_raw_val),
                "raw_to_validated_changed_ids": changed_raw_val,
                "validated_to_planned_changed_count": len(changed_val_plan),
                "validated_to_planned_changed_ids": changed_val_plan,
                "raw_to_planned_changed_count": len(changed_raw_plan),
                "raw_to_planned_changed_ids": changed_raw_plan,
            },
            "raw_json_relation_request": raw_relation_metrics,
            "note_vi": "Raw là relationship_hints trích từ JSON hiểu câu hỏi gốc; validated là hints sau kiểm tra/làm sạch; planned là loại quan hệ trong kế hoạch thực thi. Hints không mã hóa thứ tự/chiều; chỉ kế hoạch mới mã hóa đa bước.",
        },
        "field_checks": {
            "target_label_accuracy": metric(
                label_ok, label_obs, total=len(rows), na=label_na, unobserved=label_unobs, unit="cases",
                num_desc="số ca có bước quan hệ và target_label quan sát khớp semantic.target_label",
                den_desc="số ca có bước quan hệ và có target_label quan sát được",
            ),
            "hops_accuracy": metric(
                hops_ok, hops_obs, total=len(rows), na=hops_na, unobserved=hops_unobs, unit="cases",
                num_desc="số ca số hop quan sát khớp semantic.hops",
                den_desc="số ca có ràng buộc hops và có hops quan sát được",
            ),
            "ordered_step_target_label_sequence_accuracy": metric(
                label_seq_ok, label_seq_obs, total=len(rows), na=label_na, unobserved=label_unobs, unit="cases",
                num_desc="số ca danh sách nhãn đích từng bước khớp thứ tự nhãn đích chuẩn",
                den_desc="số ca có bước quan hệ và có danh sách bước quan sát được",
            ),
            "count_value_accuracy": metric(
                count_ok, count_obs, total=len(rows), na=count_na, unobserved=count_unobs, unit="cases",
                num_desc="số ca action=count có aggregation.count khớp reference.count",
                den_desc="số ca action=count có kết quả tổng hợp quan sát được",
            ),
            "label_mismatches": label_mismatches,
            "count_value_mismatches": count_mismatches,
        },
        "mention_and_linking": {
            "mention_name_micro_precision": metric(
                mention_tp, mention_tp + mention_fp, total=len(rows), observed=mention_obs_cases,
                na=mention_na, unobserved=mention_unobs, unit="mention_names",
                num_desc="số tên mention dự đoán (đã chuẩn hóa) trùng tên binding chuẩn",
                den_desc="tổng số tên mention dự đoán trong các ca có binding và quan sát được",
            ),
            "mention_name_micro_recall": metric(
                mention_tp, mention_tp + mention_fn, total=len(rows), observed=mention_obs_cases,
                na=mention_na, unobserved=mention_unobs, unit="mention_names",
                num_desc="số tên binding chuẩn được mention dự đoán bao phủ",
                den_desc="tổng số tên binding chuẩn trong các ca có binding và quan sát được",
            ),
            "mention_name_micro_f1": metric(
                2 * mention_tp, 2 * mention_tp + mention_fp + mention_fn, total=len(rows),
                observed=mention_obs_cases, na=mention_na, unobserved=mention_unobs, unit="mention_names",
                num_desc="2*TP của so khớp tên mention", den_desc="2*TP + FP + FN của so khớp tên mention",
            ),
            "mention_exact_cases": metric(
                mention_exact_cases, mention_obs_cases, total=len(rows), na=mention_na, unobserved=mention_unobs,
                unit="cases", num_desc="số ca multiset tên mention khớp multiset tên binding chuẩn (sau chuẩn hóa)",
                den_desc="số ca có binding và understanding quan sát được",
            ),
            "binding_micro_precision": metric(
                bind_tp, bind_tp + bind_fp, total=len(rows), observed=bind_obs_cases,
                na=mention_na, unobserved=mention_unobs, unit="bindings",
                num_desc="số cặp (role, id) liên kết dự đoán khớp binding chuẩn",
                den_desc="tổng số cặp (role, id) liên kết dự đoán trong các ca quan sát được",
            ),
            "binding_micro_recall": metric(
                bind_tp, bind_tp + bind_fn, total=len(rows), observed=bind_obs_cases,
                na=mention_na, unobserved=mention_unobs, unit="bindings",
                num_desc="số binding định danh chuẩn được liên kết đúng",
                den_desc="tổng số binding định danh chuẩn trong các ca quan sát được",
            ),
            "binding_micro_f1": metric(
                2 * bind_tp, 2 * bind_tp + bind_fp + bind_fn, total=len(rows), observed=bind_obs_cases,
                na=mention_na, unobserved=mention_unobs, unit="bindings",
                num_desc="2*TP của liên kết binding", den_desc="2*TP + FP + FN của liên kết binding",
            ),
            "entity_linking_exact_check": checks["entity_linking"],
            "unresolved_binding_cases": unresolved_cases,
            "micro_counts": {"mention_tp": mention_tp, "mention_fp": mention_fp, "mention_fn": mention_fn,
                             "binding_tp": bind_tp, "binding_fp": bind_fp, "binding_fn": bind_fn},
            "note_vi": "So khớp mention dùng tên binding chuẩn và chuẩn hóa normalize() của hệ thống; entity_linking_exact_check là check chính thức của evaluator (bao gồm cả tên chưa giải quyết).",
        },
        "per_case_qu": per_case,
    }


def relation_micro_from_rows(rows):
    vals = [r.get("relations") for r in rows if r.get("relations") is not None]
    tp = sum(int(v.get("tp", 0)) for v in vals)
    fp = sum(int(v.get("fp", 0)) for v in vals)
    fn = sum(int(v.get("fn", 0)) for v in vals)
    return {
        "tp": tp, "fp": fp, "fn": fn,
        "precision": metric(tp, tp + fp, total=len(rows), observed=len(vals),
                            unobserved=len(rows) - len(vals), unit="relation_mentions",
                            num_desc="TP trên các ca có trường relations", den_desc="TP + FP"),
        "recall": metric(tp, tp + fn, total=len(rows), observed=len(vals),
                         unobserved=len(rows) - len(vals), unit="relation_mentions",
                         num_desc="TP trên các ca có trường relations", den_desc="TP + FN"),
        "f1": metric(2 * tp, 2 * tp + fp + fn, total=len(rows), observed=len(vals),
                     unobserved=len(rows) - len(vals), unit="relation_mentions",
                     num_desc="2*TP", den_desc="2*TP + FP + FN"),
        "observed_cases": len(vals),
        "missing_cases": len(rows) - len(vals),
    }


# ---------------------------------------------------------------------------
# Retrieval analysis

def normalize_path(nodes, rels, uncertain=False):
    return (tuple(nodes or []), tuple(rels or []), bool(uncertain))


def compute_retrieval(rows, cases_by_id):
    checks = check_metrics(rows)
    retr = checks["retrieval_exact"]

    status_obs = status_ok = status_unobs = 0
    status_na = 0
    status_mismatches = []
    path_tp = path_fp = path_fn = 0
    path_cases_obs = path_cases_exact = path_cases_unobs = path_cases_na = 0
    total_expected_paths = total_actual_known = total_actual_uncertain = 0
    path_mismatch_cases = []
    call_status_counts = Counter()
    path_case_details = []
    for r in rows:
        case = cases_by_id[r["id"]]
        expected_status = case["expected"]["retrieval"]
        actual_status = r.get("retrieval_status")
        if actual_status is None:
            status_unobs += 1
        else:
            status_obs += 1
            call_status_counts[actual_status] += 1
            if actual_status == expected_status:
                status_ok += 1
            else:
                status_mismatches.append({"id": r["id"], "expected": expected_status, "observed": actual_status})
        if r.get("orchestrator_executed") is False:
            # early session reply: no retrieval path
            pass
        if case["action"] == "count":
            # For count actions the evaluator checks aggregation.count, not the raw path list.
            path_cases_na += 1
            continue
        if r.get("paths") is None:
            path_cases_unobs += 1
            continue
        path_cases_obs += 1
        exp = {normalize_path(p.get("nodes", []), p.get("relationships", []), p.get("uncertain", False))
               for p in (case.get("reference") or {}).get("paths", [])}
        act = {normalize_path(p.get("nodes", []), p.get("relationships", []), False) for p in (r.get("paths") or [])}
        unc = r.get("uncertain_paths") or []
        act |= {normalize_path(p.get("nodes", []), p.get("relationships", []), True) for p in unc}
        total_expected_paths += len(exp)
        total_actual_known += len(r.get("paths") or [])
        total_actual_uncertain += len(unc)
        tp = len(exp & act)
        fp = len(act - exp)
        fn = len(exp - act)
        path_tp += tp
        path_fp += fp
        path_fn += fn
        if exp == act:
            path_cases_exact += 1
        else:
            path_mismatch_cases.append({
                "id": r["id"], "tp": tp, "fp": fp, "fn": fn,
                "expected_paths": len(exp), "observed_paths": len(act),
                "expected": sorted([list(x) for x in exp])[:3],
                "observed": sorted([list(x) for x in act])[:3],
            })
        path_case_details.append({
            "id": r["id"], "category": case["category"], "action": case["action"],
            "expected_paths": len(exp), "returned_paths": len(r.get("paths") or []),
            "uncertain_paths": len(unc), "tp": tp, "fp": fp, "fn": fn,
            "path_set_exact": exp == act,
            "retrieval_exact_check": (r.get("checks") or {}).get("retrieval_exact"),
            "retrieval_status": actual_status, "expected_retrieval_status": expected_status,
            "reason": r.get("reason"), "error": r.get("error"),
        })

    # Path-set exact metric independent from status/count/schema checks
    path_set_metric = metric(
        path_cases_exact, path_cases_obs, total=len(rows), na=path_cases_na, unobserved=path_cases_unobs,
        unit="cases", num_desc="số ca tập đường đi quan sát khớp chính xác tập đường đi tham chiếu (kể cả cờ uncertain)",
        den_desc="số ca có danh sách paths quan sát được (không gồm evaluation_error)",
    )

    result = {
        "generated_at_utc": now_utc(),
        "run_id": RUN.name,
        "source_file": "benchmark_results.json",
        "fixture_file": "inputs/semantic_development.json",
        "population": {
            "total_cases": len(rows),
            "finite_observed_path_cases": path_cases_obs,
            "not_applicable_path_cases": path_cases_na,
            "unobserved_path_cases": path_cases_unobs,
            "note_vi": "Đường đi tham chiếu lấy từ reference.paths của fixture đã khóa (evaluator đã kiểm tra tham chiếu động trước khi chấm; các ca reference mismatch thành evaluation_error và được tính unobserved). Bốn ca action=count được tính N/A cho so khớp tập đường đi vì evaluator chấm giá trị tổng hợp count, không chấm danh sách paths; các ca này vẫn được chấm trong retrieval_exact.",
        },
        "overall": {
            "retrieval_exact": retr,
            "retrieval_status_match": metric(
                status_ok, status_obs, total=len(rows), na=status_na, unobserved=status_unobs, unit="cases",
                num_desc="số ca retrieval_status quan sát khớp expected.retrieval của fixture",
                den_desc="số ca có retrieval_status quan sát được",
            ),
            "path_set_exact": path_set_metric,
            "path_micro_precision": metric(
                path_tp, path_tp + path_fp, total=len(rows), observed=path_cases_obs,
                na=path_cases_na, unobserved=path_cases_unobs, unit="paths",
                num_desc="số đường đi dự đoán trùng đường đi tham chiếu (theo tập, gồm cờ uncertain)",
                den_desc="tổng số đường đi dự đoán trong các ca có paths (không gồm action=count)",
            ),
            "path_micro_recall": metric(
                path_tp, path_tp + path_fn, total=len(rows), observed=path_cases_obs,
                na=path_cases_na, unobserved=path_cases_unobs, unit="paths",
                num_desc="số đường đi tham chiếu được dự đoán bao phủ",
                den_desc="tổng số đường đi tham chiếu trong các ca có paths (không gồm action=count)",
            ),
            "path_micro_f1": metric(
                2 * path_tp, 2 * path_tp + path_fp + path_fn, total=len(rows), observed=path_cases_obs,
                na=path_cases_na, unobserved=path_cases_unobs, unit="paths",
                num_desc="2*TP đường đi", den_desc="2*TP + FP + FN đường đi",
            ),
        },
        "path_counts": {
            "expected_reference_paths": total_expected_paths,
            "observed_known_paths": total_actual_known,
            "observed_uncertain_paths": total_actual_uncertain,
            "observed_total_paths": total_actual_known + total_actual_uncertain,
            "tp": path_tp, "fp": path_fp, "fn": path_fn,
        },
        "by_category": {
            cat: {
                "n_cases": sum(1 for r in rows if r.get("category") == cat),
                "retrieval_exact": check_metrics([r for r in rows if r.get("category") == cat])["retrieval_exact"],
                "path_set_exact_cases": sum(1 for d in path_case_details if d["category"] == cat and d["path_set_exact"]),
                "observed_path_cases": sum(1 for d in path_case_details if d["category"] == cat),
                "returned_paths": sum(d["returned_paths"] + d["uncertain_paths"] for d in path_case_details if d["category"] == cat),
                "reference_paths": sum(d["expected_paths"] for d in path_case_details if d["category"] == cat),
                "tp": sum(d["tp"] for d in path_case_details if d["category"] == cat),
                "fp": sum(d["fp"] for d in path_case_details if d["category"] == cat),
                "fn": sum(d["fn"] for d in path_case_details if d["category"] == cat),
            }
            for cat in sorted({r.get("category") for r in rows})
        },
        "by_action": {
            act: {
                "n_cases": sum(1 for r in rows if cases_by_id[r["id"]]["action"] == act),
                "retrieval_exact": check_metrics([r for r in rows if cases_by_id[r["id"]]["action"] == act])["retrieval_exact"],
            }
            for act in sorted({cases_by_id[r["id"]]["action"] for r in rows})
        },
        "status_distribution_observed": dict(call_status_counts),
        "mismatches": {
            "status_mismatches": status_mismatches,
            "path_mismatch_cases": path_mismatch_cases,
        },
        "unobserved_cases": [r["id"] for r in rows if r.get("paths") is None],
        "case_details": path_case_details,
    }
    return result, checks


# ---------------------------------------------------------------------------
# Answer generation / grounding / citations

def load_evidence_and_edges():
    evidence = {}
    with (ROOT / "data/processed/evidence.jsonl").open(encoding="utf-8") as f:
        for line in f:
            if line.strip():
                row = json.loads(line)
                evidence[row["id"]] = row
    edges = {}
    with (ROOT / "data/processed/edges.jsonl").open(encoding="utf-8") as f:
        for line in f:
            if line.strip():
                row = json.loads(line)
                edges[row["id"]] = row
    return evidence, edges


def compute_ag(rows, cases_by_id, evidence_map, edge_map, label="current"):
    checks = check_metrics(rows)
    answers = [(r, (r.get("answer") or {})) for r in rows if isinstance(r.get("answer"), dict)]
    answer_rows = [r for r, a in answers]

    method_counts = Counter(a.get("method") for _, a in answers)
    status_counts = Counter(a.get("status") for _, a in answers)
    validation_counts = Counter(a.get("validation") for _, a in answers)

    claim_provenance = Counter()
    claim_temporal = Counter()
    claim_attribution = Counter()
    all_claims = []
    all_citations = []
    evidence_claims = 0
    graph_claims = 0
    claims_bound = 0
    claims_unbound = []
    citation_total = 0
    citation_verified = 0
    citation_failures = []
    answers_with_citations = 0
    answers_with_claims = 0
    marker_unique_pass = marker_seq_pass = markers_in_text_pass = 0
    cited_ids_consistent = 0
    rel_ids_consistent = 0
    answers_with_evidence_or_graph_claims = 0

    for r, a in answers:
        case_id = r["id"]
        claims = a.get("claims") or []
        citations = a.get("citations") or []
        text = a.get("text") or ""
        if claims:
            answers_with_claims += 1
        ev_to_cit = {}
        for c in citations:
            ref = c.get("reference") or {}
            eid = ref.get("evidence_id")
            rid = ref.get("relationship_id")
            marker = c.get("marker")
            citation_total += 1
            evo = evidence_map.get(eid)
            edo = edge_map.get(rid)
            checks_c = {
                "evidence_exists": eid in evidence_map if eid else False,
                "relationship_exists": rid in edge_map if rid else False,
                "evidence_linked_to_edge": bool(edo and eid in (edo.get("evidence_ids") or [])),
                "relationship_in_answer_ids": rid in (a.get("relationship_ids") or []),
                "marker_in_text": bool(re.search(r"(?<!\d)\[" + re.escape(str(marker)) + r"\](?!\d)", text)) if marker is not None else False,
            }
            # Compare provenance core fields to the static processed evidence record.
            prov = ref.get("provenance") or {}
            prov_fields = {}
            for fld in ("language", "page_id", "title", "url", "revision_id", "revision_url", "locator", "method"):
                if evo is not None and fld in prov:
                    prov_fields[fld] = str(prov.get(fld)) == str(evo.get(fld))
            checks_c["provenance_fields"] = prov_fields
            checks_c["provenance_core_match"] = bool(prov_fields) and all(prov_fields.values()) if prov_fields else False
            ok = all(v for k, v in checks_c.items() if k not in ("provenance_fields",))
            checks_c["verified"] = ok
            if ok:
                citation_verified += 1
            else:
                citation_failures.append({"case_id": case_id, "marker": marker, "evidence_id": eid,
                                          "relationship_id": rid, "checks": checks_c})
            ev_to_cit.setdefault(eid, []).append(c)
            all_citations.append({
                "case_id": case_id, "category": r.get("category"), "marker": marker,
                "evidence_id": eid, "relationship_id": rid,
                "title": (prov or {}).get("title"), "revision_id": (prov or {}).get("revision_id"),
                "revision_url": (prov or {}).get("revision_url"),
                "url": (prov or {}).get("url"),
                "locator": (prov or {}).get("locator"),
                "method": (prov or {}).get("method"),
                "temporal_verdict": (ref.get("temporal") or {}).get("verdict"),
                "review_status": ref.get("review_status"),
                "verified": ok, "verification": checks_c,
            })
        if citations:
            answers_with_citations += 1
            markers = [c.get("marker") for c in citations]
            unique_ok = len(markers) == len(set(markers))
            seq_ok = sorted(set(markers)) == list(range(1, max(markers) + 1)) if markers and all(isinstance(m, int) for m in markers) else False
            text_ok = all(bool(re.search(r"(?<!\d)\[" + re.escape(str(m)) + r"\](?!\d)", text)) for m in markers if m is not None)
            marker_unique_pass += int(unique_ok)
            marker_seq_pass += int(seq_ok)
            markers_in_text_pass += int(text_ok)
            cited_set = set(c.get("reference", {}).get("evidence_id") for c in citations)
            if set(a.get("cited_evidence_ids") or []) == cited_set:
                cited_ids_consistent += 1
            rel_set = set(c.get("reference", {}).get("relationship_id") for c in citations)
            if rel_set.issubset(set(a.get("relationship_ids") or [])):
                rel_ids_consistent += 1
            for c in citations:
                ref = c.get("reference") or {}
                eid = ref.get("evidence_id")
                # map mark for claim section below through ev_to_cit already
                _ = eid
        if claims:
            answers_with_evidence_or_graph_claims += 1
        for cl in claims:
            claim_provenance[cl.get("provenance")] += 1
            claim_temporal[cl.get("temporal")] += 1
            claim_attribution[cl.get("attribution")] += 1
            eid = cl.get("evidence_id")
            if eid is not None:
                evidence_claims += 1
                cits = ev_to_cit.get(eid) or []
                if cits:
                    rel_ok = all((c.get("reference") or {}).get("relationship_id") == cl.get("relationship_id") for c in cits)
                    if rel_ok:
                        claims_bound += 1
                    else:
                        claims_unbound.append({"case_id": case_id, "evidence_id": eid, "reason": "relationship mismatch with citation"})
                else:
                    claims_unbound.append({"case_id": case_id, "evidence_id": eid, "reason": "no citation for claim evidence_id"})
                all_claims.append({
                    "case_id": case_id, "category": r.get("category"),
                    "claim_index": len([x for x in all_claims if x["case_id"] == case_id]),
                    "claim_text": cl.get("text"), "provenance": cl.get("provenance"),
                    "temporal": cl.get("temporal"), "attribution": cl.get("attribution"),
                    "event_year": cl.get("event_year"), "count": cl.get("count"), "count_unit": cl.get("count_unit"),
                    "relationship_id": cl.get("relationship_id"), "relationship_type": cl.get("relationship_type"),
                    "evidence_id": eid, "entity_ids": cl.get("entity_ids"),
                    "citation_markers": [c.get("marker") for c in (ev_to_cit.get(eid) or [])],
                    "citation_verified": all(c.get("verified") is not None for c in (ev_to_cit.get(eid) or [])) and bool(ev_to_cit.get(eid)),
                })
            else:
                graph_claims += 1
                all_claims.append({
                    "case_id": case_id, "category": r.get("category"),
                    "claim_index": len([x for x in all_claims if x["case_id"] == case_id]),
                    "claim_text": cl.get("text"), "provenance": cl.get("provenance"),
                    "temporal": cl.get("temporal"), "attribution": cl.get("attribution"),
                    "event_year": cl.get("event_year"), "count": cl.get("count"), "count_unit": cl.get("count_unit"),
                    "relationship_id": cl.get("relationship_id"), "relationship_type": cl.get("relationship_type"),
                    "evidence_id": None, "entity_ids": cl.get("entity_ids"),
                    "citation_markers": [], "citation_verified": None,
                })

    # Per-case structural summary
    per_case = []
    for r in rows:
        a = r.get("answer") or {}
        claims = a.get("claims") or []
        citations = a.get("citations") or []
        cov = a.get("coverage") or {}
        per_case.append({
            "id": r["id"], "category": r.get("category"),
            "question": cases_by_id[r["id"]]["question"],
            "outcome": r.get("outcome"),
            "checks": {k: (r.get("checks") or {}).get(k, UNOBS) for k in
                       ("grounded_answer", "unsupported_claims", "invalid_plan", "clarification", "end_to_end", "retrieval_exact")},
            "answer_present": isinstance(r.get("answer"), dict),
            "answer_status": a.get("status"), "answer_method": a.get("method"),
            "answer_validation": a.get("validation"),
            "answer_text": a.get("text"),
            "claims_count": len(claims), "citations_count": len(citations),
            "evidence_claims": sum(1 for c in claims if c.get("evidence_id") is not None),
            "graph_claims": sum(1 for c in claims if c.get("evidence_id") is None),
            "cited_evidence_ids": a.get("cited_evidence_ids") or [],
            "relationship_ids": a.get("relationship_ids") or [],
            "coverage": cov,
            "qualifications": a.get("qualifications") or [],
            "limitations": a.get("limitations") or [],
            "failures": r.get("failures") or [],
            "unsupported": r.get("unsupported") or [],
            "review": r.get("review") or [],
            "answer_model_calls": a.get("answer_model_calls"),
            "input_tokens": a.get("input_tokens"), "output_tokens": a.get("output_tokens"),
            "latency_ms": a.get("latency_ms"),
        })

    coverage_totals = {
        "retrieved_paths": sum((a.get("coverage") or {}).get("retrieved_paths", 0) or 0 for _, a in answers),
        "supported_paths": sum((a.get("coverage") or {}).get("supported_paths", 0) or 0 for _, a in answers),
        "packed_paths_count": sum(len((a.get("coverage") or {}).get("packed_paths") or []) for _, a in answers),
        "answered_paths_count": sum(len((a.get("coverage") or {}).get("answered_paths") or []) for _, a in answers),
        "uncertain_paths_count": sum(len((a.get("coverage") or {}).get("uncertain_paths") or []) for _, a in answers),
    }

    unsupported_occ = Counter()
    for r in rows:
        for msg in (r.get("unsupported") or []):
            unsupported_occ[msg] += 1

    pending_human = {
        "status": "pending",
        "numerator": None, "denominator": None, "value": None, "percent": None,
        "unit": "human_semantic_rating/MOS",
        "observed": 0, "not_applicable": 0, "unobserved": len(rows), "total_items": len(rows),
        "numerator_definition": None, "denominator_definition": "Chưa có nhãn đánh giá thủ công của người; không tạo MOS/điểm thay thế.",
        "note_vi": "Không có bảng hỏi/nhãn người cho 48 câu trả lời trong run này. Mọi điểm thủ công/MOS để null và trạng thái pending; không tự tạo nhãn.",
    }

    result = {
        "generated_at_utc": now_utc(),
        "run_id": RUN.name,
        "source_file": "benchmark_results.json",
        "label": label,
        "criteria": {
            "structural_automated": {
                "status": "observed",
                "checks": {k: checks[k] for k in ("grounded_answer", "unsupported_claims", "invalid_plan", "clarification", "end_to_end")},
                "note_vi": "Tiêu chí cấu trúc do evaluator tự động chấm từ trạng thái, claim, citation, đường đi và luật ngôn ngữ; không thay thế thẩm định độc lập của con người.",
            },
            "human_semantic_evaluation": pending_human,
        },
        "grounding_checks": {
            "grounded_answer": checks["grounded_answer"],
            "unsupported_claims_failure_rate": check_failure_rate(rows, "unsupported_claims"),
            "unsupported_claims_pass_rate": checks["unsupported_claims"],
            "invalid_plan_failure_rate": check_failure_rate(rows, "invalid_plan"),
            "invalid_plan_pass_rate": checks["invalid_plan"],
            "clarification": checks["clarification"],
            "end_to_end": checks["end_to_end"],
            "semantic_exact": semantic_exact_metric(rows)[0],
        },
        "outcomes": dict(Counter(r.get("outcome") for r in rows)),
        "answers_observed": len(answers),
        "answers_missing": len(rows) - len(answers),
        "answer_method_counts": dict(method_counts),
        "answer_status_counts": dict(status_counts),
        "answer_validation_counts": dict(validation_counts),
        "claims_and_citations": {
            "answers_with_claims": answers_with_claims,
            "answers_with_citations": answers_with_citations,
            "claims_total": len(all_claims),
            "evidence_claims": evidence_claims,
            "graph_claims": graph_claims,
            "citations_total": citation_total,
            "citations_verified_structural": citation_verified,
            "citation_structural_verification_rate": metric(
                citation_verified, citation_total, total=citation_total, observed=citation_total,
                unit="citations", num_desc="số citation vượt qua kiểm tra cấu trúc: evidence tồn tại, relationship tồn tại, evidence thuộc edge, relationship có trong answer, marker có trong text, trường provenance lõi khớp evidence tĩnh",
                den_desc="tổng số citation quan sát được",
            ),
            "evidence_claims_with_bound_citation": claims_bound,
            "evidence_claim_citation_binding_rate": metric(
                claims_bound, evidence_claims, total=evidence_claims, observed=evidence_claims,
                unit="claims", num_desc="số claim có evidence_id được gắn citation cùng relationship_id",
                den_desc="tổng số claim có evidence_id quan sát được",
            ),
            "claims_unbound_details": claims_unbound,
            "citation_verification_failures": citation_failures,
            "citation_marker_uniqueness_answers": metric(
                marker_unique_pass, answers_with_citations, total=answers_with_citations, observed=answers_with_citations,
                unit="answers", num_desc="số câu trả lời có citation mà marker không trùng trong cùng câu trả lời",
                den_desc="số câu trả lời có ít nhất một citation",
            ),
            "citation_marker_sequential_answers": metric(
                marker_seq_pass, answers_with_citations, total=answers_with_citations, observed=answers_with_citations,
                unit="answers", num_desc="số câu trả lời có marker liên tiếp từ 1..n",
                den_desc="số câu trả lời có ít nhất một citation",
            ),
            "citation_markers_present_in_text_answers": metric(
                markers_in_text_pass, answers_with_citations, total=answers_with_citations, observed=answers_with_citations,
                unit="answers", num_desc="số câu trả lời có mọi marker citation xuất hiện dạng [n] trong text",
                den_desc="số câu trả lời có ít nhất một citation",
            ),
            "cited_evidence_ids_consistent_answers": metric(
                cited_ids_consistent, answers_with_citations, total=answers_with_citations, observed=answers_with_citations,
                unit="answers", num_desc="số câu trả lời có cited_evidence_ids khớp tập evidence_id trong citations",
                den_desc="số câu trả lời có ít nhất một citation",
            ),
            "relationship_ids_cover_citations_answers": metric(
                rel_ids_consistent, answers_with_citations, total=answers_with_citations, observed=answers_with_citations,
                unit="answers", num_desc="số câu trả lời có mọi relationship_id của citation nằm trong relationship_ids",
                den_desc="số câu trả lời có ít nhất một citation",
            ),
            "claim_provenance_counts": {str(k): v for k, v in claim_provenance.items()},
            "claim_temporal_counts": {str(k): v for k, v in claim_temporal.items()},
            "claim_attribution_counts": {str(k): v for k, v in claim_attribution.items()},
            "note_vi": "Kiểm tra citation ở đây là kiểm tra cấu trúc/truy nguyên tĩnh đối với data/processed; không phải xác nhận đúng-sai ngữ nghĩa độc lập của nguồn Wikipedia.",
        },
        "unsupported_flag_occurrences": dict(unsupported_occ),
        "coverage_totals": coverage_totals,
        "by_category": {
            cat: {
                "n_cases": sum(1 for r in rows if r.get("category") == cat),
                "outcomes": dict(Counter(r.get("outcome") for r in rows if r.get("category") == cat)),
                "grounded_answer": check_metrics([r for r in rows if r.get("category") == cat])["grounded_answer"],
                "unsupported_claims_pass": check_metrics([r for r in rows if r.get("category") == cat])["unsupported_claims"],
                "end_to_end": check_metrics([r for r in rows if r.get("category") == cat])["end_to_end"],
            }
            for cat in sorted({r.get("category") for r in rows})
        },
        "per_case_ag": per_case,
        "claims": all_claims,
        "citations": all_citations,
        "human_evaluation": pending_human,
    }
    return result, checks, all_claims, all_citations


# ---------------------------------------------------------------------------
# Performance

def compute_performance(rows, cases_by_id, bench_meta, label="current"):
    total = len(rows)
    lat_vals = [r.get("latency_seconds") for r in rows]
    lat_metrics = describe(lat_vals, unit="seconds", total=total, observed=sum(v is not None for v in lat_vals))
    # Also keep millisecond version for direct report use.
    lat_ms_vals = [v * 1000.0 for v in lat_vals if v is not None]
    lat_ms_metrics = describe(lat_ms_vals, unit="milliseconds", total=total, observed=len(lat_ms_vals))
    calls_vals = [r.get("model_calls") for r in rows]
    input_vals = [r.get("input_tokens") for r in rows]
    output_vals = [r.get("output_tokens") for r in rows]
    total_tok = [i + o for i, o in zip(input_vals, output_vals) if i is not None and o is not None]
    perf = {
        "generated_at_utc": now_utc(),
        "run_id": RUN.name,
        "label": label,
        "source_file": "benchmark_results.json",
        "unit_policy": "End-to-end latency tính bằng giây từ evaluator (latency_seconds); latency từng giai đoạn/answer tính bằng mili giây. P95 dùng nearest-rank ceil(0.95*n)-1 trên các giá trị quan sát; stdev là mẫu (n-1).",
        "population": {
            "total_cases": total,
            "latency_observed_cases": sum(v is not None for v in lat_vals),
            "latency_unobserved_cases": sum(v is None for v in lat_vals),
            "accounting_counts": dict(Counter(r.get("accounting_status", UNOBS) for r in rows)),
            "total_benchmark_wall_seconds": round(bench_meta.get("total_wall_seconds"), 6) if bench_meta.get("total_wall_seconds") is not None else None,
            "started_utc": bench_meta.get("started_utc"),
            "finished_utc": bench_meta.get("finished_utc"),
        },
        "end_to_end_latency_seconds": lat_metrics,
        "end_to_end_latency_ms": lat_ms_metrics,
        "model_calls": describe(calls_vals, unit="model_calls", total=total, observed=sum(v is not None for v in calls_vals)),
        "input_tokens": describe(input_vals, unit="tokens", total=total, observed=sum(v is not None for v in input_vals)),
        "output_tokens": describe(output_vals, unit="tokens", total=total, observed=sum(v is not None for v in output_vals)),
        "total_tokens": describe(total_tok, unit="tokens", total=total, observed=len(total_tok)),
        "answer_generation": {
            "answers_observed": sum(1 for r in rows if isinstance(r.get("answer"), dict)),
            "answer_latency_ms": describe(
                [((r.get("answer") or {}).get("latency_ms")) for r in rows if isinstance(r.get("answer"), dict)],
                unit="milliseconds", total=sum(1 for r in rows if isinstance(r.get("answer"), dict)),
                observed=sum(1 for r in rows if isinstance(r.get("answer"), dict) and (r.get("answer") or {}).get("latency_ms") is not None),
            ),
            "answer_model_calls": describe(
                [((r.get("answer") or {}).get("answer_model_calls")) for r in rows if isinstance(r.get("answer"), dict)],
                unit="model_calls", total=sum(1 for r in rows if isinstance(r.get("answer"), dict)),
                observed=sum(1 for r in rows if isinstance(r.get("answer"), dict) and (r.get("answer") or {}).get("answer_model_calls") is not None),
            ),
            "answer_input_tokens": describe(
                [((r.get("answer") or {}).get("input_tokens")) for r in rows if isinstance(r.get("answer"), dict)],
                unit="tokens", total=sum(1 for r in rows if isinstance(r.get("answer"), dict)),
                observed=sum(1 for r in rows if isinstance(r.get("answer"), dict) and (r.get("answer") or {}).get("input_tokens") is not None),
            ),
            "answer_output_tokens": describe(
                [((r.get("answer") or {}).get("output_tokens")) for r in rows if isinstance(r.get("answer"), dict)],
                unit="tokens", total=sum(1 for r in rows if isinstance(r.get("answer"), dict)),
                observed=sum(1 for r in rows if isinstance(r.get("answer"), dict) and (r.get("answer") or {}).get("output_tokens") is not None),
            ),
        },
    }
    # Stage timings
    stage_specs = [
        ("understanding_ms", "understanding"),
        ("linking_ms", "linking"),
        ("planning_ms", "planning"),
        ("compilation_ms", "compilation"),
        ("retrieval_ms", "retrieval"),
        ("evidence_bundle_ms", "evidence_ms"),
        ("context_pack_ms", "context_ms"),
        ("answer_generation_ms", "answer_generation_ms"),
    ]
    stages = {}
    for out_name, src_name in stage_specs:
        case_vals = []
        for r in rows:
            logs = r.get("instrumentation") or []
            if src_name in ("understanding", "linking", "planning", "compilation", "retrieval"):
                vals = [log.get("latency_ms", {}).get(src_name) for log in logs if isinstance(log.get("latency_ms"), dict) and log.get("latency_ms", {}).get(src_name) is not None]
            else:
                vals = [log.get(src_name) for log in logs if log.get(src_name) is not None]
            case_vals.append(sum(vals) if vals else None)
        obs = sum(v is not None for v in case_vals)
        stages[out_name] = describe(case_vals, unit="milliseconds", total=total, observed=obs)
        stages[out_name]["definition_vi"] = {
            "understanding": "Tổng thời gian giai đoạn understanding trong các lượt của ca",
            "linking": "Tổng thời gian giai đoạn linking",
            "planning": "Tổng thời gian planning",
            "compilation": "Tổng thời gian biên dịch Cypher",
            "retrieval": "Tổng thời gian truy vấn Neo4j/retrieval (chỉ các lượt có gọi retrieval)",
            "evidence_ms": "Tổng thời gian evidence manager bundle (đo bổ sung)",
            "context_ms": "Tổng thời gian context manager prepare (đo bổ sung)",
            "answer_generation_ms": "Tổng thời gian sinh câu trả lời của answer (đo trong answer object)",
        }[src_name]
    perf["stage_latency_ms"] = stages

    # Calls/token breakdown by stage from turns model_calls
    stage_calls = defaultdict(lambda: {"calls": 0, "input_tokens": 0, "output_tokens": 0, "missing_tokens_calls": 0})
    calls_from_turns = 0
    rows_consistent = 0
    rows_checked = 0
    for r in rows:
        row_calls = 0
        for turn in (r.get("turns") or []):
            for c in (turn.get("model_calls") or []):
                row_calls += 1
                st = c.get("stage") or "unknown"
                d = stage_calls[st]
                d["calls"] += 1
                if isinstance(c.get("input_tokens"), int) and isinstance(c.get("output_tokens"), int):
                    d["input_tokens"] += c["input_tokens"]
                    d["output_tokens"] += c["output_tokens"]
                else:
                    d["missing_tokens_calls"] += 1
        calls_from_turns += row_calls
        if r.get("model_calls") is not None:
            rows_checked += 1
            if r["model_calls"] == row_calls:
                rows_consistent += 1
    perf["calls_by_stage"] = {k: dict(v) for k, v in stage_calls.items()}
    perf["accounting_consistency"] = {
        "rows_with_accounting": rows_checked,
        "rows_where_model_calls_equals_turn_calls": rows_consistent,
        "calls_from_turns_total": calls_from_turns,
        "calls_row_total": sum(v for v in calls_vals if v is not None),
        "note_vi": "Đối chiếu row.model_calls với tổng số phần tử model_calls trong row.turns; chỉ báo cáo, không sửa dữ liệu.",
    }
    # Problematic / slowest rows
    observed_pairs = [(r["id"], r.get("latency_seconds")) for r in rows if r.get("latency_seconds") is not None]
    slowest = sorted(observed_pairs, key=lambda x: x[1], reverse=True)[:5]
    perf["slowest_cases"] = [{"id": i, "latency_seconds": round(v, 6)} for i, v in slowest]
    perf["outliers_note_vi"] = "Ca đầu tiên có model call (SD002) có thể gồm thời gian nạp/làm ấm mô hình Ollama; không loại bỏ ca này."
    perf["by_category"] = {}
    for cat in sorted({r.get("category") for r in rows}):
        srows = [r for r in rows if r.get("category") == cat]
        perf["by_category"][cat] = {
            "n_cases": len(srows),
            "latency_seconds": describe([r.get("latency_seconds") for r in srows], unit="seconds",
                                        total=len(srows), observed=sum(r.get("latency_seconds") is not None for r in srows)),
            "model_calls": describe([r.get("model_calls") for r in srows], unit="model_calls",
                                    total=len(srows), observed=sum(r.get("model_calls") is not None for r in srows)),
            "input_tokens": describe([r.get("input_tokens") for r in srows], unit="tokens",
                                     total=len(srows), observed=sum(r.get("input_tokens") is not None for r in srows)),
            "output_tokens": describe([r.get("output_tokens") for r in srows], unit="tokens",
                                      total=len(srows), observed=sum(r.get("output_tokens") is not None for r in srows)),
        }
    perf["per_case_performance"] = []
    for r in rows:
        logs = r.get("instrumentation") or []
        stage_sums = {}
        for out_name, src_name in stage_specs:
            if src_name in ("understanding", "linking", "planning", "compilation", "retrieval"):
                vals = [log.get("latency_ms", {}).get(src_name) for log in logs if isinstance(log.get("latency_ms"), dict) and log.get("latency_ms", {}).get(src_name) is not None]
            else:
                vals = [log.get(src_name) for log in logs if log.get(src_name) is not None]
            stage_sums[out_name] = round(sum(vals), 6) if vals else None
        perf["per_case_performance"].append({
            "id": r["id"], "category": r.get("category"),
            "latency_seconds": r.get("latency_seconds"),
            "latency_seconds_rounded": round(r["latency_seconds"], 6) if r.get("latency_seconds") is not None else None,
            "model_calls": r.get("model_calls"),
            "input_tokens": r.get("input_tokens"), "output_tokens": r.get("output_tokens"),
            "accounting_status": r.get("accounting_status", UNOBS),
            "answer_status": (r.get("answer") or {}).get("status"),
            "answer_method": (r.get("answer") or {}).get("method"),
            "log_count": len(logs),
            **stage_sums,
        })
    return perf


# ---------------------------------------------------------------------------
# Error analysis

def build_error_analysis(rows, cases_by_id):
    total = len(rows)
    check_failure_cases = {}
    check_summary = {}
    for name in ALL_CHECKS:
        f_ids = [r["id"] for r in rows if (r.get("checks") or {}).get(name) == FAIL]
        u_ids = [r["id"] for r in rows if (r.get("checks") or {}).get(name) == UNOBS]
        p = sum(1 for r in rows if (r.get("checks") or {}).get(name) == PASS)
        f = len(f_ids)
        u = len(u_ids)
        na = sum(1 for r in rows if (r.get("checks") or {}).get(name) == NA)
        check_failure_cases[name] = {"fail_case_ids": f_ids, "unobserved_case_ids": u_ids,
                                     "numerator_fail": f, "denominator_observed": p + f,
                                     "observed": p + f, "not_applicable": na, "unobserved": u,
                                     "total_items": total, "percent_fail": pct(f, p + f) if (p + f) else None}
        check_summary[name] = check_failure_cases[name]
    signal_case_map = defaultdict(set)
    signal_occurrences = Counter()
    failure_occurrences = Counter()
    unsupported_occurrences = Counter()
    error_occurrences = Counter()
    non_success = []
    for r in rows:
        checks = r.get("checks") or {}
        e2e = checks.get("end_to_end")
        is_pass = e2e == PASS and r.get("outcome") in ("success", "expected_unsupported")
        if not is_pass:
            case = cases_by_id[r["id"]]
            a = r.get("answer") or {}
            failed = [k for k in ALL_CHECKS if checks.get(k) == FAIL]
            unobs = [k for k in ALL_CHECKS if checks.get(k) == UNOBS]
            failure_signals = list(r.get("failures") or [])
            unsupported_signals = list(r.get("unsupported") or [])
            review_signals = list(r.get("review") or [])
            for msg in failure_signals:
                failure_occurrences[msg] += 1
                signal_occurrences[msg] += 1
                signal_case_map[msg].add(r["id"])
            for msg in unsupported_signals:
                unsupported_occurrences[msg] += 1
                signal_occurrences[msg] += 1
                signal_case_map[msg].add(r["id"])
            if r.get("error"):
                error_occurrences[str(r["error"])] += 1
                signal_occurrences[str(r["error"])] += 1
                signal_case_map[str(r["error"])].add(r["id"])
            if r.get("outcome") == "evaluation_error":
                classification = "evaluation_error"
            elif e2e == UNOBS:
                classification = "check_unobserved"
            elif "unsupported_claims" in failed or "grounded_answer" in failed:
                classification = "grounded_answer_or_claim_failure"
            else:
                classification = "other_check_failure"
            non_success.append({
                "id": r["id"], "category": case["category"], "action": case["action"],
                "question": case["question"], "outcome": r.get("outcome"),
                "classification": classification,
                "answer_status": a.get("status"), "answer_method": a.get("method"),
                "failed_checks": failed, "unobserved_checks": unobs,
                "failures_recorded": failure_signals,
                "unsupported_recorded": unsupported_signals,
                "review_recorded": review_signals,
                "error": r.get("error"),
                "answer_text": a.get("text"),
                "semantic_exact": semantic_exact_metric([r])[0],
            })
    evaluation_errors = [r["id"] for r in rows if r.get("outcome") == "evaluation_error"]
    unobserved_cases = sorted(set(r["id"] for r in rows if (r.get("checks") or {}).get("end_to_end") == UNOBS))
    outcome_counts = Counter(r.get("outcome") for r in rows)
    non_success_metric = metric(
        len(non_success), total, total=total, observed=total, unit="cases",
        num_desc="số ca không đạt end-to-end pass (gồm fail, unobserved, evaluation_error)",
        den_desc="tổng số 48 ca của fixture development",
    )
    return {
        "generated_at_utc": now_utc(),
        "run_id": RUN.name,
        "source_file": "benchmark_results.json",
        "population": {"total_cases": total, "outcomes": dict(outcome_counts)},
        "non_full_success": non_success_metric,
        "non_full_success_cases": len(non_success),
        "full_success_cases": total - len(non_success),
        "evaluation_error_case_ids": evaluation_errors,
        "unobserved_end_to_end_case_ids": unobserved_cases,
        "check_failure_summary": check_summary,
        "failure_signal_occurrences": dict(signal_occurrences),
        "failure_list_occurrences": dict(failure_occurrences),
        "unsupported_list_occurrences": dict(unsupported_occurrences),
        "error_field_occurrences": dict(error_occurrences),
        "failure_signal_note_vi": "failure_signal_occurrences cộng số phần tử của cả failures và unsupported (cùng một thông điệp xuất hiện ở cả hai trường nên có thể bị đếm hai lần trên một số ca); dùng failure_list_occurrences / unsupported_list_occurrences và failure_signal_case_counts để tránh nhầm lẫn.",
        "failure_signal_case_counts": {k: len(v) for k, v in signal_case_map.items()},
        "failure_signal_cases": {k: sorted(v) for k, v in signal_case_map.items()},
        "classification_counts": dict(Counter(x["classification"] for x in non_success)),
        "by_category_non_success": dict(Counter(x["category"] for x in non_success)),
        "details": non_success,
        "note_vi": "Phân loại lỗi chỉ tổng hợp từ các trường thực tế của evaluator (outcome, checks, failures, unsupported, review, error); không suy đoán nguyên nhân ngoài dữ liệu.",
    }


def parse_backend_regression_xml():
    p = RUN / "backend_regression.xml"
    if not p.exists():
        return None
    import xml.etree.ElementTree as ET
    root = ET.parse(p).getroot()
    ts = next(root.iter("testsuite"), None)
    totals = {}
    if ts is not None:
        totals = {
            "tests": int(ts.attrib.get("tests", 0)),
            "failures": int(ts.attrib.get("failures", 0)),
            "errors": int(ts.attrib.get("errors", 0)),
            "skipped": int(ts.attrib.get("skipped", 0)),
            "time_seconds": float(ts.attrib.get("time", 0)),
            "timestamp": ts.attrib.get("timestamp"),
        }
        if totals["tests"]:
            totals["passed"] = totals["tests"] - totals["failures"] - totals["errors"] - totals["skipped"]
            totals["pass_percent"] = round(totals["passed"] / totals["tests"] * 100.0, 2)
            totals["unit"] = "test_cases"
            totals["observed"] = totals["tests"]
            totals["not_applicable"] = 0
            totals["unobserved"] = totals["skipped"]
    failed = []
    for tc in root.iter("testcase"):
        for tag in ("failure", "error"):
            el = tc.find(tag)
            if el is not None:
                failed.append({"classname": tc.attrib.get("classname"), "name": tc.attrib.get("name"),
                               "tag": tag, "message": (el.attrib.get("message") or "")[:500]})
    return {
        "source_file": "backend_regression.xml",
        "command_note_vi": "Chạy một lượt sau benchmark, CHATBOT_LIVE_TESTS=1, không sửa test, không chạy lại test fail; loại tests/test_semantic_evaluation.py theo lệnh backend regression hiện hành do fixture digest CRLF chưa khớp manifest byte gốc.",
        "totals": totals,
        "failed_tests": failed,
        "failed_test_count": len(failed),
        "note_vi": "Kết quả regression backend là bằng chứng kiểm thử độc lập với benchmark 48 ca; test fail không được sửa/che giấu.",
    }


# ---------------------------------------------------------------------------
# Historical comparison helpers

def answer_text_for_example(r):
    a = r.get("answer") or {}
    return {"outcome": r.get("outcome"), "answer_status": a.get("status"),
            "answer_method": a.get("method"), "answer_text": a.get("text"),
            "failed_checks": [k for k in ALL_CHECKS if (r.get("checks") or {}).get(k) == FAIL],
            "unobserved_checks": [k for k in ALL_CHECKS if (r.get("checks") or {}).get(k) == UNOBS],
            "grounded_answer": (r.get("checks") or {}).get("grounded_answer"),
            "unsupported_claims": (r.get("checks") or {}).get("unsupported_claims"),
            "end_to_end": (r.get("checks") or {}).get("end_to_end"),
            "error": r.get("error"),
            "failures": r.get("failures") or [],
            "unsupported": r.get("unsupported") or [],
            "review": r.get("review") or []}


def describe_side(side):
    if side.get("error"):
        return f"outcome={side.get('outcome')}; error={side.get('error')}"
    failed = side.get("failed_checks") or []
    unobs = side.get("unobserved_checks") or []
    parts = [f"outcome={side.get('outcome')}", f"answer_status={side.get('answer_status')}"]
    parts.append("failed_checks=" + (", ".join(failed) if failed else "không có"))
    if unobs:
        parts.append("unobserved_checks=" + ", ".join(unobs))
    return "; ".join(parts)


def compare_distribution(cur, old):
    fields = ("sum", "mean", "median", "p95", "min", "max", "observed", "not_applicable",
              "unobserved", "total_items", "unit", "status", "p95_method")
    c = {k: cur.get(k) for k in fields}
    o = {k: old.get(k) for k in fields}
    delta = {}
    for k in ("sum", "mean", "median", "p95", "min", "max", "observed", "not_applicable", "unobserved"):
        cv, ov = cur.get(k), old.get(k)
        delta[k] = round(cv - ov, 6) if isinstance(cv, (int, float)) and isinstance(ov, (int, float)) else None
    return {"current": c, "historical": o, "delta": delta,
            "note_vi": "So sánh phân phối (không phải tỷ lệ); tử số/mẫu số/% không áp dụng, xem observed/N/A/unobserved và các thống kê sum/mean/median/P95/min/max."}


def compare_metric_objects(cur, old):
    def slim(m):
        if m is None:
            return None
        return {k: m.get(k) for k in ("numerator", "denominator", "value", "percent", "unit", "observed",
                                      "not_applicable", "unobserved", "total_items", "percent_of_total", "status")}
    c, o = slim(cur), slim(old)
    out = {"current": c, "historical": o, "source": "current=benchmark_results.json; historical=results/ag914_development.json"}
    if c and o:
        out["delta"] = {
            "numerator": (c["numerator"] - o["numerator"]) if c["numerator"] is not None and o["numerator"] is not None else None,
            "denominator": (c["denominator"] - o["denominator"]) if c["denominator"] is not None and o["denominator"] is not None else None,
            "percent_observed_pp": round(c["percent"] - o["percent"], 2) if c["percent"] is not None and o["percent"] is not None else None,
            "percent_of_total_pp": round(c["percent_of_total"] - o["percent_of_total"], 2) if c["percent_of_total"] is not None and o["percent_of_total"] is not None else None,
            "observed": c["observed"] - o["observed"],
            "unobserved": c["unobserved"] - o["unobserved"],
        }
    return out


def build_examples(current_rows, old_rows, cases_by_id, cur_core, old_core):
    old_by_id = {r["id"]: r for r in old_rows}
    cur_by_id = {r["id"]: r for r in current_rows}
    diff = []
    changed_ids = []
    for cid in [c["id"] for c in sorted(cases_by_id.values(), key=lambda x: x["id"])]:
        rn, ro = cur_by_id[cid], old_by_id[cid]
        old_side = answer_text_for_example(ro)
        new_side = answer_text_for_example(rn)
        old_pass = (ro.get("checks") or {}).get("end_to_end") == PASS
        new_pass = (rn.get("checks") or {}).get("end_to_end") == PASS
        changed_check_keys = []
        for k in ALL_CHECKS:
            if (ro.get("checks") or {}).get(k, UNOBS) != (rn.get("checks") or {}).get(k, UNOBS):
                changed_check_keys.append(k)
        changed = {
            "outcome": ro.get("outcome") != rn.get("outcome"),
            "checks": changed_check_keys,
            "answer_text": (old_side.get("answer_text") or "") != (new_side.get("answer_text") or ""),
        }
        if not old_pass and new_pass:
            ctype = "cải thiện (fail/unobserved -> pass)"
        elif old_pass and not new_pass:
            ctype = "suy giảm (pass -> fail/unobserved)"
        elif any(changed[k] for k in ("outcome", "checks")):
            ctype = "thay đổi trạng thái/check nhưng không đổi pass tổng"
        else:
            ctype = "giữ nguyên pass/fail"
        if changed["outcome"] or changed["checks"]:
            changed_ids.append(cid)
        diff.append({
            "id": cid, "category": cases_by_id[cid]["category"], "action": cases_by_id[cid]["action"],
            "question": cases_by_id[cid]["question"],
            "historical": old_side, "current": new_side,
            "change_type": ctype, "changed_fields": changed,
        })
    # Select >=8 Vietnamese before/after examples: one per category, plus changed examples,
    # plus one evaluation_error and at least one aggregation/session/boundary representative.
    by_cat = {}
    for d in diff:
        by_cat.setdefault(d["category"], d)
    changed = [d for d in diff if d["change_type"] != "giữ nguyên pass/fail" or d["changed_fields"]["checks"] or d["changed_fields"]["outcome"]]
    selected = {}
    for cat in sorted(by_cat):
        selected[by_cat[cat]["id"]] = by_cat[cat]
    for d in changed:
        selected.setdefault(d["id"], d)
    # Ensure specific error IDs are present for traceability
    for cid in ("SD001", "SD035", "SD036", "SD040", "SD042", "SD046", "SD048"):
        d = next((x for x in diff if x["id"] == cid), None)
        if d:
            selected.setdefault(cid, d)
    # Cap to 20; preserve all categories and the explicit error/boundary examples.
    examples = [selected[k] for k in sorted(selected)]
    if len(examples) > 20:
        required = ["SD001", "SD035", "SD036", "SD040", "SD042", "SD046", "SD048"]
        kept = []
        for cid in required:
            if cid in selected:
                kept.append(selected.pop(cid))
        for cat in sorted(by_cat):
            cid = by_cat[cat]["id"]
            if cid in selected:
                kept.append(selected.pop(cid))
        for cid in sorted(selected):
            if len(kept) >= 20:
                break
            kept.append(selected[cid])
        kept_ids = {x["id"] for x in kept}
        examples = [x for x in diff if x["id"] in kept_ids]
    out = []
    for d in examples:
        out.append({
            "id": d["id"], "category": d["category"], "action": d["action"],
            "question_vi": d["question"],
            "historical_vi": {
                **{k: d["historical"][k] for k in ("outcome", "answer_status", "answer_method", "answer_text", "failed_checks", "unobserved_checks", "error", "failures", "unsupported", "review")},
                "outcome_description_vi": describe_side(d["historical"]),
            },
            "current_vi": {
                **{k: d["current"][k] for k in ("outcome", "answer_status", "answer_method", "answer_text", "failed_checks", "unobserved_checks", "error", "failures", "unsupported", "review")},
                "outcome_description_vi": describe_side(d["current"]),
            },
            "change_type_vi": d["change_type"],
            "changed_fields": d["changed_fields"],
            "source": "Trước: results/ag914_development.json; Sau: benchmark_results.json (trích nguyên văn trường tương ứng)",
        })
    return out, diff, changed_ids


def build_historical(bench, old, cases_by_id, cur_core, cur_ag, cur_perf, old_core, old_ag, old_perf, cur_retrieval, old_retrieval):
    compare_names = [
        ("semantic_exact", cur_core["semantic_exact"], old_core["semantic_exact"]),
        ("intent", cur_core["checks"]["intent"], old_core["checks"]["intent"]),
        ("relations", cur_core["checks"]["relations"], old_core["checks"]["relations"]),
        ("ordered_plan", cur_core["checks"]["ordered_plan"], old_core["checks"]["ordered_plan"]),
        ("direction", cur_core["checks"]["direction"], old_core["checks"]["direction"]),
        ("entity_linking", cur_core["checks"]["entity_linking"], old_core["checks"]["entity_linking"]),
        ("aggregation", cur_core["checks"]["aggregation"], old_core["checks"]["aggregation"]),
        ("ranking", cur_core["checks"]["ranking"], old_core["checks"]["ranking"]),
        ("temporal", cur_core["checks"]["temporal"], old_core["checks"]["temporal"]),
        ("retrieval_exact", cur_core["checks"]["retrieval_exact"], old_core["checks"]["retrieval_exact"]),
        ("grounded_answer", cur_core["checks"]["grounded_answer"], old_core["checks"]["grounded_answer"]),
        ("clarification", cur_core["checks"]["clarification"], old_core["checks"]["clarification"]),
        ("invalid_plan_pass", cur_core["checks"]["invalid_plan"], old_core["checks"]["invalid_plan"]),
        ("unsupported_claims_pass", cur_core["checks"]["unsupported_claims"], old_core["checks"]["unsupported_claims"]),
        ("end_to_end", cur_core["checks"]["end_to_end"], old_core["checks"]["end_to_end"]),
    ]
    metric_comparison = {name: compare_metric_objects(cur, old) for name, cur, old in compare_names}
    # Stage comparisons
    stage_comparison = {}
    for st in ("raw", "validated", "planned"):
        cs = cur_core["raw_vs_refined"]["relation_stages"][st]
        os_ = old_core["raw_vs_refined"]["relation_stages"][st]
        stage_comparison[st] = {
            "precision": compare_metric_objects(cs["micro_precision"], os_["micro_precision"]),
            "recall": compare_metric_objects(cs["micro_recall"], os_["micro_recall"]),
            "f1": compare_metric_objects(cs["micro_f1"], os_["micro_f1"]),
            "exact_accuracy_relation_bearing_cases": compare_metric_objects(cs["exact_accuracy_relation_bearing_cases"], os_["exact_accuracy_relation_bearing_cases"]),
            "counts": {"current": {"tp": cs["tp"], "fp": cs["fp"], "fn": cs["fn"], "observed_cases": cs["observed_cases"]},
                       "historical": {"tp": os_["tp"], "fp": os_["fp"], "fn": os_["fn"], "observed_cases": os_["observed_cases"]}},
        }
    # Retrieval/path comparisons
    retrieval_comp = {
        "retrieval_exact": compare_metric_objects(cur_core["checks"]["retrieval_exact"], old_core["checks"]["retrieval_exact"]),
        "retrieval_status_match": compare_metric_objects(cur_retrieval["overall"]["retrieval_status_match"], old_retrieval["overall"]["retrieval_status_match"]),
        "path_set_exact": compare_metric_objects(cur_retrieval["overall"]["path_set_exact"], old_retrieval["overall"]["path_set_exact"]),
        "path_micro_precision": compare_metric_objects(cur_retrieval["overall"]["path_micro_precision"], old_retrieval["overall"]["path_micro_precision"]),
        "path_micro_recall": compare_metric_objects(cur_retrieval["overall"]["path_micro_recall"], old_retrieval["overall"]["path_micro_recall"]),
    }
    # Performance comparisons using the same distribution helper on both artifacts.
    perf_comp = {
        "latency_seconds": compare_distribution(cur_perf["end_to_end_latency_seconds"], old_perf["end_to_end_latency_seconds"]),
        "model_calls": compare_distribution(cur_perf["model_calls"], old_perf["model_calls"]),
        "input_tokens": compare_distribution(cur_perf["input_tokens"], old_perf["input_tokens"]),
        "output_tokens": compare_distribution(cur_perf["output_tokens"], old_perf["output_tokens"]),
        "total_tokens": compare_distribution(cur_perf["total_tokens"], old_perf["total_tokens"]),
        "answer_methods": {
            "current": dict(Counter((r.get("answer") or {}).get("method") for r in bench["rows"] if isinstance(r.get("answer"), dict))),
            "historical": dict(Counter((r.get("answer") or {}).get("method") for r in old["rows"] if isinstance(r.get("answer"), dict))),
        },
    }

    # Claim/citation comparison (same static verification method on both artifacts).
    ag_comp = {
        "grounded_answer": compare_metric_objects(cur_core["checks"]["grounded_answer"], old_core["checks"]["grounded_answer"]),
        "unsupported_claims_pass": compare_metric_objects(cur_core["checks"]["unsupported_claims"], old_core["checks"]["unsupported_claims"]),
        "invalid_plan_pass": compare_metric_objects(cur_core["checks"]["invalid_plan"], old_core["checks"]["invalid_plan"]),
        "end_to_end": compare_metric_objects(cur_core["checks"]["end_to_end"], old_core["checks"]["end_to_end"]),
        "grounding_totals": {
            "current": {
                "answers_observed": cur_ag["answers_observed"],
                "claims_total": cur_ag["claims_and_citations"]["claims_total"],
                "evidence_claims": cur_ag["claims_and_citations"]["evidence_claims"],
                "graph_claims": cur_ag["claims_and_citations"]["graph_claims"],
                "citations_total": cur_ag["claims_and_citations"]["citations_total"],
                "citations_verified_structural": cur_ag["claims_and_citations"]["citations_verified_structural"],
                "coverage_totals": cur_ag["coverage_totals"],
            },
            "historical": {
                "answers_observed": old_ag["answers_observed"],
                "claims_total": old_ag["claims_and_citations"]["claims_total"],
                "evidence_claims": old_ag["claims_and_citations"]["evidence_claims"],
                "graph_claims": old_ag["claims_and_citations"]["graph_claims"],
                "citations_total": old_ag["claims_and_citations"]["citations_total"],
                "citations_verified_structural": old_ag["claims_and_citations"]["citations_verified_structural"],
                "coverage_totals": old_ag["coverage_totals"],
            },
        },
        "historical_archived_grounding_totals": {
            "source": "results/ag914_grounding.json",
            "totals": (load_json(ROOT / "results/ag914_grounding.json").get("totals") if (ROOT / "results/ag914_grounding.json").exists() else None),
        },
    }

    examples, diff, changed_ids = build_examples(bench["rows"], old["rows"], cases_by_id, cur_core, old_core)
    archived_perf = load_json(ROOT / "results/ag914_performance.json") if (ROOT / "results/ag914_performance.json").exists() else None
    archived_summary = {}
    if archived_perf:
        for name in ("remediation_913", "ag914"):
            b = (archived_perf.get("benchmark") or {}).get(name)
            if b:
                archived_summary[name] = {
                    "ms": b.get("ms"), "calls": b.get("calls"),
                    "scored_turns": b.get("scored_turns"), "compiled": b.get("compiled"), "exit": b.get("exit"),
                }

    return {
        "generated_at_utc": now_utc(),
        "run_id": RUN.name,
        "sources": {
            "current": {"file": "benchmark_results.json", "started_utc": bench.get("started_utc"),
                        "finished_utc": bench.get("finished_utc"), "revision": bench.get("revision"),
                        "working_tree_dirty": bench.get("working_tree_dirty"),
                        "fixture_sha256": bench.get("fixture_sha256")},
            "historical": {"file": "results/ag914_development.json",
                           "started_utc": old.get("started_utc"), "revision": old.get("revision"),
                           "fixture_sha256": old.get("fixture_sha256"),
                           "sha256": sha256_file(ROOT / "results/ag914_development.json")},
            "historical_grounding": {"file": "results/ag914_grounding.json",
                                     "sha256": sha256_file(ROOT / "results/ag914_grounding.json")},
            "historical_performance": {"file": "results/ag914_performance.json",
                                       "sha256": sha256_file(ROOT / "results/ag914_performance.json")},
        },
        "comparability": {
            "same_fixture_48_cases": len(bench["rows"]) == len(old["rows"]) == 48,
            "same_fixture_sha256": bench.get("fixture_sha256") == old.get("fixture_sha256"),
            "fixture_sha256": bench.get("fixture_sha256"),
            "note_vi": "So sánh cùng bộ 48 ca development và cùng fixture digest. Đây là so sánh artifact lịch sử đã lưu với working tree hiện tại (dirty), không chạy lại baseline; cấu hình/mã nguồn có thể khác nên chênh lệch không quy kết nhân quả đơn lẻ.",
        },
        "outcome_comparison": {
            "current": dict(Counter(r.get("outcome") for r in bench["rows"])),
            "historical": dict(Counter(r.get("outcome") for r in old["rows"])),
        },
        "metric_comparison": metric_comparison,
        "relation_stage_comparison": stage_comparison,
        "retrieval_comparison": retrieval_comp,
        "ag_comparison": ag_comp,
        "performance_comparison": perf_comp,
        "archived_performance_summary": archived_summary,
        "per_case_change_summary": {
            "total_cases": len(diff),
            "changed_cases": len(changed_ids),
            "changed_case_ids": changed_ids,
            "by_change_type": dict(Counter(d["change_type"] for d in diff)),
            "per_case": diff,
        },
        "examples_vi": examples,
        "examples_count": len(examples),
        "examples_note_vi": "Mỗi ví dụ trích nguyên văn câu hỏi, outcome, trạng thái/phương thức trả lời, check lỗi và văn bản trả lời từ hai artifact; không chỉnh sửa nội dung câu trả lời.",
    }


def main():
    bench = load_json(RUN / "benchmark_results.json")
    fixture = load_json(RUN / "inputs/semantic_development.json")
    cases_by_id = {c["id"]: c for c in fixture["cases"]}
    rows = bench["rows"]
    old = load_json(ROOT / "results/ag914_development.json")
    old_rows = old["rows"]

    cur_core = compute_core(rows, cases_by_id, "current")
    old_core = compute_core(old_rows, cases_by_id, "historical_ag914")
    cur_retrieval, _ = compute_retrieval(rows, cases_by_id)
    old_retrieval, _ = compute_retrieval(old_rows, cases_by_id)
    evidence_map, edge_map = load_evidence_and_edges()
    cur_ag, _, cur_claims, cur_citations = compute_ag(rows, cases_by_id, evidence_map, edge_map, label="current")
    old_ag, _, old_claims, old_citations = compute_ag(old_rows, cases_by_id, evidence_map, edge_map, label="historical_ag914")
    cur_perf = compute_performance(rows, cases_by_id, bench, label="current")
    old_perf = compute_performance(old_rows, cases_by_id, {}, label="historical_ag914")

    # QU metrics JSON
    qu = {
        "generated_at_utc": now_utc(),
        "run_id": RUN.name,
        "title_vi": "Chỉ số hiểu câu hỏi (Question Understanding - QU) từ lượt benchmark live chính thức",
        "source_files": {
            "benchmark_results": "benchmark_results.json",
            "fixture_copy": "inputs/semantic_development.json",
            "fixture_original": "tests/fixtures/semantic_development.json",
            "scorer": "scripts/semantic_scoring.py",
            "evaluator": "scripts/evaluate_semantic_understanding.py",
            "input_integrity": "input_integrity.json",
        },
        "population": {
            "total_cases": len(rows),
            "outcomes": cur_core["outcomes"],
            "accounting": cur_core["accounting"],
            "checks_total_per_case": len(ALL_CHECKS),
            "note_vi": "Mỗi ca có 14 check; N/A là không áp dụng cho cấu trúc câu hỏi/ca; unobserved là không quan sát được (ví dụ evaluation_error). Không quy đổi unobserved thành fail hoặc pass.",
        },
        "denominator_policy_vi": "Tỷ lệ chính dùng denominator = số ca quan sát được (pass + fail), loại N/A và unobserved. percent_of_total = tử số / toàn bộ 48 ca để đối chiếu cách báo cáo cũ; luôn nêu cả hai khi trích dẫn.",
        "overall_checks": cur_core["checks"],
        "evaluator_style_summary": cur_core["evaluator_style_summary"],
        "semantic_exact": cur_core["semantic_exact"],
        "semantic_exact_status": {
            "pass": cur_core["semantic_exact"]["numerator"],
            "fail": cur_core["semantic_exact"]["denominator"] - cur_core["semantic_exact"]["numerator"],
            "not_applicable": 0,
            "unobserved": cur_core["semantic_exact"]["unobserved"],
            "failed_case_ids": cur_core["semantic_exact_failed_cases"],
            "unobserved_case_ids": cur_core["semantic_exact_unobserved_cases"],
            "definition_vi": "semantic_exact=pass khi mọi check QU (intent, relations, ordered_plan, direction, entity_linking, aggregation, ranking, temporal, invalid_plan, clarification) đều pass hoặc N/A; fail nếu có ít nhất một fail; unobserved nếu không có fail nhưng có check unobserved.",
        },
        "raw_vs_refined": cur_core["raw_vs_refined"],
        "field_checks": cur_core["field_checks"],
        "mention_and_linking": cur_core["mention_and_linking"],
        "by_category": cur_core["by_category"],
        "subgroups": {
            key: {
                "n_cases": len([r for r in rows if r.get("category") == key]),
                "checks": check_metrics([r for r in rows if r.get("category") == key]),
                "semantic_exact": semantic_exact_metric([r for r in rows if r.get("category") == key])[0],
                "retrieval_exact": check_metrics([r for r in rows if r.get("category") == key])["retrieval_exact"],
                "end_to_end": check_metrics([r for r in rows if r.get("category") == key])["end_to_end"],
            }
            for key in ("multi_hop", "direction", "temporal", "aggregation", "boundary", "session", "semantic", "direct")
        },
        "multi_hop_explicit": {
            "n_cases": 8,
            "case_ids": [c["id"] for c in fixture["cases"] if c["category"] == "multi_hop"],
            "semantic_exact": semantic_exact_metric([r for r in rows if r.get("category") == "multi_hop"])[0],
            "ordered_plan": check_metrics([r for r in rows if r.get("category") == "multi_hop"])["ordered_plan"],
            "direction": check_metrics([r for r in rows if r.get("category") == "multi_hop"])["direction"],
            "retrieval_exact": check_metrics([r for r in rows if r.get("category") == "multi_hop"])["retrieval_exact"],
            "grounded_answer": check_metrics([r for r in rows if r.get("category") == "multi_hop"])["grounded_answer"],
            "end_to_end": check_metrics([r for r in rows if r.get("category") == "multi_hop"])["end_to_end"],
        },
        "failed_qu_cases": [
            {"id": r["id"], "category": r.get("category"), "outcome": r.get("outcome"),
             "semantic_exact": cur_core["semantic_exact_status_by_case"][r["id"]],
             "failed_checks": compact_row_checks(r, QU_SEMANTIC_CHECKS)["fail"],
             "unobserved_checks": compact_row_checks(r, QU_SEMANTIC_CHECKS)["unobserved"],
             "error": r.get("error")}
            for r in rows if cur_core["semantic_exact_status_by_case"][r["id"]] != PASS
        ],
        "per_case_qu": cur_core["per_case_qu"],
    }
    dump_json(RUN / "qu_metrics.json", qu)

    # Retrieval JSON
    dump_json(RUN / "retrieval_metrics.json", cur_retrieval)

    # AG JSON
    dump_json(RUN / "ag_metrics.json", cur_ag)

    # Performance JSON
    dump_json(RUN / "performance_metrics.json", cur_perf)

    # Error JSON
    error_analysis = build_error_analysis(rows, cases_by_id)
    error_analysis["backend_regression"] = parse_backend_regression_xml()
    dump_json(RUN / "error_analysis.json", error_analysis)

    # Historical JSON
    hist = build_historical(bench, old, cases_by_id, cur_core, cur_ag, cur_perf, old_core, old_ag, old_perf, cur_retrieval, old_retrieval)
    dump_json(RUN / "historical_comparison.json", hist)

    print("wrote qu/retrieval/ag/performance/error/historical JSONs")
    print("semantic_exact", cur_core["semantic_exact"]["numerator"], "/", cur_core["semantic_exact"]["denominator"],
          "unobs", cur_core["semantic_exact"]["unobserved"], "total%", cur_core["semantic_exact"]["percent_of_total"])
    print("checks", {k: (v["numerator"], v["denominator"], v["unobserved"], v["not_applicable"]) for k, v in cur_core["checks"].items()})
    print("outcomes", cur_core["outcomes"])
    print("old outcomes", old_core["outcomes"])
    print("examples", hist["examples_count"], [e["id"] for e in hist["examples_vi"]])
    print("changed cases", hist["per_case_change_summary"]["changed_cases"])
    print("citations", cur_ag["claims_and_citations"]["citations_total"], cur_ag["claims_and_citations"]["citations_verified_structural"])
    print("old citations", old_ag["claims_and_citations"]["citations_total"], old_ag["claims_and_citations"]["citations_verified_structural"])
    print("perf current", {k: cur_perf[k] for k in ("end_to_end_latency_seconds", "model_calls", "input_tokens", "output_tokens") if False})
    print("latency current", cur_perf["end_to_end_latency_seconds"])
    print("latency old", old_perf["end_to_end_latency_seconds"])
    print("calls", cur_perf["model_calls"]["sum"], old_perf["model_calls"]["sum"], "tokens", cur_perf["input_tokens"]["sum"], cur_perf["output_tokens"]["sum"])


if __name__ == "__main__":
    main()
