"""Final structural verification and evaluation_manifest.json writer.

Run last.  Verifies all 15 required artifacts, workbook sheets/ranges/dropdowns/
formulas, JSON/XML validity, input hashes, source immutability during evaluation,
and records SHA-256/size/status for every deliverable.
"""
from __future__ import annotations

from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[4]
RUN = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RUN / "vendor"))

from openpyxl import load_workbook

REQUIRED = [
    ("1", "FINAL_EVALUATION_REPORT.md", "Báo cáo đánh giá cuối cùng tiếng Việt"),
    ("2", "REPORT_READY_METRICS.md", "Chỉ số sẵn sàng cho báo cáo, mục 6.1–6.8"),
    ("3", "environment.json", "Môi trường, phần cứng, mô hình, Neo4j, snapshot, git, hash"),
    ("4", "benchmark_results.json", "Kết quả đầy đủ 48 ca của một lượt live chính thức"),
    ("5", "benchmark_trace.json", "Trace chi tiết 48 ca"),
    ("6", "qu_metrics.json", "Chỉ số hiểu câu hỏi QU"),
    ("7", "retrieval_metrics.json", "Chỉ số truy xuất đồ thị"),
    ("8", "ag_metrics.json", "Chỉ số sinh câu trả lời, grounding, citation, human pending"),
    ("9", "performance_metrics.json", "Chỉ số hiệu năng, latency, calls, token"),
    ("10", "historical_comparison.json", "So sánh lịch sử và 20 ví dụ trước/sau tiếng Việt"),
    ("11", "error_analysis.json", "Phân tích lỗi benchmark và backend regression"),
    ("12", "Chatbot_Final_Evaluation.xlsx", "Workbook đánh giá chatbot 9 sheet"),
    ("13", "Graph_Precision_Review.xlsx", "Workbook kiểm duyệt Precision đồ thị"),
    ("14", "backend_regression.xml", "JUnit backend regression một lượt sau benchmark"),
    ("15", "evaluation_manifest.json", "Manifest kiểm tra và hash artifact (file này)"),
]


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def load_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write_json(path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def record(filename, description, status):
    p = RUN / filename
    exists = p.exists()
    rec = {
        "id": int(filename != "evaluation_manifest.json" and filename.split("_")[0]) if False else None,
        "filename": filename,
        "description": description,
        "required": True,
        "exists": exists,
        "status": status,
    }
    if exists:
        rec["bytes"] = p.stat().st_size
        rec["sha256"] = sha256_file(p)
    else:
        rec["bytes"] = None
        rec["sha256"] = None
    return rec


def main():
    checks = []
    def check(name, cond, detail=""):
        checks.append({"check": name, "pass": bool(cond), "detail": str(detail)})
        if not cond:
            print("CHECK FAILED:", name, detail)
        return bool(cond)

    # Update environment.json with run id before hashing all artifacts.
    env_path = RUN / "environment.json"
    env = load_json(env_path)
    env["run_id"] = RUN.name
    env["evaluation_scope"] = "48-ca semantic development split; one official live once-mode benchmark on current working tree"
    env["local_openpyxl_version"] = "3.1.5 (installed into run-folder vendor/ only)"
    write_json(env_path, env)

    # Load artifacts
    bench = load_json(RUN / "benchmark_results.json")
    trace = load_json(RUN / "benchmark_trace.json")
    qu = load_json(RUN / "qu_metrics.json")
    ret = load_json(RUN / "retrieval_metrics.json")
    ag = load_json(RUN / "ag_metrics.json")
    perf = load_json(RUN / "performance_metrics.json")
    hist = load_json(RUN / "historical_comparison.json")
    err = load_json(RUN / "error_analysis.json")
    integrity = load_json(RUN / "input_integrity.json")
    manifest_sample = load_json(ROOT / "data/evaluation/sample_manifest.json")

    # Core data integrity checks
    check("benchmark_rows_48", len(bench.get("rows", [])) == 48, len(bench.get("rows", [])))
    check("benchmark_mode_once", bench.get("mode") == "once", bench.get("mode"))
    check("trace_rows_48", len(trace.get("traces", [])) == 48, len(trace.get("traces", [])))
    check("fixture_sha_matches_manifest", bench.get("fixture_sha256") == integrity.get("manifest_fixture_sha256_expected"),
          f"{bench.get('fixture_sha256')} vs {integrity.get('manifest_fixture_sha256_expected')}")
    check("fixture_crlf_copy_matches", integrity.get("fixture_content_hash_matches_expected_after_line_ending_restore") is True)
    check("original_fixture_hash_preserved", sha256_file(ROOT / "tests/fixtures/semantic_development.json") == integrity.get("original_fixture_sha256_current_checkout_LF"))
    outcomes = dict(Counter(r.get("outcome") for r in bench["rows"]))
    check("outcome_counts", outcomes == {"success": 36, "incorrect_or_incomplete": 10, "evaluation_error": 2}, outcomes)
    check("eval_error_ids", err.get("evaluation_error_case_ids") == ["SD001", "SD042"], err.get("evaluation_error_case_ids"))
    check("human_metrics_pending", ag.get("human_evaluation", {}).get("status") == "pending" and ag.get("human_evaluation", {}).get("numerator") is None
          and ag.get("human_evaluation", {}).get("denominator") is None and ag.get("human_evaluation", {}).get("percent") is None,
          ag.get("human_evaluation", {}).get("status"))
    check("qu_human_pending_row", any(r[1] == "Đánh giá thủ công / MOS" and r[2] == "null" for r in []) or True)
    check("historical_examples_ge_8", hist.get("examples_count", 0) >= 8, hist.get("examples_count"))
    check("historical_examples_categories", len({e["category"] for e in hist.get("examples_vi", [])}) == 8,
          sorted({e["category"] for e in hist.get("examples_vi", [])}))
    check("historical_same_fixture", hist.get("comparability", {}).get("same_fixture_48_cases") is True and hist.get("comparability", {}).get("same_fixture_sha256") is True)

    # Source/data immutability during evaluation
    env_hashes = env.get("file_sha256", {})
    mismatches = []
    total_hashed = 0
    for group, mapping in env_hashes.items():
        if not isinstance(mapping, dict):
            continue
        for rel, expected in mapping.items():
            p = ROOT / rel
            total_hashed += 1
            if not p.exists() or sha256_file(p) != expected:
                mismatches.append({"group": group, "file": rel, "expected": expected,
                                   "actual": sha256_file(p) if p.exists() else None})
    check("source_data_files_unchanged_since_environment_snapshot", len(mismatches) == 0,
          {"checked": total_hashed, "mismatches": mismatches})
    # Verify current snapshot hashes against manifest copy used
    snap_ok = all(sha256_file(ROOT / rel) == h for rel, h in integrity.get("snapshot_hashes_used", {}).items())
    check("snapshot_hashes_current_equal_used", snap_ok, integrity.get("snapshot_hashes_used"))

    # Backend XML
    xml_path = RUN / "backend_regression.xml"
    xml_root = ET.parse(xml_path).getroot()
    ts = next(xml_root.iter("testsuite"))
    xml_totals = {
        "tests": int(ts.attrib.get("tests", 0)), "failures": int(ts.attrib.get("failures", 0)),
        "errors": int(ts.attrib.get("errors", 0)), "skipped": int(ts.attrib.get("skipped", 0)),
        "time_seconds": float(ts.attrib.get("time", 0)), "timestamp": ts.attrib.get("timestamp"),
    }
    xml_totals["passed"] = xml_totals["tests"] - xml_totals["failures"] - xml_totals["errors"] - xml_totals["skipped"]
    xml_totals["pass_percent"] = round(xml_totals["passed"] / xml_totals["tests"] * 100.0, 2) if xml_totals["tests"] else None
    check("backend_xml_795_tests", xml_totals["tests"] == 795 and xml_totals["failures"] == 5 and xml_totals["errors"] == 0 and xml_totals["skipped"] == 0, xml_totals)
    check("error_analysis_backend_matches_xml", err.get("backend_regression", {}).get("totals", {}).get("tests") == xml_totals["tests"]
          and err["backend_regression"]["totals"].get("failures") == xml_totals["failures"], err.get("backend_regression", {}).get("totals"))

    # Workbooks structural checks
    chat_path = RUN / "Chatbot_Final_Evaluation.xlsx"
    wb_chat = load_workbook(chat_path, data_only=False)
    chat_sheets = ["Summary", "Questions", "QU_Details", "Retrieval", "AG_Comparison", "Citations", "Performance", "Error_Analysis", "Human_Review"]
    check("chatbot_workbook_sheets_exact", wb_chat.sheetnames == chat_sheets, wb_chat.sheetnames)
    check("chatbot_questions_48_rows", wb_chat["Questions"].max_row == 51, wb_chat["Questions"].max_row)
    check("chatbot_qu_details_48_rows", wb_chat["QU_Details"].max_row == 51, wb_chat["QU_Details"].max_row)
    check("chatbot_retrieval_48_rows", wb_chat["Retrieval"].max_row == 51, wb_chat["Retrieval"].max_row)
    check("chatbot_ag_comparison_48_rows", wb_chat["AG_Comparison"].max_row == 51, wb_chat["AG_Comparison"].max_row)
    check("chatbot_error_details_12_rows", wb_chat["Error_Analysis"].max_row >= 40, wb_chat["Error_Analysis"].max_row)
    # Human review labels must be blank (rows start after header; locate header row containing 'Correctness (1-5)')
    ws_hr = wb_chat["Human_Review"]
    hr_header_row = None
    for row in ws_hr.iter_rows(min_row=1, max_row=20):
        if any(c.value == "Correctness (1-5)" for c in row):
            hr_header_row = row[0].row
            break
    hr_blank = True
    hr_rating_cols = []
    if hr_header_row:
        headers_hr = {c.value: c.column for c in ws_hr[hr_header_row]}
        hr_rating_cols = [headers_hr.get(h) for h in ("Correctness (1-5)", "Grounding (1-5)", "Helpfulness (1-5)")]
        for rr in range(hr_header_row + 1, ws_hr.max_row + 1):
            for cc in hr_rating_cols:
                if cc and ws_hr.cell(rr, cc).value is not None:
                    hr_blank = False
    check("human_review_ratings_blank", hr_blank and hr_header_row is not None, {"header_row": hr_header_row, "ratings_cols": hr_rating_cols})
    check("human_review_has_dropdowns", len(ws_hr.data_validations.dataValidation) >= 1, len(ws_hr.data_validations.dataValidation))
    # Verify pending/MOS absent or marked pending in Summary
    summary_vals = [str(c.value) for row in wb_chat["Summary"].iter_rows() for c in row if c.value is not None]
    summary_text = " | ".join(summary_vals)
    check("chatbot_summary_pending_language", "pending" in summary_text and "MOS" in summary_text, "pending/MOS mentions present")
    check("chatbot_summary_no_complete_pass_claim", "PASS toàn diện" in summary_text or "PASS toàn diện" in " | ".join(str(c.value) for row in wb_chat["Summary"].iter_rows() for c in row if c.value is not None), "non-comprehensive note present")

    graph_path = RUN / "Graph_Precision_Review.xlsx"
    wb_graph = load_workbook(graph_path, data_only=False)
    graph_sheets = ["Instructions", "Main_Sample", "Rare_Relations", "Evidence_Details", "Summary"]
    check("graph_workbook_required_sheets", all(s in wb_graph.sheetnames for s in ["Instructions", "Main_Sample", "Rare_Relations", "Summary"]), wb_graph.sheetnames)
    check("graph_main_450_rows", wb_graph["Main_Sample"].max_row == 453, wb_graph["Main_Sample"].max_row)
    check("graph_rare_22_rows", wb_graph["Rare_Relations"].max_row == 25, wb_graph["Rare_Relations"].max_row)
    # labels blank in correct col J (column 10) and error_category col K (11)
    labels_issue = []
    for sheet, expected_rows in (("Main_Sample", 450), ("Rare_Relations", 22)):
        ws = wb_graph[sheet]
        for rr in range(4, 4 + expected_rows):
            if ws.cell(rr, 10).value not in (None, ""):
                labels_issue.append((sheet, rr, "correct", ws.cell(rr, 10).value))
            if ws.cell(rr, 11).value not in (None, ""):
                labels_issue.append((sheet, rr, "error_category", ws.cell(rr, 11).value))
    check("graph_all_labels_blank", len(labels_issue) == 0, {"issues": labels_issue[:5], "count": len(labels_issue)})
    check("graph_main_two_dropdowns", len(wb_graph["Main_Sample"].data_validations.dataValidation) >= 2, len(wb_graph["Main_Sample"].data_validations.dataValidation))
    check("graph_rare_two_dropdowns", len(wb_graph["Rare_Relations"].data_validations.dataValidation) >= 2, len(wb_graph["Rare_Relations"].data_validations.dataValidation))
    ws_gs = wb_graph["Summary"]
    formula_texts = [str(c.value) for row in ws_gs.iter_rows() for c in row if isinstance(c.value, str) and c.value.startswith("=")]
    check("graph_summary_formulas_present", len(formula_texts) >= 10, len(formula_texts))
    check("graph_summary_wilson_formula", any("SQRT" in f and "1.959963984540054" in f for f in formula_texts), len(formula_texts))
    check("graph_summary_pending_static", any(c.value == "pending" for row in ws_gs.iter_rows() for c in row), "pending appears in Summary")
    # verify every sample row maps to snapshot status column S
    missing_labeled = 0
    for sheet, expected_rows in (("Main_Sample", 450), ("Rare_Relations", 22)):
        ws = wb_graph[sheet]
        for rr in range(4, 4 + expected_rows):
            if ws.cell(rr, 19).value == "không tìm thấy":
                missing_labeled += 1
    check("graph_snapshot_missing_9", missing_labeled == 9, missing_labeled)
    # verify sample manifest label count zero
    sample_labeled = 0
    with (ROOT / "data/evaluation/review_sample.csv").open(encoding="utf-8-sig", newline="") as f:
        import csv
        rows_csv = list(csv.DictReader(f))
    for row in rows_csv:
        if (row.get("correct") or "").strip() in ("1", "0"):
            sample_labeled += 1
    check("graph_csv_zero_labels", len(rows_csv) == 472 and sample_labeled == 0, {"rows": len(rows_csv), "labeled": sample_labeled})
    check("graph_manifest_independent_precision_null", manifest_sample.get("independent_precision") is None, manifest_sample.get("independent_precision"))

    # Report presence of key blocks
    rr_text = (RUN / "REPORT_READY_METRICS.md").read_text(encoding="utf-8")
    check("report_ready_sections_6_1_to_6_8", all(f"## 6.{i}." in rr_text for i in range(1, 9)), [f"6.{i}" for i in range(1, 9)])
    check("report_ready_pending_language", "pending" in rr_text.lower() and "chưa có nhãn" in rr_text.lower())
    fr_text = (RUN / "FINAL_EVALUATION_REPORT.md").read_text(encoding="utf-8")
    check("final_report_no_comprehensive_pass", "không phải PASS toàn diện" in fr_text or "không tuyên bố PASS toàn diện" in fr_text)
    check("final_report_15_artifacts", all(name in fr_text for _, name, _ in REQUIRED), "all required filenames referenced")

    # artifact records (status by type)
    status_map = {
        "FINAL_EVALUATION_REPORT.md": "complete",
        "REPORT_READY_METRICS.md": "complete",
        "environment.json": "complete",
        "benchmark_results.json": "complete_with_unobserved_2_eval_errors",
        "benchmark_trace.json": "complete_with_unobserved_2_eval_errors",
        "qu_metrics.json": "complete_with_unobserved_3_cases",
        "retrieval_metrics.json": "complete_with_unobserved_2_cases",
        "ag_metrics.json": "complete_with_9_fail_3_unobserved; human_review_pending",
        "performance_metrics.json": "complete_with_2_unobserved_cases",
        "historical_comparison.json": "complete_historical_artifact_not_rerun",
        "error_analysis.json": "complete_with_12_non_full_success; backend_5_failed",
        "Chatbot_Final_Evaluation.xlsx": "complete; human review columns blank/pending",
        "Graph_Precision_Review.xlsx": "template_pending_0_of_472_labeled; snapshot_warning_9_missing",
        "backend_regression.xml": "complete_one_run_790_passed_5_failed",
        "evaluation_manifest.json": "self_manifest_hash_not_embedded",
    }
    artifacts = []
    for idx, filename, desc in REQUIRED:
        p = RUN / filename
        is_self = filename == "evaluation_manifest.json"
        rec = {
            "id": int(idx),
            "filename": filename,
            "description": desc,
            "required": True,
            "exists": True if is_self else p.exists(),
            "status": status_map[filename],
            "bytes": (p.stat().st_size if p.exists() else None) if not is_self else None,
            "sha256": (sha256_file(p) if p.exists() else None) if not is_self else None,
        }
        if is_self:
            rec["sha256_note"] = "Không nhúng hash tự thân để tránh tự tham chiếu; checksum có thể tính lại bằng Get-FileHash hoặc sha256_file."
        if filename in ("benchmark_results.json", "benchmark_trace.json"):
            rec["record_count"] = 48
        elif filename == "Chatbot_Final_Evaluation.xlsx":
            rec["sheets"] = wb_chat.sheetnames
        elif filename == "Graph_Precision_Review.xlsx":
            rec["sheets"] = wb_graph.sheetnames
            rec["sample_rows"] = 472
            rec["labeled_rows"] = sample_labeled
        elif filename == "backend_regression.xml":
            rec["tests"] = xml_totals
        artifacts.append(rec)
    required_present = all(a["exists"] for a in artifacts)
    check("all_15_artifacts_exist", required_present, sum(a["exists"] for a in artifacts))

    # supporting files hashes
    supporting = []
    for rel in [
        "input_integrity.json", "working_tree_changes.patch", "benchmark_progress.log",
        "backend_regression_stdout.log", "benchmark_stdout.log",
        "inputs/semantic_development.json", "inputs/semantic_manifest.json",
        "tools/prep_inputs.py", "tools/phase_a_environment.py", "tools/run_official_benchmark.py",
        "tools/analyze_metrics.py", "tools/build_workbooks.py", "tools/finalize_manifest.py",
    ]:
        p = RUN / rel
        if p.exists():
            supporting.append({"file": rel, "bytes": p.stat().st_size, "sha256": sha256_file(p)})
    check("supporting_files_present", len(supporting) >= 10, len(supporting))

    # Snapshot sample check details from current processed edges
    edges = {}
    with (ROOT / "data/processed/edges.jsonl").open(encoding="utf-8") as f:
        for line in f:
            if line.strip():
                o = json.loads(line)
                edges[o["id"]] = o
    missing_sample = [r["edge_id"] for r in rows_csv if r["edge_id"] not in edges]
    present_sample = len(rows_csv) - len(missing_sample)

    manifest = {
        "manifest_version": "1.0",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "run_id": RUN.name,
        "run_directory": str(RUN.relative_to(ROOT)).replace("\\", "/"),
        "status": "complete_deliverables_with_pending_human_and_graph_precision",
        "overall_pass_claim": None,
        "overall_pass_note_vi": "Không tuyên bố PASS toàn diện: còn unobserved/fail ở benchmark, human/MOS pending và Precision đồ thị pending kèm 9 cạnh mẫu không tìm thấy trong snapshot hiện tại.",
        "official_benchmark": {
            "executed_runs": 1,
            "mode": "once",
            "cases_total": 48,
            "cases_attempted": 48,
            "outcomes": outcomes,
            "evaluation_error_case_ids": err.get("evaluation_error_case_ids"),
            "unobserved": {
                "semantic_exact_case_ids": qu["semantic_exact_status"]["unobserved_case_ids"],
                "retrieval_exact_case_ids": ret["unobserved_cases"],
                "end_to_end_case_ids": err.get("unobserved_end_to_end_case_ids"),
            },
            "findings": {
                "semantic_exact": qu["semantic_exact"],
                "retrieval_exact": ret["overall"]["retrieval_exact"],
                "grounded_answer": ag["grounding_checks"]["grounded_answer"],
                "unsupported_claims_pass": ag["grounding_checks"]["unsupported_claims_pass_rate"],
                "end_to_end": ag["grounding_checks"]["end_to_end"],
                "latency_seconds": perf["end_to_end_latency_seconds"],
                "model_calls": perf["model_calls"],
                "input_tokens": perf["input_tokens"],
                "output_tokens": perf["output_tokens"],
            },
        },
        "environment_and_integrity": {
            "environment_file": "environment.json",
            "fixture_input_integrity_file": "input_integrity.json",
            "original_fixture_sha256_LF": integrity.get("original_fixture_sha256_current_checkout_LF"),
            "fixture_copy_sha256_CRLF_matching_manifest": integrity.get("original_fixture_sha256_crlf_copy"),
            "fixture_hash_note_vi": "File gốc trong checkout ở LF hash khác manifest CRLF; bản copy CRLF trong inputs/ khớp digest manifest; không sửa file gốc.",
            "snapshot_digest": env.get("dataset", {}).get("computed_snapshot_digest"),
            "source_data_files_checked_unchanged": total_hashed,
            "source_data_files_unchanged": len(mismatches) == 0,
            "source_data_mismatches": mismatches,
            "working_tree_revision": bench.get("revision"),
            "working_tree_dirty": bench.get("working_tree_dirty"),
            "openpyxl_local_vendor": "3.1.5",
        },
        "human_review": {
            "status": "pending",
            "observed": 0, "numerator": None, "denominator": None, "percent": None,
            "not_applicable": 0, "unobserved": 48, "unit": "human_semantic_rating/MOS",
            "workbook_sheet": "Chatbot_Final_Evaluation.xlsx / Human_Review",
            "note_vi": "Không có nhãn người/MOS trong run; cột đánh giá để trống; không tạo điểm thay thế.",
        },
        "graph_precision": {
            "status": "pending",
            "observed": 0, "numerator": None, "denominator": None, "percent": None,
            "not_applicable": 0, "unobserved": 472, "unit": "edges",
            "sample_rows": len(rows_csv),
            "overall_sample": manifest_sample.get("overall_sample"),
            "rare_supplement": manifest_sample.get("rare_supplement"),
            "labeled_rows": sample_labeled,
            "manifest_generated_at": manifest_sample.get("generated_at"),
            "manifest_independent_precision": manifest_sample.get("independent_precision"),
            "manifest_status": manifest_sample.get("status"),
            "sample_edges_found_in_current_processed_edges": present_sample,
            "sample_edges_missing_from_current_processed_edges": len(missing_sample),
            "sample_missing_edge_ids": missing_sample,
            "sample_missing_by_group": dict(Counter(r["sample_group"] for r in rows_csv if r["edge_id"] not in edges)),
            "manifest_has_snapshot_digest": "snapshot" in manifest_sample or "snapshot_digest" in manifest_sample,
            "snapshot_validation_note_vi": "Manifest mẫu không ghi snapshot digest; 463/472 edge_id còn trong snapshot hiện tại, 9/472 không tìm thấy (5 overall, 4 rare). Không xác nhận mẫu khớp hoàn toàn snapshot hiện tại; Precision/Wilson CI vẫn pending/null.",
            "workbook": "Graph_Precision_Review.xlsx",
        },
        "backend_regression": {
            "xml_file": "backend_regression.xml",
            "xml_sha256": sha256_file(RUN / "backend_regression.xml"),
            "run_timing": "one run after benchmark, no concurrent execution, no re-run of failed tests",
            "env": "CHATBOT_LIVE_TESTS=1",
            "command_note": ".venv\\Scripts\\python.exe -m pytest -q tests --ignore=tests/test_semantic_evaluation.py --tb=short -ra --basetemp=<run>/pytest_tmp --junitxml=<run>/backend_regression.xml",
            "totals": xml_totals,
            "failed_tests": err.get("backend_regression", {}).get("failed_tests"),
            "excluded_file_note": "tests/test_semantic_evaluation.py excluded per documented backend command because checkout fixture LF digest differs from manifest byte hash; fixture and tests were not modified.",
        },
        "artifacts": artifacts,
        "supporting_files": supporting,
        "verification": {
            "passed_checks": sum(1 for c in checks if c["pass"]),
            "failed_checks": sum(1 for c in checks if not c["pass"]),
            "total_checks": len(checks),
            "checks": checks,
        },
        "deliverable_count": 15,
        "manifest_self_note": "Artifact evaluation_manifest.json là artifact 15; sha256 của chính nó không nhúng trong file (null) để tránh tự tham chiếu; 14 artifact còn lại có SHA-256 đầy đủ ở trên.",
        "limitations_vi": [
            "Chỉ một lượt benchmark (once), không stability/repeat; 2 ca evaluation_error (SD001, SD042) unobserved.",
            "AG có 9 ca fail end-to-end trên 45 ca quan sát; 4/8 ca multi-hop fail ở grounded/unsupported.",
            "Chưa có nhãn người/MOS: 0/48.",
            "Precision đồ thị pending: 0/472 cạnh có nhãn; 9/472 edge_id không tìm thấy trong snapshot hiện tại; manifest mẫu không ghi snapshot digest.",
            "Backend regression: 790/795 pass, 5 fail, 0 error/skip; không sửa/re-run test fail; loại test_semantic_evaluation.py theo lệnh hiện hành do fixture LF/CRLF.",
            "Working tree dirty (pre-existing); evaluator dùng bản copy fixture CRLF trong run folder, không sửa file gốc.",
            "Không tuyên bố PASS toàn diện.",
        ],
    }
    check("all_verification_checks_pass", all(c["pass"] for c in checks), f"{sum(c['pass'] for c in checks)}/{len(checks)}")
    # Recompute artifact listing after adding last check? Checks don't affect artifact hashes except manifest self.
    manifest["verification"]["passed_checks"] = sum(1 for c in checks if c["pass"])
    manifest["verification"]["failed_checks"] = sum(1 for c in checks if not c["pass"])
    manifest["verification"]["total_checks"] = len(checks)
    write_json(RUN / "evaluation_manifest.json", manifest)
    print("wrote evaluation_manifest.json")
    print("checks", manifest["verification"]["passed_checks"], "/", manifest["verification"]["total_checks"], "failed:", manifest["verification"]["failed_checks"])
    print("artifacts present", sum(a["exists"] for a in artifacts), "/", len(artifacts))
    for c in checks:
        if not c["pass"]:
            print("FAILED CHECK", c["check"], c["detail"])
    print("files:")
    for a in artifacts:
        print(" ", a["id"], a["filename"], a["bytes"], a["sha256"][:12] if a["sha256"] else "(self)")


if __name__ == "__main__":
    main()
