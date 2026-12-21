# Báo cáo đánh giá cuối cùng — VN BizGraph Chatbot

**Run ID:** `20261220_112112`  
**Thời gian:** 2026-12-20 11:24:05 → 11:27:16 (+07) / 04:24:05 → 04:27:16 UTC  
**Phạm vi:** đánh giá đúng working tree hiện tại `11fdbf74fb3844b08a25ae3d8934a75f5eefdc25` (**dirty**) trên bộ development 48 ca, **một lượt benchmark live chính thức** (`--mode once`) với Ollama/Neo4j local, không sửa production code, fixture, scorer, evaluator, prompt, rules, dữ liệu, schema hoặc artifact cũ.

## 1. Phạm vi, môi trường và toàn vẹn đầu vào

- **Môi trường:** Windows 11 Home Single Language 10.0.26200; AMD Ryzen AI 7 350 (8 nhân/16 luồng), RAM 31,12 GB; NVIDIA GeForce RTX 5060 Laptop GPU 8151 MiB (driver 617.14); Python CPython 3.14.10 (`.venv`); Ollama 0.40.24 local; Neo4j Community 5.26.33 local.
- **Mô hình:** `qwen3:4b-instruct` (digest `0edcdef34593eac1aa2be9c7d06c432dcf81945adca5eca2f27662c18f168ba0`), GGUF Q4_K_M, **4.022.468.096 tham số** (~4,02B ≤ 9B), context cấu hình **16.384** token, temperature 0,1, max hops 4; `enforce_parameter_limit=true`, remote=false, không có credential/API ngoài. Không gọi dịch vụ model ngoài.
- **Đồ thị:** snapshot `e9f449833b83ec83148811f1703c2ec4f0799719d5c87b1099e8f2bd1b38eeb3` nhất quán giữa processed/Neo4j/network_analysis: **2.640 nút** (834 Person, 1.806 Organization), **2.731 cạnh**, 20 loại quan hệ, 12.530 evidence.
- **Working tree:** branch `main`, HEAD `11fdbf74...` dirty với 14 file sửa (220 thêm/148 bớt) và các thư mục báo cáo untracked; patch lưu tại `working_tree_changes.patch`, hash file production/fixture/evaluator tại `environment.json`. Không checkout/reset/stash.
- **Fixture:** file gốc LF có hash khác manifest CRLF (`b7d5d478...` so với `2175d51a...`); không sửa file gốc, dùng bản copy khôi phục CRLF trong `inputs/` khớp digest manifest (`input_integrity.json`). Câu hỏi/đáp án/tiêu chí/scorer/evaluator không đổi.
- **Backend regression:** chạy một lượt sau benchmark, `CHATBOT_LIVE_TESTS=1`, loại `tests/test_semantic_evaluation.py` theo lệnh hiện hành do lỗi fixture digest LF/CRLF đã biết; không sửa/re-run test fail. Kết quả: **790/795 đạt (99,37%), 5 fail, 0 error, 0 skip, 226,604 giây** (`backend_regression.xml`).

## 2. Kết quả benchmark chính thức (48 ca, một lượt)

Hai ca `evaluation_error` là SD001 và SD042 (`Reference mismatch: SDxxx`), toàn bộ check của hai ca này `unobserved`, không có answer. Các tỷ lệ dưới đây dùng **mẫu số quan sát được = pass + fail**; unobserved không bị tính là pass hay fail.

| Nhóm | Chỉ số | Tử số / mẫu số observed | % observed | %/48 ca | Quan sát / N/A / unobserved | Ghi chú |
|---|---|---:|---:|---:|---|---|
| QU | `semantic_exact` | 45/45 | 100,00% | 93,75% | 45 / 0 / 3 | 0 fail; U: SD001, SD036, SD042 |
| QU | `intent` | 46/46 | 100,00% | 95,83% | 46 / 0 / 2 | 0 fail |
| QU | `relations`, `ordered_plan`, `direction` | 41/41; 40/40; 40/40 | 100% mỗi check | — | N/A lần lượt 5; 6; 6 | 0 fail; U=2 |
| QU | `entity_linking`, `aggregation`, `temporal` | 43/43; 43/43; 41/41 | 100% mỗi check | — | N/A lần lượt 3; 3; 5 | 0 fail; U=2 |
| QU | `clarification` | 2/2 | 100,00% | 4,17% | 2 / 44 / 2 | 0 fail |
| QU | `invalid_plan` pass | 46/46 | 100,00% | 95,83% | 46 / 0 / 2 | 0 invalid plan |
| QU | Quan hệ raw → validated → planned (micro) | P 38/38→48/48→48/48; R 38/48→48/48→48/49; F1 76/86→96/96→96/97 | P 100%; R 79,17%→100%→97,96%; F1 88,37%→100%→98,97% | — | 46 ca / 0 / 2 | raw→validated đổi 8 ca; validated→planned đổi 2 ca |
| QU | Mention name / binding ID micro | 43/43; 42/42 | 100% / 100% | — | 43 ca / 3 / 2 | TP=43/42, FP=0, FN=0; SD048 unresolved đúng |
| Retrieval | `retrieval_exact` | 46/46 | 100,00% | 95,83% | 46 / 0 / 2 | U: SD001, SD042 |
| Retrieval | `retrieval_status_match` | 46/46 | 100,00% | 95,83% | 46 / 0 / 2 | không mismatch |
| Retrieval | `path_set_exact` (không gồm action=count) | 42/42 | 100,00% | 87,50% | 42 / 4 / 2 | path TP52 FP0 FN0; 50 known + 2 uncertain |
| AG | `grounded_answer` | 36/45 | 80,00% | 75,00% | 45 / 0 / 3 | 9 fail: SD004, SD010, SD018, SD023, SD025, SD028, SD030, SD035, SD040 |
| AG | `unsupported_claims` pass | 37/45 | 82,22% | 77,08% | 45 / 0 / 3 | 8 fail (tỷ lệ fail 8/45 = 17,78%) |
| AG | `end_to_end` | 36/45 | 80,00% | 75,00% | 45 / 0 / 3 | outcome: success 36, incorrect 10, evaluation_error 2 |
| AG | Citation xác minh cấu trúc | 60/60 | 100,00% | — | 60 citation / 0 / 0 | 60/60 evidence claim gắn citation đúng; không phải thẩm định độc lập nội dung |
| AG | Claim / citation | 65 claim (60 evidence + 5 graph); 60 citation | — | — | 46 answer / 2 không answer | coverage: retrieved 52, supported 50, packed 52, answered 52, uncertain 2 |
| Người | Đánh giá thủ công / MOS | null / null | pending | — | 0 / 0 / 48 | **chưa có nhãn người; không tạo MOS** |
| Đồ thị | Precision độc lập | null / null | pending | — | 0 / 0 / 472 | 472 cạnh (450 overall + 22 rare), 0 nhãn |

- **Multi-hop (8 ca):** QU semantic exact 8/8, ordered_plan 8/8, direction 8/8, retrieval_exact 8/8, nhưng grounded_answer và end_to_end chỉ **4/8 = 50%**; 4 ca fail là SD023, SD025, SD028, SD030. Hiểu câu hỏi và truy xuất đa bước đạt trên phần quan sát nhưng khâu sinh/kiểm chứng câu trả lời làm hỏng 4 ca.
- **Điểm cần nhấn mạnh:** kết quả **không phải PASS toàn diện** — QU/Retrieval còn 3/2 ca unobserved; AG có 9 ca fail trên 45 ca quan sát; chưa có nhãn người/MOS và Precision đồ thị độc lập.

## 3. Hiệu năng và so sánh lịch sử

**Hiệu năng run hiện tại (46 ca observed, 2 ca unobserved):**

- Latency end-to-end (evaluator): tổng **187,751203 s**, trung bình **4,081548 s**, median **3,256459 s**, P95 **7,478537 s**, min **1,554375 s**, max **10,206169 s**, stdev mẫu 1,862802 s. Tổng wall time cả lượt 190,343 s. Ca SD002 (10,206 s) gồm cold/warm-up model call và không bị loại bỏ.
- Model calls: **87** (trung bình 1,891304; median 2; P95 4). Token: input **62.033**, output **7.290**, tổng **69.323** (tổng theo 46 ca). Trong đó theo stage: understanding 49 calls/23.319 input/5.407 output; answer 38 calls/38.714 input/1.883 output; 3 lượt understanding + 3 lượt answer đến từ prefix của ca session.
- Stage latency median: understanding 2.210,254 ms; linking 1,818 ms; planning 0,537 ms; compilation 0,170 ms; retrieval 39,959 ms (observed 40, 6 ca không có bước retrieval + 2 ca lỗi); evidence bundle 5,137 ms; context pack 169,423 ms; answer generation 932,532 ms (P95 4.173,764 ms).

**So sánh với `results/ag914_development.json` (cùng fixture 48 ca; không chạy lại baseline):**

- `semantic_exact` giữ nguyên 45/45 observed (45/48 = 93,75%); `retrieval_exact` giữ nguyên 46/46 observed (46/48 = 95,83%); các check QU còn lại không đổi.
- `grounded_answer` giảm từ 43/43 = 100% observed (43/48 = 89,58%) xuống 36/45 = 80,00% observed (36/48 = 75,00%): **−20,00 pp observed / −14,58 pp trên 48 ca**. `unsupported_claims` pass giảm 43/43 → 37/45 (100% → 82,22%). `end_to_end` giảm 42/42 = 100% observed (42/48 = 87,50%) xuống 36/45 = 80,00% (36/48 = 75,00%): **−20,00 pp observed / −12,50 pp trên 48 ca**. Outcome lịch sử: success 41 + expected_unsupported 1; hiện tại: success 36, incorrect 10, evaluation_error 2.
- Theo ca: **36 ca giữ nguyên pass/fail**, **8 ca suy giảm** (SD004, SD018, SD023, SD025, SD028, SD030, SD035, SD040), **2 ca cải thiện** (SD037, SD039), **2 ca đổi trạng thái/check nhưng không đổi pass tổng** (SD010, SD036) — tổng 12 ca thay đổi. Đã lưu **20 ví dụ trước/sau tiếng Việt** đủ nhóm trong `historical_comparison.json` → `examples_vi`.
- Hiệu năng: median latency 3,312725 s → 3,256459 s (−0,056 s); P95 6,194996 s → 7,478537 s (+1,284 s); model calls 49 → 87 (+38); input token 23.319 → 62.033 (+38.714); output token 5.366 → 7.290 (+1.924); tổng token 28.685 → 69.323 (+40.638). Phương thức trả lời lịch sử deterministic 46/46; hiện tại model 34 + hybrid 1 + deterministic 11. Chi phí hiện tại gần mốc `remediation_913` (87 calls; input 61.881; output 7.120; median 7,703 s; P95 13,554 s) hơn mốc `ag914`.
- Artifact lịch sử chạy revision `fa5b86d3...`; working tree hiện tại `11fdbf74...` dirty. Chênh lệch phản ánh khác biệt giữa working tree và artifact lưu sẵn, không quy kết một nguyên nhân đơn lẻ.

## 4. Lỗi, ngoại lệ và trạng thái pending

- **Evaluation error (2 ca):** SD001, SD042 — `Reference mismatch: SDxxx`; 14 check unobserved; không có answer.
- **Không fail nhưng unobserved (1 ca):** SD036 (aggregation) — outcome `incorrect_or_incomplete`, các check `ranking`, `grounded_answer`, `unsupported_claims`, `end_to_end` unobserved; review ghi "Chưa có số liệu đã xác minh cho chỉ số và phạm vi này.".
- **Nhóm grounded/unsupported fail (9 ca):**
  - `incorrect directed claim or citation`: 24 lượt ghi nhận `failures` + 24 lượt tương ứng `unsupported` trên 6 ca SD004 (3), SD018 (7), SD023 (6), SD025 (4), SD028 (2), SD030 (2); có review prose độc lập.
  - `missing evidence scope qualification`: SD010 (1 failure; `unsupported_claims` pass).
  - `present-day validity overstated`: SD040 (1 failure + 1 unsupported).
  - `factual claims on a non-factual outcome`: SD035 (1 unsupported).
- **Backend regression fail (5/795):** 4 test `test_chatbot_answers_live.py::test_answer_against_independent_reference` ([06A], [N10], [U08], [U11]) với `undisclosed omission` / `present-day validity overstated`; 1 test `test_chatbot_understanding_live.py::test_live_network_requests[...k_core]` với `expected_label=None` khác `"Organization"`. Không sửa test và không chạy lại các fail này.
- **Precision đồ thị — pending/có cảnh báo snapshot:** mẫu 472 cạnh (450 overall + 22 rare_supplement; manifest generated 2026-11-11, evaluation_population 1060, `independent_precision=null`), **0/472 cạnh có nhãn**. Kiểm tra với snapshot hiện tại: **463/472** `edge_id` tồn tại và khớp relation/source/target ở các cạnh hiện có; **9/472 không tìm thấy** (5 overall, 4 rare_supplement; chi tiết trong `Graph_Precision_Review.xlsx`, sheet Summary/Instructions). Manifest không ghi snapshot digest; vì vậy không xác nhận mẫu khớp hoàn toàn snapshot hiện tại. Precision numerator/denominator/% và Wilson 95% CI để **pending/null**, không suy rộng; mẫu overall 450 là mẫu xác suất đơn giản, rare 22 không phải mẫu ngẫu nhiên.
- **Đánh giá thủ công/MOS:** **pending**, 0/48 ca có nhãn, mọi điểm/MOS để null; không tự điền nhãn hoặc tạo điểm thay thế.

## 5. Danh sách 15 artifact bàn giao

Tất cả nằm trong `results/final_evaluation/20261220_112112/`:

| # | Artifact | Nội dung / trạng thái |
|---:|---|---|
| 1 | `FINAL_EVALUATION_REPORT.md` | Báo cáo cuối cùng (file này) |
| 2 | `REPORT_READY_METRICS.md` | Chỉ số sẵn sàng cho báo cáo, mục 6.1–6.8 tiếng Việt |
| 3 | `environment.json` | Môi trường, hardware, model, Neo4j, snapshot, git, hash file |
| 4 | `benchmark_results.json` | Kết quả đầy đủ 48 ca của lượt live chính thức |
| 5 | `benchmark_trace.json` | Trace 48 ca (understanding/plan/paths/answer/instrumentation) |
| 6 | `qu_metrics.json` | Chỉ số QU, raw→validated→planned, mention/linking, theo nhóm, per-case |
| 7 | `retrieval_metrics.json` | Chỉ số truy xuất, path/status, theo nhóm/action, chi tiết ca |
| 8 | `ag_metrics.json` | Grounding, claim/citation, cấu trúc vs người, pending human |
| 9 | `performance_metrics.json` | Latency, stage, calls, token, theo nhóm, accounting |
| 10 | `historical_comparison.json` | So sánh `ag914` theo chỉ số/ca, 20 ví dụ trước/sau tiếng Việt, hiệu năng |
| 11 | `error_analysis.json` | Outcome, fail theo check, tín hiệu lỗi, danh sách ca, backend XML tóm tắt |
| 12 | `Chatbot_Final_Evaluation.xlsx` | 9 sheet: Summary, Questions, QU_Details, Retrieval, AG_Comparison, Citations, Performance, Error_Analysis, Human_Review (nhãn người để trống) |
| 13 | `Graph_Precision_Review.xlsx` | Instructions, Main_Sample (450), Rare_Relations (22), Summary (dropdown, error category, Wilson CI, pending), Evidence_Details |
| 14 | `backend_regression.xml` | JUnit backend regression một lượt sau benchmark: 795 test, 790 pass, 5 fail, 0 skip |
| 15 | `evaluation_manifest.json` | Manifest hash/kích thước/trạng thái artifact, kiểm tra và blockers |

Thư mục phụ trợ: `inputs/` (fixture/manifest copy, `input_integrity.json`), `tools/` (script chuẩn bị input, benchmark một lượt wrapper, phân tích metrics, tạo workbook, kiểm tra/manifest), `vendor/` (`openpyxl 3.1.5` cục bộ), `working_tree_changes.patch`, `partial_rows.jsonl`, `partial_traces.jsonl`, log tiến độ/benchmark/regression.

## 6. Kiểm chứng thủ công, giới hạn và blockers

**Lệnh kiểm chứng nhanh (PowerShell, từ thư mục gốc dự án):**

```powershell
$run = "results\final_evaluation\20261220_112112"
Get-ChildItem $run | Sort-Object Name | Select-Object Name, Length
Get-Content "$run\benchmark_progress.log" -Tail 6
.\.venv\Scripts\python.exe -c "import json; d=json.load(open(r'$run\benchmark_results.json',encoding='utf-8')); print(len(d['rows']), d['aggregate']['outcomes'])"
.\.venv\Scripts\python.exe -c "import xml.etree.ElementTree as ET; r=ET.parse(r'$run\backend_regression.xml').getroot(); s=next(r.iter('testsuite')); print(s.attrib)"
```

Mở `Chatbot_Final_Evaluation.xlsx` và `Graph_Precision_Review.xlsx` bằng Excel để xem định dạng; các ô nhãn người/correct đang trống đúng trạng thái pending; khi nhập nhãn `correct=1/0` vào `Main_Sample`/`Rare_Relations`, bảng công thức ở sheet Summary sẽ tự tính Precision và Wilson 95% CI (hiện tại denominator=0 nên hiển thị `pending`).

**Giới hạn/blockers không được che giấu:**

1. 2 ca evaluation_error (SD001, SD042) và SD036 unobserved ở một số check; không suy diễn giá trị cho các ca này.
2. AG có 9 ca fail end-to-end trên 45 ca quan sát; đặc biệt 4/8 ca multi-hop fail ở khâu sinh/kiểm chứng dù QU và truy xuất multi-hop đạt 8/8.
3. Trường `snapshot_analytics_answers` đang bật trong working tree; một số ca như SD035 có câu trả lời analytics trong khi evaluator vẫn ghi nhận lỗi theo chuẩn fixture (ví dụ `factual claims on a non-factual outcome`) — cần xem xét khi xử lý production tiếp theo, không tự sửa trong đợt đánh giá này.
4. Chưa có nhãn đánh giá thủ công/MOS (0/48); chưa có Precision đồ thị độc lập (0/472 nhãn), thêm cảnh báo 9/472 cạnh không tìm thấy trong snapshot hiện tại và manifest mẫu không ghi snapshot digest.
5. Backend regression có 5 test fail (liệt kê ở mục 4); không sửa test và không chạy lại để tránh che giấu trạng thái thực.
6. Fixture gốc trong checkout có LF khác manifest CRLF; đợt đánh giá dùng bản copy khôi phục CRLF và manifest snapshot hash cập nhật trong run folder, không sửa file gốc; backend regression loại `tests/test_semantic_evaluation.py` theo lệnh hiện hành.
7. Chỉ chạy **một lượt** benchmark (`mode once`), không có stability/repeat hay nhiều seed; kết quả không đủ căn cứ để tuyên bố **PASS toàn diện**.
