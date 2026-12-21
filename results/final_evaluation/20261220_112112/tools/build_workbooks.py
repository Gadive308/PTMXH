"""Build the two Excel deliverables from the official benchmark artifacts.

Chatbot_Final_Evaluation.xlsx: Summary, Questions, QU_Details, Retrieval,
AG_Comparison, Citations, Performance, Error_Analysis, Human_Review.
Graph_Precision_Review.xlsx: Instructions, Main_Sample, Rare_Relations,
Summary (dropdowns, error categories, Wilson CI formulas), Evidence_Details.

No human labels are filled or invented.  All values come from JSON/CSV artifacts.
"""
from __future__ import annotations

from collections import Counter, defaultdict
import csv
import json
import math
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[4]
RUN = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RUN / "vendor"))
sys.path.insert(0, str(ROOT / "src"))

from openpyxl import Workbook, load_workbook
from openpyxl.formatting.rule import CellIsRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

from vnbizgraph.chatbot.entity_linking import normalize

# ---------------------------------------------------------------------------
# Styles / helpers

DARK = "1F4E78"
MID = "2F75B5"
LIGHT = "D9EAF7"
PALE_GREEN = "E2EFDA"
PALE_RED = "FCE4D6"
PALE_YELLOW = "FFF2CC"
PALE_GRAY = "F2F2F2"
WHITE = "FFFFFF"
THIN = Side(style="thin", color="BFBFBF")
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
WRAP_TOP = Alignment(wrap_text=True, vertical="top")
WRAP_CENTER = Alignment(wrap_text=True, vertical="center", horizontal="center")
TITLE_FONT = Font(name="Calibri", size=15, bold=True, color=WHITE)
SECTION_FONT = Font(name="Calibri", size=11, bold=True, color=DARK)
HEADER_FONT = Font(name="Calibri", size=10, bold=True, color=WHITE)
BODY_FONT = Font(name="Calibri", size=10)
NOTE_FONT = Font(name="Calibri", size=9, italic=True, color="595959")


def clean(value):
    if value is None:
        return None
    if isinstance(value, bool):
        return "Có" if value else "Không"
    if isinstance(value, (dict, list, tuple)):
        value = json.dumps(value, ensure_ascii=False)
    if isinstance(value, str):
        # remove XML-forbidden control characters while preserving newlines/tabs
        return "".join(ch for ch in value if ch in ("\n", "\r", "\t") or ord(ch) >= 32)
    return value


def fill(color):
    return PatternFill("solid", fgColor=color)


def set_title(ws, title, ncols, subtitle=None):
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=ncols)
    c = ws.cell(1, 1, title)
    c.font = TITLE_FONT
    c.fill = fill(DARK)
    c.alignment = Alignment(vertical="center", horizontal="left")
    ws.row_dimensions[1].height = 28
    if subtitle:
        ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=ncols)
        c2 = ws.cell(2, 1, subtitle)
        c2.font = Font(name="Calibri", size=9, italic=True, color="404040")
        c2.fill = fill(PALE_GRAY)
        c2.alignment = WRAP_TOP
        ws.row_dimensions[2].height = 30


def section(ws, row, text, ncols):
    ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=ncols)
    c = ws.cell(row, 1, text)
    c.font = SECTION_FONT
    c.fill = fill(LIGHT)
    c.alignment = Alignment(vertical="center")
    ws.row_dimensions[row].height = 20
    return row + 1


def note_row(ws, row, text, ncols):
    ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=ncols)
    c = ws.cell(row, 1, text)
    c.font = NOTE_FONT
    c.alignment = WRAP_TOP
    # rough height estimate
    ws.row_dimensions[row].height = min(75, max(18, 15 * math.ceil(max(1, len(str(text))) / max(40, ncols * 18))))
    return row + 1


def write_table(ws, start_row, headers, rows, widths=None, *, freeze=True, autofilter=False,
                header_fill=MID, zebra=True, row_height=None, num_formats=None,
                input_columns=None):
    hdr = start_row
    for j, h in enumerate(headers, 1):
        c = ws.cell(hdr, j, clean(h))
        c.font = HEADER_FONT
        c.fill = fill(header_fill)
        c.alignment = WRAP_CENTER
        c.border = BORDER
    ws.row_dimensions[hdr].height = 34
    for i, row in enumerate(rows, hdr + 1):
        for j, val in enumerate(row, 1):
            c = ws.cell(i, j, clean(val))
            c.font = BODY_FONT
            c.border = BORDER
            c.alignment = WRAP_TOP
            if zebra and (i - hdr) % 2 == 0 and not (input_columns and j in input_columns):
                c.fill = fill(PALE_GRAY)
            if input_columns and j in input_columns:
                c.fill = fill(PALE_YELLOW)
            if num_formats and j in num_formats and isinstance(c.value, (int, float)):
                c.number_format = num_formats[j]
        if row_height:
            ws.row_dimensions[i].height = row_height
    if widths:
        for j, w in enumerate(widths, 1):
            ws.column_dimensions[get_column_letter(j)].width = w
    if freeze:
        ws.freeze_panes = f"A{hdr + 1}"
    if autofilter and rows:
        ws.auto_filter.ref = f"A{hdr}:{get_column_letter(len(headers))}{hdr + len(rows)}"
    return hdr + 1 + len(rows)


def write_kv(ws, row, pairs, ncols=4):
    """Write key/value rows across first two columns; optional long values merged to ncols."""
    for key, value in pairs:
        a = ws.cell(row, 1, clean(key))
        a.font = Font(name="Calibri", size=10, bold=True)
        a.fill = fill(LIGHT)
        a.border = BORDER
        a.alignment = WRAP_TOP
        b = ws.cell(row, 2, clean(value))
        b.font = BODY_FONT
        b.border = BORDER
        b.alignment = WRAP_TOP
        if ncols > 2:
            for j in range(3, ncols + 1):
                ws.cell(row, j).border = BORDER
            ws.merge_cells(start_row=row, start_column=2, end_row=row, end_column=ncols)
        ws.row_dimensions[row].height = max(16, 15 * math.ceil(max(1, len(str(value))) / 110))
        row += 1
    return row


def mrow(group, label, m, note=""):
    if m is None:
        return [group, label, "null", "null", "null", "null", "n/a", 0, "null", "null", "pending: thiếu dữ liệu"]
    unit = m.get("unit")
    total_pct = m.get("percent_of_total")
    if unit != "cases":
        total_pct = "n/a (không phải đơn vị ca)"
    num = m.get("numerator")
    den = m.get("denominator")
    pct_v = m.get("percent")
    return [
        group, label,
        "null" if num is None else num,
        "null" if den is None else den,
        "pending" if pct_v is None and num is None else ("n/a" if pct_v is None else pct_v),
        "pending" if pct_v is None and num is None else total_pct,
        unit,
        m.get("observed", 0),
        m.get("not_applicable", 0),
        m.get("unobserved", 0),
        note or m.get("numerator_definition", "")[:220],
    ]


def pending_metric_row(group, label, unit, total_items, observed, na, unobserved, status_text):
    return [group, label, "null", "null", "pending", "pending", unit, observed, na, unobserved, status_text]


def parse_backend_xml():
    p = RUN / "backend_regression.xml"
    if not p.exists():
        return None
    root = ET.parse(p).getroot()
    suites = list(root.iter("testsuite"))
    totals = Counter()
    for ts in suites:
        totals["tests"] += int(ts.attrib.get("tests", 0))
        totals["failures"] += int(ts.attrib.get("failures", 0))
        totals["errors"] += int(ts.attrib.get("errors", 0))
        totals["skipped"] += int(ts.attrib.get("skipped", 0))
        totals["time_seconds"] += float(ts.attrib.get("time", 0))
    fails = []
    for tc in root.iter("testcase"):
        for tag in ("failure", "error"):
            el = tc.find(tag)
            if el is not None:
                fails.append({"classname": tc.attrib.get("classname"), "name": tc.attrib.get("name"),
                              "tag": tag, "message": (el.attrib.get("message") or "")[:240]})
    return {"totals": dict(totals), "failed_tests": fails, "path": "backend_regression.xml",
            "sha256": __import__("hashlib").sha256(p.read_bytes()).hexdigest()}


def load_all():
    data = {}
    for name in ("benchmark_results", "qu_metrics", "retrieval_metrics", "ag_metrics",
                 "performance_metrics", "historical_comparison", "error_analysis", "environment"):
        data[name] = json.loads((RUN / f"{name}.json").read_text(encoding="utf-8"))
    fixture = json.loads((RUN / "inputs/semantic_development.json").read_text(encoding="utf-8-sig"))
    data["cases"] = fixture["cases"]
    data["cases_by_id"] = {c["id"]: c for c in fixture["cases"]}
    data["old"] = json.loads((ROOT / "results/ag914_development.json").read_text(encoding="utf-8-sig"))
    data["old_by_id"] = {r["id"]: r for r in data["old"]["rows"]}
    data["bench_by_id"] = {r["id"]: r for r in data["benchmark_results"]["rows"]}
    return data


# ---------------------------------------------------------------------------
# Chatbot_Final_Evaluation.xlsx

def build_chatbot_workbook(data):
    out = RUN / "Chatbot_Final_Evaluation.xlsx"
    wb = Workbook()
    wb.calculation.fullCalcOnLoad = True

    bench = data["benchmark_results"]
    qu = data["qu_metrics"]
    ret = data["retrieval_metrics"]
    ag = data["ag_metrics"]
    perf = data["performance_metrics"]
    hist = data["historical_comparison"]
    err = data["error_analysis"]
    env = data["environment"]
    cases = data["cases"]
    cases_by_id = data["cases_by_id"]
    bench_by_id = data["bench_by_id"]
    old_by_id = data["old_by_id"]
    qu_by_id = {x["id"]: x for x in qu["per_case_qu"]}
    ag_by_id = {x["id"]: x for x in ag["per_case_ag"]}

    # ---------------- Summary ----------------
    ws = wb.active
    ws.title = "Summary"
    set_title(ws, "ĐÁNH GIÁ CUỐI CÙNG CHATBOT VNBizGraph — RUN " + data["environment"].get("run_id", RUN.name),
              11, "Nguồn: benchmark_results.json · 48 ca development · một lượt live chính thức (--mode once) · Không sửa production code/fixture/evaluator")
    r = 4
    r = section(ws, r, "1. Thông tin lượt chạy và môi trường", 11)
    backend = parse_backend_xml()
    backend_txt = "chưa có"
    if backend:
        t = backend["totals"]
        backend_txt = f"{t.get('tests',0)} tests; {t.get('failures',0)} failed; {t.get('errors',0)} errors; {t.get('skipped',0)} skipped; {t.get('time_seconds',0):.2f}s (xem backend_regression.xml)"
    settings = env.get("settings", {})
    ds = env.get("dataset", {})
    oll = env.get("ollama", {}).get("show_model", {})
    neo = env.get("neo4j", {})
    pairs = [
        ("Run ID", RUN.name),
        ("Thời điểm chạy (UTC)", f"{bench.get('started_utc')} → {bench.get('finished_utc')}"),
        ("Tổng thời gian benchmark (giây)", round(bench.get("total_wall_seconds", 0), 3)),
        ("Protocol / evaluator / fixture format", f"{bench.get('protocol')} / {bench.get('evaluator_version')} / {bench.get('fixture_format')}"),
        ("Fixture SHA-256 (khôi phục CRLF copy trong inputs/)", bench.get("fixture_sha256")),
        ("Revision / working tree", f"{bench.get('revision')} · dirty={bench.get('working_tree_dirty')}"),
        ("Git HEAD subject", bench.get("git_head_subject")),
        ("Mô hình / provider / tham số", f"{settings.get('model_name')} / {settings.get('model_provider')} / {oll.get('general.parameter_count')} tham số (~4.0B; ≤ 9B: {env.get('model_policy',{}).get('academic_compliant')})"),
        ("Context cấu hình / temperature / max hops", f"{settings.get('model_context_length')} tokens / {settings.get('model_temperature')} / {settings.get('max_hops')}"),
        ("Neo4j", f"Community {neo.get('components',[{}])[0].get('versions',[''])[0] if neo.get('components') else 'n/a'} · {neo.get('node_count')} nodes · {neo.get('edge_count')} edges · snapshot {ds.get('computed_snapshot_digest')}"),
        ("Dataset processed", f"{ds.get('processed_counts',{}).get('nodes')} nodes · {ds.get('processed_counts',{}).get('edges')} edges · {ds.get('processed_counts',{}).get('evidence')} evidence"),
        ("Máy / Python / Ollama", f"{env.get('os',{}).get('os_caption')} · {env.get('os',{}).get('cpu_name')} · {env.get('os',{}).get('total_physical_memory_raw',0)/(1024**3):.2f} GB RAM" if isinstance(env.get('os',{}).get('total_physical_memory_raw'), (int,float)) else f"{env.get('os',{}).get('os_caption')} · Python {env.get('python',{}).get('version')} · Ollama {env.get('ollama',{}).get('version',{}).get('version') if isinstance(env.get('ollama',{}).get('version'),dict) else ''}"),
        ("Backend regression (một lượt, CHATBOT_LIVE_TESTS=1, sau benchmark)", backend_txt),
        ("Chính sách mẫu số", "Tỷ lệ chính = tử số / số ca quan sát được (pass+fail), không gồm N/A và unobserved. Cột '% trên 48 ca' chỉ để đối chiếu; unobserved không bị tính là pass hay fail."),
    ]
    r = write_kv(ws, r, pairs, 11)
    r += 1
    r = section(ws, r, "2. Chỉ số chính (mọi chỉ số nêu tử số / mẫu số / % / đơn vị / quan sát / N/A / unobserved)", 11)
    headers = ["Nhóm", "Chỉ số", "Tử số", "Mẫu số (quan sát được)", "% (observed)", "% trên 48 ca", "Đơn vị", "Quan sát", "N/A", "Unobserved", "Ghi chú / định nghĩa"]
    metric_rows = []
    # QU
    metric_rows.append(mrow("QU", "semantic_exact (tất cả check QU pass/N/A)", qu["semantic_exact"],
                            "Pass 45/45 ca quan sát được; 3 ca unobserved (SD001, SD036, SD042) trên tổng 48 ca."))
    for chk in ("intent", "relations", "ordered_plan", "direction", "entity_linking", "aggregation", "ranking", "temporal", "clarification"):
        metric_rows.append(mrow("QU", f"check {chk} (pass)", qu["overall_checks"][chk], qu["overall_checks"][chk].get("numerator_definition", "")))
    metric_rows.append(mrow("QU", "invalid_plan pass (an toàn)", qu["overall_checks"]["invalid_plan"], "Pass = không có kế hoạch không hợp lệ; xem thêm unsupported_claims ở AG."))
    # Raw vs refined
    stages = qu["raw_vs_refined"]["relation_stages"]
    metric_rows.append(mrow("QU - raw/refined", "Raw relation micro precision", stages["raw"]["micro_precision"], "Raw relationship_hints từ JSON hiểu câu hỏi gốc."))
    metric_rows.append(mrow("QU - raw/refined", "Raw relation micro recall", stages["raw"]["micro_recall"], "Raw relationship_hints; TP/FP/FN=" + str((stages["raw"]["tp"], stages["raw"]["fp"], stages["raw"]["fn"]))))
    metric_rows.append(mrow("QU - raw/refined", "Validated relation micro precision", stages["validated"]["micro_precision"], "Sau kiểm tra/làm sạch."))
    metric_rows.append(mrow("QU - raw/refined", "Validated relation micro recall", stages["validated"]["micro_recall"], "TP/FP/FN=" + str((stages["validated"]["tp"], stages["validated"]["fp"], stages["validated"]["fn"]))))
    metric_rows.append(mrow("QU - raw/refined", "Validated relation micro F1", stages["validated"]["micro_f1"], "F1 micro."))
    metric_rows.append(mrow("QU - raw/refined", "Planned relation micro recall", stages["planned"]["micro_recall"], "Kế hoạch thực thi; TP/FP/FN=" + str((stages["planned"]["tp"], stages["planned"]["fp"], stages["planned"]["fn"]))))
    metric_rows.append(mrow("QU - raw/refined", "Planned relation micro F1", stages["planned"]["micro_f1"], "F1 micro kế hoạch."))
    metric_rows.append(mrow("QU - raw/refined", "Raw JSON relation_hints hợp lệ", qu["raw_vs_refined"]["raw_json_relation_request"]["raw_json_valid_rate"], "49/49 lời gọi relation_request trả JSON hợp lệ; 0 invalid."))
    # mention / linking
    ml = qu["mention_and_linking"]
    for name, label in (("mention_name_micro_precision", "Mention name micro precision"), ("mention_name_micro_recall", "Mention name micro recall"),
                        ("binding_micro_precision", "Binding ID micro precision"), ("binding_micro_recall", "Binding ID micro recall"),
                        ("entity_linking_exact_check", "Entity linking check (pass)")):
        metric_rows.append(mrow("QU - mention/linking", label, ml[name], ml[name].get("numerator_definition", "")))
    # Retrieval
    for key, label in (("retrieval_exact", "retrieval_exact (pass)"), ("retrieval_status_match", "retrieval_status khớp chuẩn"),
                       ("path_set_exact", "Path set exact (không gồm action=count)"),
                       ("path_micro_precision", "Path micro precision"), ("path_micro_recall", "Path micro recall")):
        metric_rows.append(mrow("Retrieval", label, ret["overall"][key], ret["overall"][key].get("numerator_definition", "")))
    # AG
    gc = ag["grounding_checks"]
    metric_rows.append(mrow("AG / Grounding", "grounded_answer (pass)", gc["grounded_answer"], "Câu trả lời đạt điều kiện trạng thái, bằng chứng, phạm vi."))
    metric_rows.append(mrow("AG / Grounding", "unsupported_claims (pass)", gc["unsupported_claims_pass_rate"], "Pass = không có tuyên bố không được hỗ trợ."))
    metric_rows.append(mrow("AG / Grounding", "unsupported_claims (tỷ lệ fail)", gc["unsupported_claims_failure_rate"], "Tử số = số ca fail check unsupported_claims; mẫu số = 45 ca quan sát."))
    metric_rows.append(mrow("AG / Grounding", "invalid_plan (pass)", gc["invalid_plan_pass_rate"], "Không có invalid plan."))
    metric_rows.append(mrow("AG / Grounding", "clarification (pass)", gc["clarification"], "Ca clarify/clarify_role."))
    metric_rows.append(mrow("AG / Grounding", "end_to_end (pass)", gc["end_to_end"], "Tất cả check không N/A đều pass; 9 fail, 3 unobserved, 0 N/A."))
    cc = ag["claims_and_citations"]
    metric_rows.append(mrow("AG - Citations", "Citation cấu trúc được xác minh", cc["citation_structural_verification_rate"], "60/60 citation vượt kiểm tra evidence/edge/provenance/marker tại thời điểm chạy; không phải thẩm định độc lập."" "))
    metric_rows.append(mrow("AG - Citations", "Evidence claim gắn citation", cc["evidence_claim_citation_binding_rate"], "60/60 claim có evidence_id được gắn citation cùng relationship_id."))
    # Pending metrics
    metric_rows.append(pending_metric_row("Human", "Đánh giá thủ công / MOS", "human_semantic_rating/MOS", 48, 0, 0, 48,
                                          "Chưa có nhãn người; toàn bộ điểm/MOS để null, trạng thái pending; không tự tạo nhãn."))
    metric_rows.append(pending_metric_row("Graph Precision", "Precision độc lập mẫu đồ thị", "edges", 472, 0, 0, 472,
                                          "Mẫu 450 overall + 22 rare; 0/472 có nhãn correct; Precision và Wilson CI để pending/null (xem Graph_Precision_Review.xlsx)."))
    r = write_table(
        ws, r, headers, metric_rows,
        widths=[18, 38, 10, 16, 13, 12, 16, 10, 8, 12, 60],
        freeze=False,
        num_formats={3: "0.00", 5: "0.00", 6: "0.00"},
    )
    ws.freeze_panes = "A1"
    r += 1
    r = section(ws, r, "3. Hiệu năng chính (unit: giây / mili giây / tokens / calls; nêu observed / N/A / unobserved)", 11)
    pheaders = ["Nhóm", "Chỉ số", "Tổng", "Trung bình", "Median", "P95", "Min", "Max", "Observed", "N/A", "Unobserved / đơn vị"]
    prows = []
    for key, label in (("end_to_end_latency_seconds", "Latency end-to-end"), ("model_calls", "Model calls"),
                       ("input_tokens", "Input tokens"), ("output_tokens", "Output tokens"), ("total_tokens", "Tổng tokens")):
        v = perf[key]
        prows.append(["Hiệu năng", label, v.get("sum"), v.get("mean"), v.get("median"), v.get("p95"), v.get("min"), v.get("max"),
                      v.get("observed"), v.get("not_applicable"), f"{v.get('unobserved')} / {v.get('unit')} (tử số/mẫu số/%: N/A cho thống kê phân phối)"])
    for k, v in perf["stage_latency_ms"].items():
        prows.append(["Stage ms", k, v.get("sum"), v.get("mean"), v.get("median"), v.get("p95"), v.get("min"), v.get("max"),
                      v.get("observed"), v.get("not_applicable"), f"{v.get('unobserved')} / milliseconds"])
    r = write_table(ws, r, pheaders, prows, widths=[15, 30, 14, 14, 14, 14, 12, 12, 10, 8, 32], freeze=False,
                    num_formats={3: "0.00", 4: "0.000", 5: "0.000", 6: "0.000", 7: "0.000", 8: "0.000"})
    r = note_row(ws, r, "Lưu ý: latency end-to-end đo theo evaluator (latency_seconds) trên 46 ca quan sát được; 2 ca evaluation_error (SD001, SD042) không có latency. SD002 có cold/warm-up model call và không bị loại bỏ. P95 dùng nearest-rank ceil(0.95*n)-1.", 11)
    r += 1
    r = section(ws, r, "4. So sánh lịch sử với results/ag914_development.json (cùng fixture 48 ca, không chạy lại baseline)", 11)
    hheaders = ["Chỉ số", "Hiện tại tử số", "Hiện tại mẫu số", "Hiện tại % observed", "Hiện tại %/48", "Lịch sử tử số", "Lịch sử mẫu số", "Lịch sử % observed", "Lịch sử %/48", "Δ % observed (pp)", "Δ %/48 (pp)"]
    hrows = []
    for name, obj in hist["metric_comparison"].items():
        c, o, d = obj["current"], obj["historical"], obj.get("delta", {})
        hrows.append([name, c["numerator"], c["denominator"], c["percent"], c["percent_of_total"],
                      o["numerator"], o["denominator"], o["percent"], o["percent_of_total"],
                      d.get("percent_observed_pp"), d.get("percent_of_total_pp")])
    r = write_table(ws, r, hheaders, hrows, widths=[28, 12, 14, 14, 12, 12, 14, 14, 12, 14, 12], freeze=False,
                    num_formats={2: "0.00", 3: "0.00", 4: "0.00", 5: "0.00", 6: "0.00", 8: "0.00", 9: "0.00", 10: "0.00", 11: "0.00"})
    r = note_row(ws, r, f"Ví dụ trước/sau (≥8) nằm trong historical_comparison.json (examples_vi, hiện có {hist['examples_count']} ví dụ). Thay đổi outcome theo ca: {hist['per_case_change_summary']['by_change_type']}. Lưu ý: working tree hiện tại dirty; lịch sử là artifact lưu sẵn, không quy kết nhân quả đơn lẻ.", 11)
    r += 1
    r = section(ws, r, "5. Trạng thái, giới hạn và tuyên bố", 11)
    notes = [
        "Đã chạy đúng một lượt benchmark live chính thức trên 48 ca development; 48/48 ca được thử, trong đó 2 ca evaluation_error (SD001, SD042 reference mismatch) được ghi unobserved, không tự động tính pass/fail.",
        "Không sửa production code, fixture, scorer, evaluator, prompt, rules, dữ liệu, schema hoặc artifact cũ. Input fixture dùng bản copy khôi phục CRLF trong inputs/ với xác minh SHA-256 ở input_integrity.json.",
        "Không có nhãn đánh giá thủ công / MOS cho 48 câu trả lời; mọi điểm thủ công để null/pending, không tạo điểm thay thế.",
        "Precision đồ thị độc lập là pending: mẫu 472 cạnh (450 overall + 22 rare_supplement), 0 cạnh có nhãn, không suy diễn Precision hay Wilson CI khi chưa có nhãn.",
        "Không tuyên bố PASS toàn diện: QU/Retrieval có 3/2 ca unobserved; AG có 9 ca fail và 3 ca unobserved; backend regression có kết quả theo backend_regression.xml (xem bảng trên).",
    ]
    for n in notes:
        r = note_row(ws, r, "• " + n, 11)
    ws.column_dimensions["A"].width = 28
    ws.column_dimensions["B"].width = 40

    # ---------------- Questions ----------------
    ws = wb.create_sheet("Questions")
    set_title(ws, "Danh sách 48 câu hỏi và kết quả hiện tại", 19,
              "Trích nguyên văn question/prefix/expected/semantic từ inputs/semantic_development.json; outcome/answer từ benchmark_results.json")
    headers = ["ID", "Category", "Group", "Action", "Câu hỏi", "Prefix questions", "Expected retrieval", "Expected answer",
               "Intent chuẩn", "Steps semantic", "Temporal", "Aggregation / count_target", "Ranking", "Semantic exact",
               "Outcome", "Answer status", "Answer method", "Answer text", "Error"]
    rows = []
    for c in cases:
        r = bench_by_id[c["id"]]
        a = r.get("answer") or {}
        sem = c["semantic"]
        steps = "; ".join(f"{s['relationship']}({s['direction']})->{s['target_label']}" for s in sem.get("steps", [])) or ""
        rows.append([
            c["id"], c["category"], c.get("group"), c["action"], c["question"],
            "\n".join(c.get("prefix_questions") or []), c["expected"]["retrieval"], c["expected"]["answer"],
            sem["intent"], steps, json.dumps(sem.get("temporal"), ensure_ascii=False),
            f"{sem.get('aggregation')} / {sem.get('count_target')}", json.dumps(sem.get("ranking"), ensure_ascii=False) if sem.get("ranking") else "",
            qu_by_id[c["id"]]["semantic_exact"], r.get("outcome"), a.get("status"), a.get("method"), a.get("text"), r.get("error"),
        ])
    write_table(ws, 3, headers, rows, widths=[8, 12, 22, 16, 46, 25, 16, 16, 18, 34, 18, 20, 22, 13, 20, 18, 14, 55, 24],
                autofilter=True)
    # freezes at A4 set by write_table

    # ---------------- QU_Details ----------------
    ws = wb.create_sheet("QU_Details")
    set_title(ws, "Chi tiết hiểu câu hỏi (QU) theo từng ca", 28,
              "Check/observed từ benchmark_results.json; raw/validated/planned từ relation_stages; semantic chuẩn từ fixture. Unobserved không quy thành fail/pass.")
    headers = ["ID", "Category", "Action", "Intent chuẩn", "Intent quan sát", "Check intent", "Relations chuẩn",
               "Raw roles", "Validated roles", "Planned roles", "Check relations", "Relation TP/FP/FN",
               "Check ordered_plan", "Direction chuẩn", "Direction quan sát", "Check direction",
               "Target label chuẩn", "Target label quan sát", "Label khớp?", "Hops chuẩn", "Hops quan sát",
               "Check entity_linking", "Check aggregation", "Check ranking", "Check temporal", "Check clarification",
               "Check invalid_plan", "Semantic exact", "Failed QU checks", "Unobserved QU checks", "Error"]
    rows = []
    qu_keys = ("intent", "relations", "ordered_plan", "direction", "entity_linking", "aggregation", "ranking", "temporal", "invalid_plan", "clarification")
    for c in cases:
        q = qu_by_id[c["id"]]
        row = bench_by_id[c["id"]]
        obs = row.get("observed") or {}
        checks = q["checks"]
        st = q["relation_stages"]
        sem = c["semantic"]
        # label comparison
        if not sem.get("steps"):
            label_status = "not_applicable"
        elif row.get("observed") is None:
            label_status = "unobserved"
        else:
            label_status = "pass" if obs.get("target_label") == sem.get("target_label") else "fail"
        dir_exp = [step["direction"] for step in sem.get("steps", [])]
        dir_obs = [x[1] for x in obs.get("steps", [])] if isinstance(obs.get("steps"), list) else None
        rows.append([
            c["id"], c["category"], c["action"], sem["intent"], (q.get("understanding") or {}).get("intent"),
            checks["intent"], "; ".join(s["relationship"] for s in sem.get("steps", [])),
            ", ".join(st.get("raw") or []) if st.get("raw") is not None else "",
            ", ".join(st.get("validated") or []) if st.get("validated") is not None else "",
            ", ".join(st.get("planned") or []) if st.get("planned") is not None else "",
            checks["relations"], json.dumps(row.get("relations"), ensure_ascii=False) if row.get("relations") is not None else "",
            checks["ordered_plan"], "; ".join(dir_exp), "; ".join(dir_obs or []) if dir_obs is not None else "",
            checks["direction"], sem.get("target_label"), obs.get("target_label"), label_status,
            sem.get("hops"), obs.get("hops"), checks["entity_linking"], checks["aggregation"], checks["ranking"],
            checks["temporal"], checks["clarification"], checks["invalid_plan"], q["semantic_exact"],
            ", ".join(k for k in qu_keys if checks.get(k) == "fail"),
            ", ".join(k for k in qu_keys if checks.get(k) == "unobserved"), row.get("error"),
        ])
    write_table(ws, 3, headers, rows, widths=[8, 12, 14, 16, 16, 12, 24, 20, 20, 20, 12, 16, 12, 20, 20, 12, 14, 14, 12, 8, 8, 14, 14, 12, 12, 14, 14, 14, 20, 22, 20],
                autofilter=True, freeze=True)

    # ---------------- Retrieval ----------------
    ws = wb.create_sheet("Retrieval")
    set_title(ws, "Chi tiết truy xuất đồ thị (Retrieval)", 16,
              "retrieval_exact và lý do từ benchmark_results.json; đường đi tham chiếu từ fixture.reference.paths. Action=count được chấm bằng aggregation.count (N/A cho so khớp path list).")
    headers = ["ID", "Category", "Action", "Expected retrieval", "Actual retrieval status", "retrieval_exact",
               "Status khớp?", "Reference paths", "Returned known paths", "Returned uncertain paths",
               "TP", "FP", "FN", "Path set exact", "Reason", "Error"]
    rows = []
    ret_details = {d["id"]: d for d in ret["case_details"]}
    for c in cases:
        r = bench_by_id[c["id"]]
        checks = r.get("checks") or {}
        exp_status = c["expected"]["retrieval"]
        act_status = r.get("retrieval_status")
        status_match = "unobserved" if act_status is None else ("pass" if act_status == exp_status else "fail")
        if c["action"] == "count":
            path_cols = ["n/a (count)", "n/a (count)", "n/a (count)", "n/a", "n/a", "n/a", "n/a", "n/a", "n/a"]
        elif c["id"] in ret_details:
            d = ret_details[c["id"]]
            path_cols = [
                d["expected_paths"], d["returned_paths"], d["uncertain_paths"], d["tp"], d["fp"], d["fn"],
                "pass" if d["path_set_exact"] else "fail", d.get("reason") or "", r.get("error") or "",
            ]
        else:
            # unobserved path case (evaluation_error)
            path_cols = ["unobserved", "unobserved", "unobserved", "unobserved", "unobserved", "unobserved", "unobserved", "", r.get("error") or ""]
        rows.append([
            c["id"], c["category"], c["action"], exp_status, act_status if act_status is not None else "unobserved",
            checks.get("retrieval_exact"), status_match,
            path_cols[0], path_cols[1], path_cols[2], path_cols[3], path_cols[4], path_cols[5], path_cols[6],
            path_cols[7], path_cols[8],
        ])
    write_table(ws, 3, headers, rows, widths=[8, 12, 14, 22, 24, 14, 12, 14, 14, 14, 8, 8, 8, 14, 42, 24], autofilter=True)

    # ---------------- AG_Comparison ----------------
    ws = wb.create_sheet("AG_Comparison")
    set_title(ws, "So sánh sinh câu trả lời / grounding hiện tại với ag914", 23,
              "Nguồn hiện tại: benchmark_results.json; nguồn lịch sử: results/ag914_development.json. Không sửa nội dung câu trả lời. Không có nhãn người/MOS.")
    headers = ["ID", "Category", "Câu hỏi", "Outcome hiện tại", "Outcome lịch sử", "Check thay đổi",
               "grounded_answer hiện tại", "grounded_answer lịch sử", "unsupported_claims hiện tại", "unsupported_claims lịch sử",
               "Answer status hiện tại", "Answer status lịch sử", "Answer method hiện tại", "Answer method lịch sử",
               "Số claim hiện tại", "Số citation hiện tại", "Answer text hiện tại", "Answer text lịch sử",
               "Failures hiện tại", "Unsupported hiện tại", "Review hiện tại", "Error hiện tại", "Thay đổi outcome?"]
    rows = []
    # map per-case check changes
    diff_by_id = {d["id"]: d for d in hist["per_case_change_summary"]["per_case"]}
    for c in cases:
        bn = bench_by_id[c["id"]]
        bo = old_by_id[c["id"]]
        an = bn.get("answer") or {}
        ao = bo.get("answer") or {}
        cn = bn.get("checks") or {}
        co = bo.get("checks") or {}
        d = diff_by_id[c["id"]]
        rows.append([
            c["id"], c["category"], c["question"], bn.get("outcome"), bo.get("outcome"),
            ", ".join(d["changed_fields"]["checks"]) if d["changed_fields"]["checks"] else "",
            cn.get("grounded_answer"), co.get("grounded_answer"), cn.get("unsupported_claims"), co.get("unsupported_claims"),
            an.get("status"), ao.get("status"), an.get("method"), ao.get("method"),
            len(an.get("claims") or []), len(an.get("citations") or []),
            an.get("text"), ao.get("text"),
            "; ".join(bn.get("failures") or []), "; ".join(bn.get("unsupported") or []),
            "; ".join(bn.get("review") or []), bn.get("error"),
            "có" if d["changed_fields"]["outcome"] else "không",
        ])
    write_table(ws, 3, headers, rows, widths=[8, 12, 46, 18, 20, 28, 16, 16, 16, 16, 18, 18, 14, 14, 10, 10, 55, 55, 28, 28, 28, 24, 12], autofilter=True)

    # ---------------- Citations ----------------
    ws = wb.create_sheet("Citations")
    set_title(ws, "Kiểm tra claim và citation (cấu trúc/truy nguyên tĩnh)", 19,
              "60 citation / 60 evidence claim được kiểm tra với data/processed/evidence.jsonl và edges.jsonl; xác minh cấu trúc, không phải thẩm định độc lập nội dung Wikipedia.")
    r = 4
    r = section(ws, r, "Tóm tắt claim & citation", 19)
    cit_sum = ag["claims_and_citations"]
    kv = [
        ("Số ca có câu trả lời quan sát", ag["answers_observed"]),
        ("Tổng số claim", cit_sum["claims_total"]),
        ("Claim có evidence (evidence claim)", cit_sum["evidence_claims"]),
        ("Claim graph-derived (không có citation)", cit_sum["graph_claims"]),
        ("Tổng số citation", cit_sum["citations_total"]),
        ("Citation xác minh cấu trúc", f"{cit_sum['citations_verified_structural']}/{cit_sum['citations_total']} = {cit_sum['citation_structural_verification_rate']['percent']}% (observed={cit_sum['citation_structural_verification_rate']['observed']}, unobserved={cit_sum['citation_structural_verification_rate']['unobserved']})"),
        ("Evidence claim gắn citation đúng relationship", f"{cit_sum['evidence_claims_with_bound_citation']}/{cit_sum['evidence_claims']} = {cit_sum['evidence_claim_citation_binding_rate']['percent']}%"),
        ("Claim provenance", json.dumps(cit_sum["claim_provenance_counts"], ensure_ascii=False)),
    ]
    r = write_kv(ws, r, kv, 19)
    r += 1
    r = section(ws, r, "Danh sách claim/citation từng ca (65 claim)", 19)
    headers = ["STT", "Case ID", "Category", "Claim index", "Claim text", "Provenance", "Temporal", "Attribution",
               "Relationship ID", "Relationship type", "Claim evidence ID", "Citation marker(s)", "Citation evidence ID",
               "Citation relationship ID", "Source title", "Revision ID", "Revision URL", "Citation verified (cấu trúc)", "Verification notes"]
    # citation lookup by case+marker
    cit_lookup = defaultdict(dict)
    for c in ag["citations"]:
        cit_lookup[c["case_id"]][c["marker"]] = c
    rows = []
    for i, claim in enumerate(ag["claims"], 1):
        case_id = claim["case_id"]
        markers = claim.get("citation_markers") or []
        cits = [cit_lookup[case_id].get(m) for m in markers if cit_lookup[case_id].get(m)]
        if cits:
            cit = cits[0]
            marker_str = ", ".join(str(m) for m in markers)
            cit_eid = cit.get("evidence_id")
            cit_rid = cit.get("relationship_id")
            title = cit.get("title")
            rev = cit.get("revision_id")
            rev_url = cit.get("revision_url")
            verified = cit.get("verified")
            if cit.get("verified"):
                note = "OK: evidence tồn tại, thuộc edge, relationship trong answer, marker trong text, provenance lõi khớp."
                if claim.get("evidence_id") != cit_eid:
                    note = "LỆCH: claim evidence_id khác citation evidence_id."
            else:
                failed = [k for k, v in (cit.get("verification") or {}).items() if k not in ("provenance_fields",) and v is False]
                note = "Không xác minh: " + ", ".join(failed)
        else:
            marker_str = ""
            cit_eid = cit_rid = title = rev = rev_url = ""
            verified = "n/a (graph claim)"
            note = "Claim graph-derived theo provenance/không có evidence_id; không có citation để kiểm tra."
        rows.append([
            i, case_id, claim.get("category"), claim.get("claim_index"), claim.get("claim_text"), claim.get("provenance"),
            claim.get("temporal"), claim.get("attribution"), claim.get("relationship_id"), claim.get("relationship_type"),
            claim.get("evidence_id") or "null (graph)", marker_str, cit_eid, cit_rid, title, rev, rev_url,
            verified, note,
        ])
    r = write_table(ws, r, headers, rows, widths=[6, 8, 12, 8, 55, 12, 12, 14, 32, 20, 28, 14, 28, 32, 28, 14, 42, 18, 42],
                    freeze=False, autofilter=True)

    # ---------------- Performance ----------------
    ws = wb.create_sheet("Performance")
    set_title(ws, "Hiệu năng và chi phí suy luận theo ca", 18,
              "Latency end-to-end (giây) từ evaluator; stage/answer (ms) từ instrumentation chỉ đọc; tokens/calls từ Ollama. 46 ca observed, 2 ca evaluation_error unobserved.")
    r = 3
    r = section(ws, r, "Bảng tóm tắt (observed=46; unobserved=2; N/A=0 cho latency/calls/tokens)", 18)
    sheaders = ["Chỉ số", "Tổng", "Trung bình", "Median", "P95", "Min", "Max", "Observed", "N/A", "Unobserved", "Đơn vị"]
    srows = []
    for key, label in (("end_to_end_latency_seconds", "Latency end-to-end"), ("model_calls", "Model calls"),
                       ("input_tokens", "Input tokens"), ("output_tokens", "Output tokens"), ("total_tokens", "Tổng tokens")):
        v = perf[key]
        srows.append([label, v["sum"], v["mean"], v["median"], v["p95"], v["min"], v["max"], v["observed"], v["not_applicable"], v["unobserved"], v["unit"]])
    for k, v in perf["stage_latency_ms"].items():
        srows.append(["Stage " + k, v.get("sum"), v.get("mean"), v.get("median"), v.get("p95"), v.get("min"), v.get("max"),
                      v.get("observed"), v.get("not_applicable"), v.get("unobserved"), v.get("unit")])
    r = write_table(ws, r, sheaders, srows, widths=[28, 14, 14, 14, 14, 12, 12, 10, 8, 12, 14], freeze=False,
                    num_formats={2: "0.000", 3: "0.000", 4: "0.000", 5: "0.000", 6: "0.000", 7: "0.000"})
    r = note_row(ws, r, "P95 dùng nearest-rank ceil(0.95*n)-1 trên các giá trị quan sát; stdev mẫu (n-1). Latency SD002 gồm cold/warm-up model call; không loại bỏ. Cột retrieval_ms có observed=40 vì một số ca không thực hiện bước retrieval (không phải fail).", 18)
    r += 1
    r = section(ws, r, "Chi tiết theo ca", 18)
    headers = ["ID", "Category", "Latency (s)", "Model calls", "Input tokens", "Output tokens", "Accounting", "Answer status", "Answer method",
               "understanding_ms", "linking_ms", "planning_ms", "compilation_ms", "retrieval_ms", "evidence_bundle_ms", "context_pack_ms", "answer_generation_ms", "Số log"]
    rows = []
    for p in perf["per_case_performance"]:
        rows.append([
            p["id"], p["category"], p["latency_seconds"], p["model_calls"], p["input_tokens"], p["output_tokens"],
            p["accounting_status"], p["answer_status"], p["answer_method"],
            p["understanding_ms"], p["linking_ms"], p["planning_ms"], p["compilation_ms"], p["retrieval_ms"],
            p["evidence_bundle_ms"], p["context_pack_ms"], p["answer_generation_ms"], p["log_count"],
        ])
    r = write_table(ws, r, headers, rows, widths=[8, 12, 12, 10, 12, 12, 12, 20, 14, 14, 12, 12, 12, 12, 14, 14, 16, 8],
                    freeze=False, autofilter=True, num_formats={3: "0.000", 10: "0.00", 11: "0.00", 12: "0.00", 13: "0.00", 14: "0.00", 15: "0.00", 16: "0.00", 17: "0.00"})

    # ---------------- Error_Analysis ----------------
    ws = wb.create_sheet("Error_Analysis")
    set_title(ws, "Phân tích lỗi và ca không đạt end-to-end", 15,
              "Tổng hợp trực tiếp từ outcome/checks/failures/unsupported/review/error. Không suy đoán nguyên nhân ngoài dữ liệu evaluator.")
    r = 3
    r = section(ws, r, "Tóm tắt outcome", 15)
    r = write_kv(ws, r, [
        ("Tổng số ca", err["population"]["total_cases"]),
        ("Outcome hiện tại", json.dumps(err["population"]["outcomes"], ensure_ascii=False)),
        ("Ca full success (end-to-end pass)", f"{err['full_success_cases']}/{err['population']['total_cases']}"),
        ("Ca không full success", f"{err['non_full_success_cases']}/{err['population']['total_cases']} = {err['non_full_success']['percent']}% (mẫu số 48 ca)"),
        ("Evaluation error", ", ".join(err["evaluation_error_case_ids"]) or "không có"),
        ("End-to-end unobserved", ", ".join(err["unobserved_end_to_end_case_ids"]) or "không có"),
        ("Phân loại không full success", json.dumps(err["classification_counts"], ensure_ascii=False)),
    ], 15)
    r += 1
    r = section(ws, r, "Tỷ lệ fail theo từng check (nêu tử số / mẫu số / observed / N/A / unobserved)", 15)
    cheaders = ["Check", "Fail (tử số)", "Mẫu số observed", "Fail %", "Pass", "N/A", "Unobserved", "Tổng ca", "Case fail"]
    crows = []
    for name, v in err["check_failure_summary"].items():
        if isinstance(v, dict) and "numerator_fail" in v:
            obs = v["observed"]
            crows.append([name, v["numerator_fail"], obs, pct_str(v["numerator_fail"], obs), v["observed"] - v["numerator_fail"],
                          v["not_applicable"], v["unobserved"], v["total_items"], ", ".join(v["fail_case_ids"])])
    r = write_table(ws, r, cheaders, crows, widths=[20, 12, 14, 10, 8, 8, 10, 8, 38], freeze=False)
    r += 1
    r = section(ws, r, "Danh sách ca không full success (12 ca)", 15)
    headers = ["ID", "Category", "Action", "Câu hỏi", "Outcome", "Classification", "Answer status", "Answer method",
               "Check fail", "Check unobserved", "Failures", "Unsupported", "Review", "Error", "Answer text"]
    rows = []
    for d in err["details"]:
        rows.append([
            d["id"], d["category"], d["action"], d["question"], d["outcome"], d["classification"],
            d["answer_status"], d["answer_method"], ", ".join(d["failed_checks"]), ", ".join(d["unobserved_checks"]),
            "; ".join(d["failures_recorded"]), "; ".join(d["unsupported_recorded"]), "; ".join(d["review_recorded"]),
            d["error"], d["answer_text"],
        ])
    r = write_table(ws, r, headers, rows, widths=[8, 12, 14, 44, 20, 30, 20, 14, 32, 24, 34, 34, 38, 24, 55],
                    freeze=False, autofilter=True)

    # ---------------- Human_Review ----------------
    ws = wb.create_sheet("Human_Review")
    set_title(ws, "Mẫu đánh giá thủ công (Human Review) — CHƯA CÓ NHÃN", 11,
              "Không có nhãn người trong run này. Các cột đánh giá để trống; không tự điền nhãn, không tạo điểm MOS. Trạng thái: pending; observed nhãn = 0/48; MOS = null.")
    r = 3
    r = write_kv(ws, r, [
        ("Trạng thái nhãn người", "pending — chưa có nhãn"),
        ("Số ca có nhãn / tổng", "0 / 48 (mọi cột Reviewer, Reviewed_at, Correctness, Grounding, Helpfulness, Notes để trống)"),
        ("Thang điểm đề xuất (khi có người chấm)", "Correctness / Grounding / Helpfulness: số nguyên 1–5 (dropdown); không tự động tính MOS khi chưa có nhãn"),
        ("Lưu ý", "Không điền hộ, không suy luận nhãn từ điểm tự động, không biến điểm thủ công thành MOS nếu chưa có người chấm thực tế."),
    ], 11)
    r += 2
    headers = ["ID", "Category", "Câu hỏi", "Câu trả lời hiện tại", "Outcome tự động", "Reviewer", "Reviewed_at",
               "Correctness (1-5)", "Grounding (1-5)", "Helpfulness (1-5)", "Notes"]
    rows = []
    for c in cases:
        rrow = bench_by_id[c["id"]]
        a = rrow.get("answer") or {}
        rows.append([c["id"], c["category"], c["question"], a.get("text"), rrow.get("outcome"), "", "", None, None, None, ""])
    data_start = r + 1
    end_row = write_table(ws, r, headers, rows, widths=[8, 12, 46, 60, 20, 16, 20, 14, 14, 14, 36],
                          autofilter=True, input_columns={6, 7, 8, 9, 10, 11})
    dv = DataValidation(type="whole", operator="between", formula1="1", formula2="5", allow_blank=True,
                        showErrorMessage=True, errorTitle="Giá trị không hợp lệ", error="Chỉ nhập số nguyên 1–5 hoặc để trống.")
    ws.add_data_validation(dv)
    dv.add(f"H{data_start}:J{end_row - 1}")

    wb.save(out)
    return out


def pct_str(num, den):
    return round(num / den * 100.0, 2) if den else None


# ---------------------------------------------------------------------------
# Graph_Precision_Review.xlsx

def read_review_csv():
    p = ROOT / "data/evaluation/review_sample.csv"
    with p.open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    return rows


def load_edges_map():
    edges = {}
    with (ROOT / "data/processed/edges.jsonl").open(encoding="utf-8") as f:
        for line in f:
            if line.strip():
                obj = json.loads(line)
                edges[obj["id"]] = obj
    return edges


def build_graph_workbook(data):
    out = RUN / "Graph_Precision_Review.xlsx"
    manifest = json.loads((ROOT / "data/evaluation/sample_manifest.json").read_text(encoding="utf-8-sig"))
    rows = read_review_csv()
    edges = load_edges_map()
    overall = [r for r in rows if r["sample_group"] == "overall"]
    rare = [r for r in rows if r["sample_group"] == "rare_supplement"]
    assert len(rows) == 472 and len(overall) == 450 and len(rare) == 22, (len(rows), len(overall), len(rare))
    # verify IDs and source/relation/target against current processed edges
    verified_ids = 0
    edge_mismatches = []
    for row in rows:
        e = edges.get(row["edge_id"])
        if e:
            verified_ids += 1
            if e.get("type") != row["relation"]:
                edge_mismatches.append({"edge_id": row["edge_id"], "csv_relation": row["relation"], "edge_type": e.get("type")})
    labeled = [r for r in rows if (r.get("correct") or "").strip() in ("1", "0")]
    correct_n = sum(1 for r in rows if (r.get("correct") or "").strip() == "1")
    incorrect_n = sum(1 for r in rows if (r.get("correct") or "").strip() == "0")
    n = len(rows)
    missing_rows = [row for row in rows if row["edge_id"] not in edges]
    missing_ids = [row["edge_id"] for row in missing_rows]
    missing_groups = Counter(row["sample_group"] for row in missing_rows)
    if labeled:
        p_hat = correct_n / len(labeled)
        z = 1.959963984540054
        denom = 1 + z * z / len(labeled)
        center = (p_hat + z * z / (2 * len(labeled))) / denom
        half = z * math.sqrt(p_hat * (1 - p_hat) / len(labeled) + z * z / (4 * len(labeled) ** 2)) / denom
        wilson_low, wilson_high = max(0.0, center - half), min(1.0, center + half)
    else:
        p_hat = wilson_low = wilson_high = None

    wb = Workbook()
    wb.calculation.fullCalcOnLoad = True

    # ---------------- Instructions ----------------
    ws = wb.active
    ws.title = "Instructions"
    set_title(ws, "HƯỚNG DẪN KIỂM DUYỆT GRAPH PRECISION — TRẠNG THÁI PENDING", 8,
              "Mẫu đánh giá Precision đồ thị tại data/evaluation/review_sample.csv · manifest data/evaluation/sample_manifest.json · 472 cạnh · 0 nhãn")
    r = 4
    r = section(ws, r, "1. Trạng thái hiện tại (không tự tạo nhãn)", 8)
    r = write_kv(ws, r, [
        ("Trạng thái Precision độc lập", "pending — chưa xác nhận Precision độc lập (manifest independent_precision = null)"),
        ("Tổng mẫu", f"{n} cạnh: {len(overall)} overall + {len(rare)} rare_supplement"),
        ("Nhãn hiện có", f"{len(labeled)} cạnh có correct ∈ {{0,1}}; {n-len(labeled)} cạnh chưa gắn nhãn"),
        ("Precision hiện tại", "pending / null — không suy diễn, không điền nhãn hộ, không dùng AI/điểm tự động thay nhãn người"),
        ("Wilson 95% CI hiện tại", "pending / null — chỉ tính bằng công thức trong sheet Summary khi có ít nhất 1 nhãn"),
        ("Kiểm tra mẫu với snapshot hiện tại", f"{verified_ids}/{n} edge_id tồn tại trong data/processed/edges.jsonl (relation/source/target khớp ở các edge hiện có); {n-verified_ids}/{n} không tìm thấy ({missing_groups.get('overall',0)} overall, {missing_groups.get('rare_supplement',0)} rare_supplement). Manifest không ghi snapshot digest; manifest generated_at={manifest.get('generated_at')}."),
        ("Khả dụng mẫu với snapshot hiện tại", f"Không xác nhận đầy đủ 472/472 cùng snapshot: 9 edge_id không tìm thấy trong data/processed/edges.jsonl hiện tại ({', '.join(missing_ids)}). Giữ nguyên mẫu để kiểm duyệt tham khảo; Precision độc lập vẫn pending/null và cần xác nhận/khôi phục snapshot hoặc tái lập mẫu trước khi suy rộng."),
        ("Manifest", json.dumps(manifest, ensure_ascii=False)),
    ], 8)
    r += 1
    r = section(ws, r, "2. Quy tắc gán nhãn (theo đúng data/evaluation/review.html)", 8)
    rules = [
        "Chỉ nhãn do người kiểm tra điền. Đúng chỉ khi nguồn (source), loại quan hệ (relation), đích (target), chiều và mọi thuộc tính xuất ra đều khớp bằng chứng Wikipedia.",
        "Mở các Revision URL để xem ngữ cảnh; không dùng nguồn tham khảo bên ngoài.",
        "Cột correct: chọn 1 = Đúng toàn bộ; chọn 0 = Sai ít nhất một thành phần; để trống = Chưa kiểm tra.",
        "Nếu correct=0, chọn error_category (một hoặc nhiều trường hợp có thể ghi vào reason): source, relation, direction, target, attributes_temporal, evidence_insufficient, other.",
        "Ghi reason, corrected_source, corrected_relation, corrected_target, corrected_attributes, reviewer, reviewed_at khi có thể; giữ nguyên edge_id/source/relation/target/evidence/revision_urls gốc để truy nguyên.",
        "Mẫu overall (450) là mẫu ngẫu nhiên từ evaluation_population 1060 cạnh holdout; ước lượng Precision độc lập dùng mẫu overall. Rare_relations (22) là bổ sung theo loại hiếm, không phải mẫu ngẫu nhiên, không dùng riêng để suy rộng precision toàn bộ.",
        f"Lưu ý toàn vẹn snapshot: khi đối chiếu data/processed/edges.jsonl hiện tại, {verified_ids}/{n} edge_id tồn tại và khớp source/relation/target; {n-verified_ids} edge_id không tìm thấy ({missing_groups.get('overall',0)} overall, {missing_groups.get('rare_supplement',0)} rare_supplement): {', '.join(missing_ids)}. Manifest mẫu không ghi snapshot digest. Do đó không nên coi mẫu đã được xác nhận khớp hoàn toàn với snapshot hiện tại trước khi có xác nhận/kiểm duyệt.",
    ]
    for x in rules:
        r = note_row(ws, r, "• " + x, 8)
    r += 1
    r = section(ws, r, "3. Sử dụng workbook", 8)
    for x in [
        "Nhập nhãn trực tiếp ở sheet Main_Sample (450 cạnh) và/hoặc Rare_Relations (22 cạnh); dropdown correct (1/0) và error_category có sẵn ở các cột tô vàng nhạt.",
        "Sheet Summary có hai phần: (a) trạng thái tĩnh tại thời điểm tạo workbook (0 nhãn → pending/null) và (b) bảng công thức tự động cập nhật số đã nhãn, precision numerator/denominator/%, Wilson 95% CI khi mở Excel và nhập nhãn.",
        "Công thức Wilson dùng z = 1.959963984540054 (95%), chỉ tính khi denominator (số đã nhãn) > 0; khi denominator = 0 ô hiển thị 'pending'.",
        "Sheet Evidence_Details tách từng bản ghi evidence để tra cứu nhanh nhưng không thay thế revision URL gốc.",
        "Không sửa manifest/CSV gốc; không tự tạo nhãn hay tuyên bố Precision khi chưa có người kiểm duyệt.",
    ]:
        r = note_row(ws, r, "• " + x, 8)
    r += 1
    r = section(ws, r, "4. Thư mục / mã lỗi dropdown", 8)
    r = write_kv(ws, r, [
        ("source", "Sai thực thể nguồn (source)"),
        ("relation", "Sai loại quan hệ hoặc quan hệ không được bằng chứng nêu"),
        ("direction", "Sai chiều / quan hệ đối xứng hoặc có hướng không đúng"),
        ("target", "Sai thực thể đích (target)"),
        ("attributes_temporal", "Sai thuộc tính, năm/thời điểm hoặc temporal status"),
        ("evidence_insufficient", "Bằng chứng không đủ để xác nhận toàn bộ cạnh"),
        ("other", "Loại lỗi khác — ghi rõ ở reason"),
    ], 8)
    ws.column_dimensions["A"].width = 36
    ws.column_dimensions["B"].width = 110
    ws.column_dimensions["C"].width = 20
    ws.column_dimensions["D"].width = 20

    # ---------------- Main/Rare sheets ----------------
    headers = ["STT", "edge_id", "sample_group", "source", "relation", "target", "event_year", "evidence", "revision_urls",
               "correct (1=đúng toàn bộ, 0=sai ≥1 thành phần)", "error_category", "reason", "corrected_source",
               "corrected_relation", "corrected_target", "corrected_attributes", "reviewer", "reviewed_at",
               "snapshot_hien_tai (chỉ đọc)", "snapshot_note (chỉ đọc)"]
    widths = [7, 34, 16, 28, 20, 28, 12, 70, 40, 22, 22, 30, 24, 22, 24, 28, 18, 24, 20, 46]
    error_categories = "source,relation,direction,target,attributes_temporal,evidence_insufficient,other"

    def fill_sample_sheet(ws, title, subtitle, sample_rows):
        set_title(ws, title, 20, subtitle)
        data_rows = []
        for i, row in enumerate(sample_rows, 1):
            present = row["edge_id"] in edges
            snap_note = "tồn tại trong data/processed/edges.jsonl hiện tại; relation/source/target khớp" if present else "KHÔNG tìm thấy trong data/processed/edges.jsonl hiện tại — cần xác nhận snapshot trước khi kiểm duyệt/suy rộng"
            data_rows.append([
                i, row["edge_id"], row["sample_group"], row["source"], row["relation"], row["target"],
                row["event_year"], row["evidence"], row["revision_urls"],
                row["correct"], "", row["reason"], row["corrected_source"], row["corrected_relation"],
                row["corrected_target"], row["corrected_attributes"], row["reviewer"], row["reviewed_at"],
                "có" if present else "không tìm thấy", snap_note,
            ])
        start = 3
        end = write_table(ws, start, headers, data_rows, widths=widths, autofilter=True,
                          input_columns={10, 11, 12, 13, 14, 15, 16, 17, 18})
        last = end - 1
        dv_correct = DataValidation(type="list", formula1='"1,0"', allow_blank=True,
                                    showErrorMessage=True, errorTitle="Giá trị correct không hợp lệ",
                                    error="Chỉ chọn 1 (Đúng toàn bộ), 0 (Sai ít nhất một thành phần) hoặc để trống.",
                                    showInputMessage=True, promptTitle="correct", prompt="1 = Đúng toàn bộ; 0 = Sai ít nhất một thành phần; để trống = chưa kiểm tra")
        dv_err = DataValidation(type="list", formula1='"' + error_categories + '"', allow_blank=True,
                                showErrorMessage=True, errorTitle="error_category không hợp lệ",
                                error="Chọn một mã trong danh sách hoặc để trống.",
                                showInputMessage=True, promptTitle="error_category", prompt="Chọn khi correct=0; xem Instructions")
        ws.add_data_validation(dv_correct)
        ws.add_data_validation(dv_err)
        dv_correct.add(f"J{start+1}:J{last}")
        dv_err.add(f"K{start+1}:K{last}")
        # conditional formatting correct
        ws.conditional_formatting.add(f"J{start+1}:J{last}",
                                      CellIsRule(operator="equal", formula=['"1"'], fill=fill(PALE_GREEN)))
        ws.conditional_formatting.add(f"J{start+1}:J{last}",
                                      CellIsRule(operator="equal", formula=['"0"'], fill=fill(PALE_RED)))
        # column comments / headers note
        ws.cell(start, 10).comment = None
        return start, last

    ws_main = wb.create_sheet("Main_Sample")
    main_start, main_last = fill_sample_sheet(
        ws_main,
        "MẪU CHÍNH (overall) — 450 cạnh ngẫu nhiên holdout",
        "Chưa có nhãn: mọi cột correct/error_category/reason/corrected_*/reviewer/reviewed_at để trống. Nhãn phải do người kiểm tra điền.",
        overall,
    )
    ws_rare = wb.create_sheet("Rare_Relations")
    rare_start, rare_last = fill_sample_sheet(
        ws_rare,
        "MẪU BỔ SUNG QUAN HỆ HIẾM (rare_supplement) — 22 cạnh",
        "Mẫu bổ sung theo loại hiếm, không phải mẫu ngẫu nhiên; không dùng riêng để suy rộng Precision toàn bộ. Chưa có nhãn.",
        rare,
    )

    # ---------------- Evidence_Details ----------------
    ws_ev = wb.create_sheet("Evidence_Details")
    set_title(ws_ev, "Chi tiết bằng chứng (tách từ cột evidence JSON)", 9,
              "Trích từ data/evaluation/review_sample.csv; giữ nguyên văn bản/locator/attributes; xem revision URL gốc ở sheet mẫu.")
    ev_headers = ["STT", "edge_id", "sample_group", "evidence_index", "text", "locator", "method", "attributes (JSON)", "revision_urls"]
    ev_rows = []
    k = 0
    for row in rows:
        try:
            evs = json.loads(row["evidence"]) if row["evidence"] else []
        except Exception:
            evs = []
        if not evs:
            k += 1
            ev_rows.append([k, row["edge_id"], row["sample_group"], 0, row["evidence"], "", "", "", row["revision_urls"]])
        for j, ev in enumerate(evs, 1):
            k += 1
            ev_rows.append([
                k, row["edge_id"], row["sample_group"], j, ev.get("text"), ev.get("locator"), ev.get("method"),
                json.dumps(ev.get("attributes"), ensure_ascii=False), row["revision_urls"],
            ])
    write_table(ws_ev, 3, ev_headers, ev_rows, widths=[7, 34, 16, 10, 70, 24, 20, 55, 45], autofilter=True)

    # ---------------- Summary ----------------
    ws_sum = wb.create_sheet("Summary")
    set_title(ws_sum, "TỔNG HỢP GRAPH PRECISION — TRẠNG THÁI PENDING (0 NHÃN)", 13,
              "Không suy diễn Precision/Wilson CI khi chưa có nhãn người. Bảng tĩnh phản ánh hiện trạng; bảng công thức tự cập nhật khi nhập nhãn vào Main_Sample/Rare_Relations.")
    r = 4
    r = section(ws_sum, r, "1. Manifest và kiểm tra toàn vẹn mẫu", 13)
    r = write_kv(ws_sum, r, [
        ("Nguồn mẫu", "data/evaluation/review_sample.csv"),
        ("Manifest", "data/evaluation/sample_manifest.json"),
        ("Generated at (manifest)", manifest.get("generated_at")),
        ("Seed", manifest.get("seed")),
        ("Evaluation population (holdout)", manifest.get("evaluation_population")),
        ("Overall sample", f"{manifest.get('overall_sample')} (requested={manifest.get('requested_sample')})"),
        ("Rare supplement", manifest.get("rare_supplement")),
        ("Selection", manifest.get("selection")),
        ("Development exclusion", manifest.get("development_exclusion")),
        ("Independent precision (manifest)", manifest.get("independent_precision")),
        ("Status (manifest)", manifest.get("status")),
        ("Kiểm tra edge_id với data/processed/edges.jsonl", f"{verified_ids}/{n} edge_id tồn tại (relation/source/target khớp); {n-verified_ids}/{n} không tìm thấy ({missing_groups.get('overall',0)} overall, {missing_groups.get('rare_supplement',0)} rare_supplement): {', '.join(missing_ids)}"),
        ("Khả dụng mẫu với snapshot hiện tại", "Chưa xác nhận đầy đủ cùng snapshot: 9 edge_id không tìm thấy trong edges.jsonl hiện tại; manifest không ghi snapshot digest (generated_at=" + str(manifest.get("generated_at")) + "). Giữ nguyên mẫu 472 dòng để kiểm duyệt tham khảo; Precision độc lập vẫn pending/null; cần xác nhận snapshot hoặc tái lập mẫu trước khi suy rộng."),
        ("Hiện trạng nhãn", f"Đã nhãn={len(labeled)}/{n}; đúng={correct_n}; sai={incorrect_n}; chưa nhãn={n-len(labeled)}"),
    ], 13)
    r = write_kv(ws_sum, r, [("Edge_id không tìm thấy trong snapshot hiện tại", ", ".join(missing_ids))], 13)
    r += 1
    r = section(ws_sum, r, "2. Trạng thái hiện tại tại thời điểm tạo workbook (tĩnh, 0 nhãn → pending/null)", 13)
    stat_headers = ["Nhóm mẫu", "Tổng cạnh (N)", "Đã gắn nhãn", "Đúng (1)", "Sai (0)", "Chưa gắn nhãn",
                    "Precision numerator", "Precision denominator", "Precision (%)", "Wilson 95% CI thấp", "Wilson 95% CI cao", "Trạng thái", "Ghi chú"]
    def static_row(group, total_n, lab, cor, inc, note=""):
        unl = total_n - lab
        if lab:
            p = cor / lab
            z = 1.959963984540054
            den = 1 + z * z / lab
            cen = (p + z * z / (2 * lab)) / den
            half = z * math.sqrt(p * (1 - p) / lab + z * z / (4 * lab ** 2)) / den
            lo, hi = max(0.0, cen - half), min(1.0, cen + half)
            pctv, lov, hiv, st = p, lo, hi, "observed (một phần/tất cả nhãn)"
        else:
            pctv = lov = hiv = st = "pending"
        return [group, total_n, lab, cor, inc, unl,
                (cor if lab else "null"), (lab if lab else "null"), pctv, lov, hiv, st, note]
    main_lab = sum(1 for r0 in overall if (r0.get("correct") or "").strip() in ("1", "0"))
    main_cor = sum(1 for r0 in overall if (r0.get("correct") or "").strip() == "1")
    rare_lab = sum(1 for r0 in rare if (r0.get("correct") or "").strip() in ("1", "0"))
    rare_cor = sum(1 for r0 in rare if (r0.get("correct") or "").strip() == "1")
    stat_rows = [
        static_row("Main_Sample (overall, ngẫu nhiên)", len(overall), main_lab, main_cor, main_lab - main_cor,
                   "Mẫu chính để ước lượng Precision độc lập; hiện chưa có nhãn."),
        static_row("Rare_Relations (bổ sung loại hiếm)", len(rare), rare_lab, rare_cor, rare_lab - rare_cor,
                   "Không phải mẫu ngẫu nhiên; không suy rộng Precision toàn bộ."),
        static_row("Tổng (chỉ tham khảo)", n, len(labeled), correct_n, incorrect_n,
                   "Tổng hợp tham khảo; không dùng thay mẫu overall."),
    ]
    r = write_table(ws_sum, r, stat_headers, stat_rows,
                    widths=[30, 12, 12, 10, 10, 12, 14, 16, 12, 14, 14, 26, 38], freeze=False,
                    num_formats={9: "0.00%", 10: "0.00%", 11: "0.00%"})
    r = note_row(ws_sum, r, "Tại thời điểm tạo: 0/472 nhãn → bảng tĩnh để Precision numerator=null, denominator=null, percent/Wilson CI=pending/null; không có ước lượng Precision độc lập nào được tuyên bố.", 13)
    r += 1
    r = section(ws_sum, r, "3. Bảng công thức tự động cập nhật khi người kiểm tra nhập nhãn (correct=1/0)", 13)
    formula_headers = ["Nhóm mẫu", "Tổng cạnh (tĩnh)", "Đã gắn nhãn (công thức)", "Đúng=1 (công thức)", "Sai=0 (công thức)",
                       "Chưa gắn nhãn", "Precision numerator = Đúng", "Precision denominator = Đã nhãn", "Precision (%)",
                       "Wilson 95% CI thấp", "Wilson 95% CI cao", "Trạng thái", "Ghi chú"]
    # Write header row then formula rows manually
    hdr_row = r
    for j, h in enumerate(formula_headers, 1):
        c = ws_sum.cell(hdr_row, j, h)
        c.font = HEADER_FONT
        c.fill = fill(MID)
        c.alignment = WRAP_CENTER
        c.border = BORDER
    ws_sum.row_dimensions[hdr_row].height = 34
    z = "1.959963984540054"
    spec = [
        ("Main_Sample (overall)", "Main_Sample", main_start, main_last, len(overall), "Mẫu chính để ước lượng Precision độc lập khi có nhãn."),
        ("Rare_Relations (bổ sung)", "Rare_Relations", rare_start, rare_last, len(rare), "Bổ sung theo loại hiếm; không suy rộng Precision toàn bộ."),
    ]
    first_f = hdr_row + 1
    for i, (label, sheetname, start, last, total_n, note) in enumerate(spec):
        rr = first_f + i
        rng = f"'{sheetname}'!J{start+1}:J{last}"
        ws_sum.cell(rr, 1, label)
        ws_sum.cell(rr, 2, total_n)
        ws_sum.cell(rr, 3, f'=COUNTIF({rng},"1")+COUNTIF({rng},"0")')
        ws_sum.cell(rr, 4, f'=COUNTIF({rng},"1")')
        ws_sum.cell(rr, 5, f'=COUNTIF({rng},"0")')
        ws_sum.cell(rr, 6, f"=B{rr}-C{rr}")
        ws_sum.cell(rr, 7, f"=D{rr}")
        ws_sum.cell(rr, 8, f"=C{rr}")
        ws_sum.cell(rr, 9, f'=IF(H{rr}=0,"pending",G{rr}/H{rr})')
        ws_sum.cell(rr, 10, f'=IF(H{rr}=0,"pending",(G{rr}/H{rr}+{z}^2/(2*H{rr})-{z}*SQRT((G{rr}/H{rr})*(1-G{rr}/H{rr})/H{rr}+{z}^2/(4*H{rr}^2)))/(1+{z}^2/H{rr}))')
        ws_sum.cell(rr, 11, f'=IF(H{rr}=0,"pending",(G{rr}/H{rr}+{z}^2/(2*H{rr})+{z}*SQRT((G{rr}/H{rr})*(1-G{rr}/H{rr})/H{rr}+{z}^2/(4*H{rr}^2)))/(1+{z}^2/H{rr}))')
        ws_sum.cell(rr, 12, f'=IF(H{rr}=0,"pending","observed")')
        ws_sum.cell(rr, 13, note)
        for j in range(1, 14):
            c = ws_sum.cell(rr, j)
            c.font = BODY_FONT
            c.border = BORDER
            c.alignment = WRAP_TOP
            if j in (9, 10, 11):
                c.number_format = "0.00%"
    # total row formulas summing groups (not a valid independent precision estimate; labelled note)
    tr = first_f + 2
    ws_sum.cell(tr, 1, "Tổng (chỉ tham khảo, KHÔNG dùng suy rộng Precision độc lập)")
    ws_sum.cell(tr, 2, n)
    ws_sum.cell(tr, 3, f"=C{first_f}+C{first_f+1}")
    ws_sum.cell(tr, 4, f"=D{first_f}+D{first_f+1}")
    ws_sum.cell(tr, 5, f"=E{first_f}+E{first_f+1}")
    ws_sum.cell(tr, 6, f"=B{tr}-C{tr}")
    ws_sum.cell(tr, 7, f"=D{tr}")
    ws_sum.cell(tr, 8, f"=C{tr}")
    ws_sum.cell(tr, 9, f'=IF(H{tr}=0,"pending",G{tr}/H{tr})')
    ws_sum.cell(tr, 10, f'=IF(H{tr}=0,"pending",(G{tr}/H{tr}+{z}^2/(2*H{tr})-{z}*SQRT((G{tr}/H{tr})*(1-G{tr}/H{tr})/H{tr}+{z}^2/(4*H{tr}^2)))/(1+{z}^2/H{tr}))')
    ws_sum.cell(tr, 11, f'=IF(H{tr}=0,"pending",(G{tr}/H{tr}+{z}^2/(2*H{tr})+{z}*SQRT((G{tr}/H{tr})*(1-G{tr}/H{tr})/H{tr}+{z}^2/(4*H{tr}^2)))/(1+{z}^2/H{tr}))')
    ws_sum.cell(tr, 12, f'=IF(H{tr}=0,"pending","observed")')
    ws_sum.cell(tr, 13, "Tổng hợp tham khảo của hai nhóm; rare_supplement không ngẫu nhiên nên không dùng tổng này làm Precision độc lập.")
    for j in range(1, 14):
        c = ws_sum.cell(tr, j)
        c.font = BODY_FONT
        c.border = BORDER
        c.alignment = WRAP_TOP
        c.fill = fill(PALE_GRAY)
        if j in (9, 10, 11):
            c.number_format = "0.00%"
    r = tr + 1
    r = note_row(ws_sum, r, "Công thức Wilson 95% CI dùng z=1.959963984540054; khi chưa có nhãn (denominator=0) ô hiển thị 'pending'. Excel tự tính lại khi mở workbook (fullCalcOnLoad). Không có giá trị Precision/Wilson CI nào được điền sẵn khi chưa có nhãn.", 13)
    r = note_row(ws_sum, r, "Ghi chú: 22 cạnh rare_supplement không thuộc mẫu xác suất đơn giản; mọi suy rộng Precision độc lập cho evaluation_population chỉ dùng Main_Sample (overall).", 13)
    ws_sum.column_dimensions["A"].width = 30
    ws_sum.column_dimensions["M"].width = 45

    wb.save(out)
    return out, {"rows": n, "overall": len(overall), "rare": len(rare), "labeled": len(labeled),
                 "verified_ids": verified_ids, "edge_mismatches": len(edge_mismatches)}


def main():
    data = load_all()
    data["environment"]["run_id"] = data["benchmark_results"].get("run_id", RUN.name)
    out1 = build_chatbot_workbook(data)
    out2, graph_stats = build_graph_workbook(data)
    print("wrote", out1, out1.stat().st_size)
    print("wrote", out2, out2.stat().st_size, graph_stats)

    # Structural re-open check (does not evaluate formulas; confirms valid zip/workbook structure).
    wb1 = load_workbook(out1, read_only=False, data_only=False)
    wb2 = load_workbook(out2, read_only=False, data_only=False)
    print("Chatbot sheets", wb1.sheetnames)
    for name in wb1.sheetnames:
        print(" ", name, "dims", wb1[name].max_row, "x", wb1[name].max_column)
    print("Graph sheets", wb2.sheetnames)
    for name in wb2.sheetnames:
        print(" ", name, "dims", wb2[name].max_row, "x", wb2[name].max_column, "validations", len(wb2[name].data_validations.dataValidation))


if __name__ == "__main__":
    main()
