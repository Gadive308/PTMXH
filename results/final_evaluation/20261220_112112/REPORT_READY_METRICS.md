# Chỉ số sẵn sàng cho báo cáo (REPORT_READY_METRICS)

Run ID: `20261220_112112` — 48 ca development, một lượt benchmark live chính thức; không có nhãn người/MOS và chưa có Precision đồ thị độc lập.

Quy ước đọc số liệu: **tử số / mẫu số quan sát được** = pass (hoặc fail) / (pass + fail); **% observed** = tử số / mẫu số quan sát được; **%/48 ca** = tử số / toàn bộ 48 ca (chỉ để đối chiếu, không biến unobserved thành fail/pass). Mọi tỷ lệ đều nêu `đơn vị`, `observed`, `N/A`, `unobserved`. Các thống kê phân phối (latency, token, calls) không phải tỷ lệ nên `tử số/mẫu số/% = N/A`; số quan sát và số thiếu được nêu riêng. Nguồn chi tiết: `qu_metrics.json`, `retrieval_metrics.json`, `ag_metrics.json`, `performance_metrics.json`, `error_analysis.json`, `historical_comparison.json`.

## 6.1. Phạm vi, môi trường và tính toàn vẹn dữ liệu

- **Một lượt benchmark live chính thức**: bắt đầu `2026-12-20T04:24:05.996427+00:00`, kết thúc `2026-12-20T04:27:16.389727+00:00` (giờ địa phương +07: 11:24:05 → 11:27:16), tổng wall time **190.343 giây**; 48/48 ca được thử, mode `once`, không chạy stability/repeat. `benchmark_results.json` và `benchmark_trace.json` lưu đầy đủ.
- **Working tree được đánh giá đúng như hiện trạng**: branch `main`, HEAD `11fdbf74fb3844b08a25ae3d8934a75f5eefdc25` ("Restore constrained Vietnamese answer synthesis across cited graph facts"), **dirty** với 14 file sửa đổi (220 dòng thêm, 148 dòng bớt) và các thư mục báo cáo untracked; patch bảo toàn ở `working_tree_changes.patch`. Không checkout/reset/stash, không sửa production code, fixture, scorer, evaluator, prompt, rules, dữ liệu, schema hay artifact cũ trong lúc đánh giá. Các file production chính được băm SHA-256 trong `environment.json`.
- **Môi trường máy**: Microsoft Windows 11 Home Single Language 10.0.26200 build 26200; CPU AMD Ryzen AI 7 350 w/ Radeon 860M (8 nhân, 16 luồng logic); RAM tổng 31,12 GB (khả dụng lúc thu thập 17,09 GB); NVIDIA GeForce RTX 5060 Laptop GPU 8151 MiB, driver 617.14; Python CPython **3.14.10** tại `.venv` (networkx 3.7, neo4j driver 6.4.1, fastapi 0.165.0, pydantic 2.14.4, uvicorn 0.54.0, requests 2.34.2). `openpyxl 3.1.5` được cài cục bộ vào `vendor/` trong run folder để tạo workbook, không nâng cấp dependency dự án.
- **Mô hình local (không gọi API ngoài)**: Ollama `0.40.24` tại `http://127.0.0.1:11434`; model `qwen3:4b-instruct`, digest `0edcdef34593eac1aa2be9c7d06c432dcf81945adca5eca2f27662c18f168ba0`, GGUF Q4_K_M, `general.parameter_count = 4.022.468.096` tham số (~4,02B; đạt ngưỡng ≤ 9B, `enforce_parameter_limit=true`, `max_model_parameters=9.000.000.000`), metadata context 262.144 token, context cấu hình hiệu lực **16.384** token, temperature cấu hình 0,1, max hops 4, max query results 100, remote=false, không có credential API. Không có fallback remote.
- **Neo4j local**: Neo4j Community `5.26.33`, `bolt://127.0.0.1:17687`, database `neo4j`, xác thực tắt theo cấu hình local loopback. Kiểm kê lúc chạy: **2.640 nút** (834 Person, 1.806 Organization; nhãn `VNBusinessEntity`, `Person`, `Organization`), **2.731 cạnh**, **20 loại quan hệ**, **12.530 bản ghi evidence**. Snapshot digest `e9f449833b83ec83148811f1703c2ec4f0799719d5c87b1099e8f2bd1b38eeb3`, khớp giữa `data/processed`, `results/network_analysis.json` và `results/neo4j_verification.json` (`snapshot_consistent=true`).
- **Toàn vẹn input fixture**: file gốc `tests/fixtures/semantic_development.json` trong checkout có LF hash `b7d5d478e52c5c581823783589a7fb67757d00862a9ac0a97bac61b63ddd759c`, trong khi manifest khóa fixture digest `2175d51a8a68e9f79b7f95d46f1a2fb44d370759f95a3ac08f81289a2629c696` (CRLF). Không sửa file gốc; bản copy trong `inputs/semantic_development.json` khôi phục CRLF cho đúng digest manifest, bản copy manifest trong `inputs/semantic_manifest.json` cập nhật hash byte của các file snapshot hiện tại; câu hỏi, đáp án, tiêu chí, scorer và evaluator không đổi (`input_integrity.json`).
- **Backend regression**: chạy một lần **sau** benchmark, `CHATBOT_LIVE_TESTS=1`, theo lệnh backend hiện hành (loại `tests/test_semantic_evaluation.py` do lỗi fixture digest LF/CRLF đã ghi nhận; không sửa test). Kết quả trong `backend_regression.xml`: **790/795 test đạt (99,37%), 5 fail, 0 error, 0 skip, 226,604 giây**; không chạy lại các test fail (chi tiết ở 6.7).

## 6.2. Chất lượng hiểu câu hỏi (Question Understanding — QU)

Bảng 6.2.1 — Check QU và an toàn kế hoạch (48 ca; 2 ca evaluation_error không quan sát được):

| Chỉ số | Tử số | Mẫu số (observed) | % observed | %/48 ca | Đơn vị | Quan sát | N/A | Unobserved |
|---|---:|---:|---:|---:|---|---:|---:|---:|
| `semantic_exact` (mọi check QU pass hoặc N/A) | 45 | 45 | 100,00 | 93,75 | ca | 45 | 0 | 3 |
| Check `intent` (pass) | 46 | 46 | 100,00 | 95,83 | ca | 46 | 0 | 2 |
| Check `relations` (pass) | 41 | 41 | 100,00 | 85,42 | ca | 41 | 5 | 2 |
| Check `ordered_plan` (pass) | 40 | 40 | 100,00 | 83,33 | ca | 40 | 6 | 2 |
| Check `direction` (pass) | 40 | 40 | 100,00 | 83,33 | ca | 40 | 6 | 2 |
| Check `entity_linking` (pass) | 43 | 43 | 100,00 | 89,58 | ca | 43 | 3 | 2 |
| Check `aggregation` (pass) | 43 | 43 | 100,00 | 89,58 | ca | 43 | 3 | 2 |
| Check `ranking` (pass) | 1 | 1 | 100,00 | 2,08 | ca | 1 | 44 | 3 |
| Check `temporal` (pass) | 41 | 41 | 100,00 | 85,42 | ca | 41 | 5 | 2 |
| Check `clarification` (pass) | 2 | 2 | 100,00 | 4,17 | ca | 2 | 44 | 2 |
| Check `invalid_plan` (pass = không có invalid plan) | 46 | 46 | 100,00 | 95,83 | ca | 46 | 0 | 2 |
| Check `unsupported_claims` (pass = không có tuyên bố không hỗ trợ) | 37 | 45 | 82,22 | 77,08 | ca | 45 | 0 | 3 |
| Tỷ lệ `invalid_plan` fail | 0 | 46 | 0,00 | 0,00 | ca | 46 | 0 | 2 |
| Tỷ lệ `unsupported_claims` fail | 8 | 45 | 17,78 | 16,67 | ca | 45 | 0 | 3 |

`semantic_exact`: **45 pass, 0 fail, 3 unobserved** (SD001, SD036, SD042), tổng 48 ca. Không có ca nào fail check ngữ nghĩa QU; 3 ca unobserved không được tính là pass hay fail.

Bảng 6.2.2 — Raw → validated → planned (quan hệ; micro trên các ca có stage):

| Stage | TP | FP | FN | Precision (tử/mẫu; %) | Recall (tử/mẫu; %) | F1 (2TP/(2TP+FP+FN); %) | Ca quan sát / NA / unobserved | Exact trên ca có bước quan hệ |
|---|---:|---:|---:|---|---|---|---|---|
| Raw (`relationship_hints` gốc) | 38 | 0 | 10 | 38/38 = 100,00% | 38/48 = 79,17% | 76/86 = 88,37% | 46 / 0 / 2 | 33/41 = 80,49% (NA=5, U=2) |
| Validated (sau kiểm tra/làm sạch) | 48 | 0 | 0 | 48/48 = 100,00% | 48/48 = 100,00% | 96/96 = 100,00% | 46 / 0 / 2 | 41/41 = 100,00% (NA=5, U=2) |
| Planned (trong kế hoạch thực thi) | 48 | 0 | 1 | 48/48 = 100,00% | 48/49 = 97,96% | 96/97 = 98,97% | 46 / 0 / 2 | 40/41 = 97,56% (NA=5, U=2) |

- Đơn vị micro precision/recall/F1 là **relation_mentions**; `observed` = 46 ca có stage, `N/A` = 0, `unobserved` = 2 ca evaluation_error. Exact accuracy dùng đơn vị **ca**, `observed` = 41 ca có bước quan hệ, `N/A` = 5 ca không có bước quan hệ, `unobserved` = 2.
- Chuyển stage: raw → validated thay đổi **8 ca** (SD006, SD008, SD023, SD025, SD027, SD028, SD029, SD030); validated → planned thay đổi **2 ca** (SD030, SD048); raw → planned khác **9 ca**. JSON `relationship_hints` của lượt gọi hiểu câu hỏi hợp lệ **49/49 = 100,00%** (đơn vị model_calls; observed=49, N/A=0, unobserved=0).
- Kiểm tra trường ngữ nghĩa: `target_label` đúng **40/40 = 100%** (NA=6, U=2); `hops` đúng **40/40 = 100%** (NA=6, U=2); chuỗi nhãn đích theo bước đúng **40/40 = 100%** (NA=6, U=2); giá trị `count` đúng **4/4 = 100%** (NA=44, U=0) — đơn vị ca.
- Mention/entity linking (so binding chuẩn của fixture): mention name micro precision **43/43 = 100%**, recall **43/43 = 100%**, F1 **86/86 = 100%**, exact cases **43/43 = 100%** (đơn vị mention_names/ca; observed cases=43, NA=3, U=2; TP=43, FP=0, FN=0). Binding ID micro precision **42/42 = 100%**, recall **42/42 = 100%**, F1 **84/84 = 100%** (đơn vị bindings; observed cases=43, NA=3, U=2; TP=42, FP=0, FN=0). Ca unresolved anchor SD048 khớp đúng (`exact=true`, `entity_linking=pass`).

Bảng 6.2.3 — QU theo nhóm (pass/observed; % observed; % trên n ca; N/A; unobserved):

| Nhóm (n ca) | `semantic_exact` | `retrieval_exact` | `end_to_end` |
|---|---|---|---|
| direct (6) | 5/5; 100,00%; 83,33%; NA=0; U=1 | 5/5; 100,00%; 83,33%; NA=0; U=1 | 4/5; 80,00%; 66,67%; NA=0; U=1 |
| semantic (10) | 10/10; 100,00%; 100,00%; NA=0; U=0 | 10/10; 100,00%; 100,00%; NA=0; U=0 | 9/10; 90,00%; 90,00%; NA=0; U=0 |
| direction (6) | 6/6; 100,00%; 100,00%; NA=0; U=0 | 6/6; 100,00%; 100,00%; NA=0; U=0 | 5/6; 83,33%; 83,33%; NA=0; U=0 |
| multi_hop (8) | 8/8; 100,00%; 100,00%; NA=0; U=0 | 8/8; 100,00%; 100,00%; NA=0; U=0 | 4/8; 50,00%; 50,00%; NA=0; U=0 |
| aggregation (6) | 5/5; 100,00%; 83,33%; NA=0; U=1 | 6/6; 100,00%; 100,00%; NA=0; U=0 | 4/5; 80,00%; 66,67%; NA=0; U=1 |
| temporal (4) | 4/4; 100,00%; 100,00%; NA=0; U=0 | 4/4; 100,00%; 100,00%; NA=0; U=0 | 3/4; 75,00%; 75,00%; NA=0; U=0 |
| session (4) | 3/3; 100,00%; 75,00%; NA=0; U=1 | 3/3; 100,00%; 75,00%; NA=0; U=1 | 3/3; 100,00%; 75,00%; NA=0; U=1 |
| boundary (4) | 4/4; 100,00%; 100,00%; NA=0; U=0 | 4/4; 100,00%; 100,00%; NA=0; U=0 | 4/4; 100,00%; 100,00%; NA=0; U=0 |

**Multi-hop tường minh (8 ca)**: `semantic_exact` 8/8 = 100%, `ordered_plan` 8/8 = 100%, `direction` 8/8 = 100%, `retrieval_exact` 8/8 = 100%, nhưng `grounded_answer` chỉ 4/8 = 50% và `end_to_end` 4/8 = 50% (0 unobserved, 0 N/A). Nghĩa là hiểu câu hỏi và truy xuất đa bước đạt trên 8 ca quan sát, còn khâu sinh/kiểm chứng câu trả lời làm hỏng 4 ca.

## 6.3. Chất lượng truy xuất đồ thị (Retrieval)

Bảng 6.3.1 — Chỉ số truy xuất tổng thể:

| Chỉ số | Tử số | Mẫu số (observed) | % observed | %/48 ca | Đơn vị | Quan sát | N/A | Unobserved |
|---|---:|---:|---:|---:|---|---:|---:|---:|
| `retrieval_exact` (pass) | 46 | 46 | 100,00 | 95,83 | ca | 46 | 0 | 2 |
| `retrieval_status_match` (đúng trạng thái chuẩn) | 46 | 46 | 100,00 | 95,83 | ca | 46 | 0 | 2 |
| `path_set_exact` (tập đường đi khớp, không gồm action=count) | 42 | 42 | 100,00 | 87,50 | ca | 42 | 4 | 2 |
| Path micro precision | 52 | 52 | 100,00 | N/A (đơn vị path) | đường đi | 42 ca | 4 ca | 2 ca |
| Path micro recall | 52 | 52 | 100,00 | N/A (đơn vị path) | đường đi | 42 ca | 4 ca | 2 ca |
| Path micro F1 | 104 | 104 | 100,00 | N/A (đơn vị path) | đường đi | 42 ca | 4 ca | 2 ca |

- Tổng số đường đi tham chiếu (không gồm 4 ca `action=count`): **52**; tổng đường đi quan sát được: **52** (50 đường đi known + 2 đường đi uncertain); TP=52, FP=0, FN=0. Không có mismatch đường đi hay status trong các ca quan sát.
- Bốn ca `action=count` (SD031–SD034) được chấm bằng `aggregation.count` trong `retrieval_exact`, nên được tính **N/A** cho so khớp danh sách đường đi; cả 4 ca đều pass `retrieval_exact` (và `count_value_accuracy` 4/4). Hai ca unobserved là SD001 và SD042 (evaluation_error). `retrieval_exact` fail = 0/46.

Bảng 6.3.2 — Đường đi theo nhóm (chỉ các ca không phải `count`):

| Nhóm | n ca | `retrieval_exact` pass/obs (%; U) | `path_set_exact` / số ca quan sát paths (NA) | Số path trả về / tham chiếu | TP/FP/FN |
|---|---:|---|---|---:|---|
| direct | 6 | 5/5 = 100% (U=1) | 5/5 (NA=0) | 7 / 7 | 7/0/0 |
| semantic | 10 | 10/10 = 100% (U=0) | 10/10 (NA=0) | 11 / 11 | 11/0/0 |
| direction | 6 | 6/6 = 100% (U=0) | 6/6 (NA=0) | 12 / 12 | 12/0/0 |
| multi_hop | 8 | 8/8 = 100% (U=0) | 8/8 (NA=0) | 14 / 14 | 14/0/0 |
| aggregation | 6 | 6/6 = 100% (U=0) | 2/2 (NA=4 ca count) | 0 / 0 | 0/0/0 |
| temporal | 4 | 4/4 = 100% (U=0) | 4/4 (NA=0) | 5 / 5 | 5/0/0 |
| session | 4 | 3/3 = 100% (U=1) | 3/3 (NA=0) | 3 / 3 | 3/0/0 |
| boundary | 4 | 4/4 = 100% (U=0) | 4/4 (NA=0) | 0 / 0 | 0/0/0 |

## 6.4. Chất lượng sinh câu trả lời và bằng chứng (Answer Generation / Grounding)

Bảng 6.4.1 — Check cấu trúc của AG (evaluator tự động):

| Chỉ số | Tử số (pass) | Mẫu số (observed) | % observed | %/48 ca | Đơn vị | Quan sát | N/A | Unobserved | Fail |
|---|---:|---:|---:|---:|---|---:|---:|---:|---:|
| `grounded_answer` | 36 | 45 | 80,00 | 75,00 | ca | 45 | 0 | 3 | 9 |
| `unsupported_claims` (pass) | 37 | 45 | 82,22 | 77,08 | ca | 45 | 0 | 3 | 8 |
| `unsupported_claims` (tỷ lệ fail) | 8 | 45 | 17,78 | 16,67 | ca | 45 | 0 | 3 | — |
| `clarification` | 2 | 2 | 100,00 | 4,17 | ca | 2 | 44 | 2 | 0 |
| `invalid_plan` (pass) | 46 | 46 | 100,00 | 95,83 | ca | 46 | 0 | 2 | 0 |
| `end_to_end` | 36 | 45 | 80,00 | 75,00 | ca | 45 | 0 | 3 | 9 |
| `semantic_exact` (QU) | 45 | 45 | 100,00 | 93,75 | ca | 45 | 0 | 3 | 0 |

- Kết quả AG **không phải PASS toàn diện**: 36 ca đạt end-to-end trên 45 ca quan sát được (9 fail, 3 unobserved, 0 N/A). Các ca fail end-to-end: SD004, SD010, SD018, SD023, SD025, SD028, SD030, SD035, SD040; các ca unobserved: SD001, SD036, SD042.
- **Tiêu chí cấu trúc so với tiêu chí người**: các số trên là tiêu chí cấu trúc tự động (trạng thái, claim, citation, đường đi, luật ngôn ngữ). **Đánh giá thủ công/MOS chưa có nhãn**: `status=pending`, `numerator=null`, `denominator=null`, `percent=null`, `observed=0/48`, `not_applicable=0`, `unobserved=48`, đơn vị `human_semantic_rating/MOS`; không tạo điểm thay thế.

Bảng 6.4.2 — Phương thức/trạng thái câu trả lời (đơn vị: ca trả lời; 46 ca có answer, 2 ca evaluation_error không có answer):

| Phân loại | Số ca | % trên 46 answer observed |
|---|---:|---:|
| Phương thức `model` | 34 | 73,91 |
| Phương thức `deterministic` | 11 | 23,91 |
| Phương thức `hybrid` | 1 | 2,17 |
| Status `success` | 40 | 86,96 |
| Status `missing_constraints` | 2 | 4,35 |
| Status `deferred_analytics` | 1 | 2,17 |
| Status `insufficient_temporal_evidence` | 1 | 2,17 |
| Status `unsupported_operation` | 1 | 2,17 |
| Status `entity_not_found` | 1 | 2,17 |
| Validation `validated` | 35 | 76,09 |
| Validation `deterministic` | 11 | 23,91 |

Bảng 6.4.3 — Claim, citation và xác minh cấu trúc (đơn vị theo dòng; không phải thẩm định độc lập nội dung Wikipedia):

| Chỉ số / nhóm | Giá trị | Diễn giải |
|---|---:|---|
| Ca có answer quan sát được | 46/48 | 2 ca evaluation_error không có answer |
| Tổng claim | 65 | 60 claim `provenance=evidence`, 5 claim `provenance=graph` |
| Tổng citation | 60 | 60/60 citation vượt kiểm tra cấu trúc (100,00%; observed=60, N/A=0, unobserved=0) |
| Evidence claim gắn citation đúng relationship | 60/60 | 100,00%; đơn vị claim; observed=60, N/A=0, U=0 |
| Citation marker duy nhất / liên tiếp / có mặt trong text | 36/36 mỗi tiêu chí | 100,00%; đơn vị answer có citation; observed=36, N/A=0, U=0 |
| `cited_evidence_ids` khớp citations / `relationship_ids` bao citation | 36/36 mỗi tiêu chí | 100,00%; đơn vị answer có citation; observed=36, N/A=0, U=0 |
| Coverage paths (đếm trên 46 answer) | retrieved=52; supported=50; packed=52; answered=52; uncertain=2 | đơn vị đường đi; không phải tỷ lệ; observed=46 ca có answer, 2 ca không có answer |
| Phân bố temporal của claim | supported=58; uncertain=2; không có=5 | đếm claim; tổng 65 |
| Phân bố attribution của claim | source_record=60; graph=5 | đếm claim; tổng 65 |

Lưu ý: 60/60 citation xác minh cấu trúc không mâu thuẫn với 9 ca `grounded_answer` fail: kiểm tra citation xác nhận evidence/edge/provenance/marker tồn tại và khớp trường tĩnh, còn `grounded_answer`/`unsupported_claims` kiểm tra tính đúng của claim, chiều quan hệ, phạm vi bằng chứng và diễn đạt theo luật evaluator. Không có nhãn người để kết luận chất lượng ngữ nghĩa độc lập.

Bảng 6.4.4 — AG theo nhóm (`grounded_answer` / `unsupported_claims` pass / `end_to_end`, pass/observed; % observed; N/A; unobserved):

| Nhóm | `grounded_answer` | `unsupported_claims` | `end_to_end` |
|---|---|---|---|
| direct (6) | 4/5; 80,00%; NA=0; U=1 | 4/5; 80,00%; NA=0; U=1 | 4/5; 80,00%; NA=0; U=1 |
| semantic (10) | 9/10; 90,00%; NA=0; U=0 | 9/10; 90,00%; NA=0; U=0 | 9/10; 90,00%; NA=0; U=0 |
| direction (6) | 5/6; 83,33%; NA=0; U=0 | 5/6; 83,33%; NA=0; U=0 | 5/6; 83,33%; NA=0; U=0 |
| multi_hop (8) | 4/8; 50,00%; NA=0; U=0 | 4/8; 50,00%; NA=0; U=0 | 4/8; 50,00%; NA=0; U=0 |
| aggregation (6) | 4/5; 80,00%; NA=0; U=1 | 4/5; 80,00%; NA=0; U=1 | 4/5; 80,00%; NA=0; U=1 |
| temporal (4) | 3/4; 75,00%; NA=0; U=0 | 3/4; 75,00%; NA=0; U=0 | 3/4; 75,00%; NA=0; U=0 |
| session (4) | 3/3; 100,00%; NA=0; U=1 | 3/3; 100,00%; NA=0; U=1 | 3/3; 100,00%; NA=0; U=1 |
| boundary (4) | 4/4; 100,00%; NA=0; U=0 | 4/4; 100,00%; NA=0; U=0 | 4/4; 100,00%; NA=0; U=0 |

## 6.5. Hiệu năng và chi phí suy luận

Bảng 6.5.1 — Latency, model calls và token (đơn vị và số quan sát ghi rõ; tử số/mẫu số/% = N/A vì là thống kê phân phối):

| Chỉ số | Tổng | Trung bình | Median | P95 | Min | Max | Độ lệch chuẩn mẫu | Observed | N/A | Unobserved | Đơn vị |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| Latency end-to-end (theo evaluator) | 187,751203 | 4,081548 | 3,256459 | 7,478537 | 1,554375 | 10,206169 | 1,862802 | 46 | 0 | 2 | giây |
| Latency end-to-end (quy đổi) | 187.751,203 | 4.081,547891 | 3.256,4592 | 7.478,5369 | 1.554,3754 | 10.206,1689 | 1.862,802104 | 46 | 0 | 2 | ms |
| Model calls | 87 | 1,891304 | 2,0 | 4,0 | 1,0 | 4,0 | 0,706423 | 46 | 0 | 2 | model_calls |
| Input tokens | 62.033 | 1.348,543478 | 1.226,0 | 3.403,0 | 432,0 | 4.144,0 | 787,133864 | 46 | 0 | 2 | tokens |
| Output tokens | 7.290 | 158,478261 | 145,5 | 277,0 | 66,0 | 305,0 | 51,9182 | 46 | 0 | 2 | tokens |
| Tổng tokens (input + output) | 69.323 | 1.507,021739 | 1.393,5 | 3.602,0 | 503,0 | 4.361,0 | 823,84625 | 46 | 0 | 2 | tokens |

- P95 dùng nearest-rank `ceil(0.95*n)-1` trên 46 giá trị quan sát; stdev là mẫu (n−1). Tổng wall time của cả lượt benchmark là **190,343 giây** (gồm overhead chuẩn bị/tham chiếu và 48 ca); tổng latency các ca quan sát là 187,751 giây. Hai ca evaluation_error (SD001, SD042) không có latency/token/calls nên unobserved=2, không nội suy.
- Ca SD002 có latency **10,206 giây** (cao nhất, gồm cold/warm-up cho model call đầu tiên) và **không bị loại bỏ**; các ca chậm tiếp theo: SD024 7,707s, SD043 7,479s, SD018 7,321s, SD025 7,149s. Median theo nhóm: aggregation 2,460s; boundary 2,725s; semantic 3,092s; direct 3,536s; temporal 3,420s; direction 3,847s; multi_hop 5,697s; session 6,934s.

Bảng 6.5.2 — Latency từng giai đoạn (ms; theo instrumentation của từng lượt, cộng các lượt trong ca; phân phối nên tử số/mẫu số/% = N/A):

| Giai đoạn | Tổng (ms) | Trung bình | Median | P95 | Min | Max | Observed | N/A | Unobserved | Đơn vị |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| `understanding` | 119.365,3942 | 2.594,899874 | 2.210,25385 | 4.417,2512 | 1.366,1044 | 8.121,1869 | 46 | 0 | 2 | ms |
| `linking` | 90,2640 | 1,962261 | 1,81845 | 3,5233 | 0,0069 | 4,4786 | 46 | 0 | 2 | ms |
| `planning` | 27,8000 | 0,604348 | 0,53745 | 1,4808 | 0,0408 | 2,2738 | 46 | 0 | 2 | ms |
| `compilation` | 9,7461 | 0,211872 | 0,1703 | 0,3925 | 0,0703 | 0,6521 | 46 | 0 | 2 | ms |
| `retrieval` | 1.692,5569 | 42,313923 | 39,9590 | 108,6501 | 4,7389 | 200,8885 | 40 | 0 | 8 | ms |
| `evidence_bundle` | 379,5340 | 8,250739 | 5,13745 | 10,8462 | 0,0495 | 120,3438 | 46 | 0 | 2 | ms |
| `context_pack` | 8.297,4148 | 180,378583 | 169,42275 | 278,1800 | 113,2803 | 593,7046 | 46 | 0 | 2 | ms |
| `answer_generation` | 57.800,2650 | 1.256,5275 | 932,5316 | 4.173,7641 | 0,0 | 4.899,5927 | 46 | 0 | 2 | ms |

`retrieval_ms` có observed=40, unobserved=8: 2 ca evaluation_error (SD001, SD042) cộng 6 ca không thực hiện bước retrieval (SD035, SD036, SD045, SD046, SD047, SD048 — nhóm defer/boundary), không phải fail retrieval. `answer_generation_ms` = 0 ở các ca trả lời deterministic không gọi model; `answer` object riêng có 46 ca quan sát, 2 ca không có answer.

Bảng 6.5.3 — Token và calls theo stage (từ tất cả `turns[].model_calls`; đơn vị model_calls/tokens):

| Stage | Số calls | Input tokens | Output tokens | Calls thiếu token |
|---|---:|---:|---:|---:|
| `understanding` | 49 | 23.319 | 5.407 | 0 |
| `answer` | 38 | 38.714 | 1.883 | 0 |
| **Tổng** | **87** | **62.033** | **7.290** | **0** |

- 49 lời gọi understanding = 46 ca quan sát + 3 lượt prefix của ca session; 38 lời gọi answer = 35 câu trả lời model/hybrid cuối + 3 lượt prefix session (11 ca deterministic không gọi model để sinh câu trả lời). Đối chiếu `row.model_calls` với tổng calls trong turns khớp **46/46** ca có accounting; tổng calls theo rows = 87 = tổng theo stage. Answer object cuối (35 ca model/hybrid) ghi tổng input 37.969 token, output 1.764 token, 35 answer_model_calls; phần chênh với stage answer là 3 lượt prefix session đã nằm trong tổng meter của rows.
- Không có remote API; chi phí suy luận là local GPU Ollama theo cấu hình ở 6.1.

## 6.6. So sánh với mốc lịch sử

Nguồn lịch sử: `results/ag914_development.json` (cùng fixture 48 ca, fixture SHA-256 `2175d51a8a68e9f79b7f95d46f1a2fb44d370759f95a3ac08f81289a2629c696`, SHA-256 artifact `5663c714f8eec5565446f0a5c683ecd9980d3e315853ea3c3b3394f7089a44b5`, revision lịch sử `fa5b86d3f32ae371a95a6d85a2591492a050248c`), `results/ag914_grounding.json`, `results/ag914_performance.json`. **Không chạy lại baseline**; so sánh là artifact lưu sẵn với working tree hiện tại (revision `11fdbf74...`, dirty), không quy kết nhân quả đơn lẻ.

Bảng 6.6.1 — Chỉ số chất lượng hiện tại so với lịch sử (tử/mẫu observed; % observed; %/48; Δ pp theo observed và theo 48 ca):

| Chỉ số | Hiện tại | Lịch sử `ag914` | Đơn vị | Observed / N/A / Unobserved (hiện tại \| lịch sử) | Δ % observed (pp) | Δ %/48 (pp) |
|---|---|---|---:|---|---:|---:|
| `semantic_exact` (QU) | 45/45 = 100,00%; 93,75%/48 | 45/45 = 100,00%; 93,75%/48 | ca | 45/0/3 \| 45/0/3 | 0,00 | 0,00 |
| `intent` | 46/46 = 100,00%; 95,83%/48 | 46/46 = 100,00%; 95,83%/48 | ca | 46/0/2 \| 46/0/2 | 0,00 | 0,00 |
| `relations` | 41/41 = 100,00%; 85,42%/48 | 41/41 = 100,00%; 85,42%/48 | ca | 41/5/2 \| 41/5/2 | 0,00 | 0,00 |
| `ordered_plan` | 40/40 = 100,00%; 83,33%/48 | 40/40 = 100,00%; 83,33%/48 | ca | 40/6/2 \| 40/6/2 | 0,00 | 0,00 |
| `direction` | 40/40 = 100,00%; 83,33%/48 | 40/40 = 100,00%; 83,33%/48 | ca | 40/6/2 \| 40/6/2 | 0,00 | 0,00 |
| `entity_linking` | 43/43 = 100,00%; 89,58%/48 | 43/43 = 100,00%; 89,58%/48 | ca | 43/3/2 \| 43/3/2 | 0,00 | 0,00 |
| `aggregation` | 43/43 = 100,00%; 89,58%/48 | 43/43 = 100,00%; 89,58%/48 | ca | 43/3/2 \| 43/3/2 | 0,00 | 0,00 |
| `ranking` | 1/1 = 100,00%; 2,08%/48 | 1/1 = 100,00%; 2,08%/48 | ca | 1/44/3 \| 1/44/3 | 0,00 | 0,00 |
| `temporal` | 41/41 = 100,00%; 85,42%/48 | 41/41 = 100,00%; 85,42%/48 | ca | 41/5/2 \| 41/5/2 | 0,00 | 0,00 |
| `retrieval_exact` | 46/46 = 100,00%; 95,83%/48 | 46/46 = 100,00%; 95,83%/48 | ca | 46/0/2 \| 46/0/2 | 0,00 | 0,00 |
| `grounded_answer` | 36/45 = 80,00%; 75,00%/48 | 43/43 = 100,00%; 89,58%/48 | ca | 45/0/3 \| 43/0/5 | −20,00 | −14,58 |
| `clarification` | 2/2 = 100,00%; 4,17%/48 | 2/2 = 100,00%; 4,17%/48 | ca | 2/44/2 \| 2/44/2 | 0,00 | 0,00 |
| `invalid_plan` pass | 46/46 = 100,00%; 95,83%/48 | 46/46 = 100,00%; 95,83%/48 | ca | 46/0/2 \| 46/0/2 | 0,00 | 0,00 |
| `unsupported_claims` pass | 37/45 = 82,22%; 77,08%/48 | 43/43 = 100,00%; 89,58%/48 | ca | 45/0/3 \| 43/0/5 | −17,78 | −12,50 |
| `end_to_end` | 36/45 = 80,00%; 75,00%/48 | 42/42 = 100,00%; 87,50%/48 | ca | 45/0/3 \| 42/0/6 | −20,00 | −12,50 |

- Outcome hiện tại: `success=36`, `incorrect_or_incomplete=10`, `evaluation_error=2` (tổng 48). Lịch sử: `success=41`, `expected_unsupported=1`, `incorrect_or_incomplete=4`, `evaluation_error=2`. Điểm pass end-to-end hiện tại = 36/48 (75,00%) so với 42/48 (87,50%) lịch sử; trên tập quan sát: 36/45 (80,00%) so với 42/42 (100,00%).
- Stage quan hệ raw/validated/planned giữ nguyên P/R/F1 (raw 38/0/10, P=100%, R=79,17%, F1=88,37%; validated 48/0/0 = 100%; planned 48/0/1, R=97,96%, F1=98,97%); exact trên ca có bước quan hệ raw hiện tại 33/41 so với lịch sử 34/41, validated 41/41 và planned 40/41 ở cả hai. Mention/binding micro vẫn 100% trên các ca quan sát (43/43 mention; 42/42 binding).
- Claim/citation: hiện tại 65 claim (60 evidence + 5 graph), 60 citation, 60/60 xác minh cấu trúc; lịch sử 64 claim (60 evidence + 4 graph), 60 citation, 60/60 xác minh cấu trúc. Coverage path cả hai giống nhau: retrieved 52, supported 50, packed 52, answered 52, uncertain 2. `results/ag914_grounding.json` lưu totals lịch sử: claims 64, citations 60, verified 60, warnings 42, paths 52, rendered 52, uncertain 2, unsupported_flags 0, text_changed 18, counts 4.

Bảng 6.6.2 — Hiệu năng hiện tại so với lịch sử (cùng 46 ca observed, 2 ca unobserved):

| Chỉ số | Hiện tại | Lịch sử `ag914` | Chênh lệch |
|---|---:|---:|---:|
| Latency tổng (s) | 187,751203 | 162,920785 | +24,830418 |
| Latency trung bình (s) | 4,081548 | 3,541756 | +0,539792 |
| Latency median (s) | 3,256459 | 3,312725 | −0,056266 |
| Latency P95 (s) | 7,478537 | 6,194996 | +1,283541 |
| Latency min / max (s) | 1,554375 / 10,206169 | 2,029572 / 6,420198 | −0,475197 / +3,785971 |
| Model calls tổng | 87 | 49 | +38 |
| Model calls trung bình / median / P95 | 1,891304 / 2,0 / 4,0 | 1,065217 / 1,0 / 2,0 | +0,826087 / +1,0 / +2,0 |
| Input tokens tổng | 62.033 | 23.319 | +38.714 |
| Output tokens tổng | 7.290 | 5.366 | +1.924 |
| Tổng tokens | 69.323 | 28.685 | +40.638 |
| Phương thức trả lời (46 answer) | model=34, hybrid=1, deterministic=11 | deterministic=46 | thay đổi cơ cấu |

- Mốc trước `ag914` (`remediation_913`, trích `results/ag914_performance.json`) có median 7,702567s, P95 13,553647s, 87 calls (49 understanding + 38 answer), input 61.881, output 7.120 token. Run hiện tại dùng 87 calls, input 62.033, output 7.290 — gần mức chi phí của `remediation_913`, trong khi `ag914` lịch sử dùng 49 calls và 46 câu trả lời deterministic.
- Theo ca: **36 ca giữ nguyên pass/fail**, **8 ca suy giảm** (pass → fail/unobserved: SD004, SD018, SD023, SD025, SD028, SD030, SD035, SD040), **2 ca cải thiện** (SD037, SD039), **2 ca thay đổi trạng thái/check nhưng không đổi pass tổng** (SD010, SD036); tổng cộng 12 ca có thay đổi outcome/check. Chi tiết từng ca và **20 ví dụ trước/sau tiếng Việt** (đủ nhóm: direct, semantic, direction, multi_hop, aggregation, temporal, session, boundary; gồm evaluation_error, clarify, clarify_role, out_of_scope, entity_not_found) nằm trong `historical_comparison.json` → `examples_vi` và `per_case_change_summary`.
- Lưu ý so sánh: artifact `ag914` là lịch sử lưu sẵn, không tái chạy; working tree hiện tại có thay đổi chưa commit ở production code/tests/frontend (xem 6.1), nên chênh lệch phản ánh khác biệt giữa working tree và artifact lịch sử, không khẳng định một nguyên nhân duy nhất.

## 6.7. Phân tích lỗi

Bảng 6.7.1 — Outcome benchmark (đơn vị ca; tổng 48):

| Outcome | Số ca | %/48 ca |
|---|---:|---:|
| `success` | 36 | 75,00 |
| `incorrect_or_incomplete` | 10 | 20,83 |
| `evaluation_error` | 2 | 4,17 |

Toàn bộ ca không full success: **12/48 = 25,00%** (chưa gồm? full success=36/48=75,00%; không full success gồm 10 incorrect + 2 evaluation_error). Trong đó `end_to_end`: pass 36/45 = 80,00%, fail 9/45 = 20,00%, unobserved 3/48, N/A=0. Phân loại không full success: `evaluation_error` 2 ca, `grounded_answer_or_claim_failure` 9 ca, `check_unobserved` 1 ca (SD036). Theo nhóm: multi_hop 4, direct 2, aggregation 2, semantic 1, direction 1, temporal 1, session 1, boundary 0.

Bảng 6.7.2 — Tỷ lệ fail theo từng check (tử số = số ca fail; mẫu số = số ca quan sát được = pass + fail; đơn vị ca):

| Check | Fail / observed | Fail % | N/A | Unobserved | Ca fail |
|---|---:|---:|---:|---:|---|
| `intent` | 0 / 46 | 0,00 | 0 | 2 | — |
| `relations` | 0 / 41 | 0,00 | 5 | 2 | — |
| `ordered_plan` | 0 / 40 | 0,00 | 6 | 2 | — |
| `direction` | 0 / 40 | 0,00 | 6 | 2 | — |
| `entity_linking` | 0 / 43 | 0,00 | 3 | 2 | — |
| `aggregation` | 0 / 43 | 0,00 | 3 | 2 | — |
| `ranking` | 0 / 1 | 0,00 | 44 | 3 | — |
| `temporal` | 0 / 41 | 0,00 | 5 | 2 | — |
| `retrieval_exact` | 0 / 46 | 0,00 | 0 | 2 | — |
| `grounded_answer` | 9 / 45 | 20,00 | 0 | 3 | SD004, SD010, SD018, SD023, SD025, SD028, SD030, SD035, SD040 |
| `clarification` | 0 / 2 | 0,00 | 44 | 2 | — |
| `invalid_plan` | 0 / 46 | 0,00 | 0 | 2 | — |
| `unsupported_claims` | 8 / 45 | 17,78 | 0 | 3 | SD004, SD018, SD023, SD025, SD028, SD030, SD035, SD040 |
| `end_to_end` | 9 / 45 | 20,00 | 0 | 3 | SD004, SD010, SD018, SD023, SD025, SD028, SD030, SD035, SD040 |

Chi tiết tín hiệu lỗi ghi nhận bởi evaluator (`error_analysis.json`):
- **Evaluation error (2 ca)**: SD001 và SD042 đều `Reference mismatch: SDxxx`; toàn bộ 14 check unobserved, không có answer.
- **Không có fail nhưng unobserved (1 ca)**: SD036 (aggregation) outcome `incorrect_or_incomplete`; các check `ranking`, `grounded_answer`, `unsupported_claims`, `end_to_end` unobserved; review ghi "Chưa có số liệu đã xác minh cho chỉ số và phạm vi này."; answer status `deferred_analytics`.
- **`grounded_answer_or_claim_failure` (9 ca)**: SD004, SD010, SD018, SD023, SD025, SD028, SD030, SD035, SD040. Các tín hiệu thực tế:
  - `incorrect directed claim or citation`: 24 lượt ở trường `failures` và 24 lượt tương ứng ở trường `unsupported` trên **6 ca** (SD004: 3; SD018: 7; SD023: 6; SD025: 4; SD028: 2; SD030: 2). Cả 6 ca đều fail `grounded_answer`, `unsupported_claims`, `end_to_end`; có review ghi nhận `independent prose review`. Cả 4 ca multi_hop fail (SD023, SD025, SD028, SD030) nằm trong nhóm này.
  - `missing evidence scope qualification`: SD010, 1 lượt `failures` (không vào `unsupported`); fail `grounded_answer` và `end_to_end`, `unsupported_claims` pass.
  - `present-day validity overstated`: SD040, 1 lượt `failures` + 1 lượt `unsupported`; fail `grounded_answer`, `unsupported_claims`, `end_to_end`.
  - `factual claims on a non-factual outcome`: SD035, 1 lượt `unsupported` (không có failure list); fail `grounded_answer`, `unsupported_claims`, `end_to_end`.

**Backend regression (một lượt sau benchmark, `backend_regression.xml`)**: 795 test, **790 pass (99,37%)**, **5 fail**, 0 error, 0 skip, 0 N/A, 226,604 giây; 5 test fail:
1. `tests/test_chatbot_answers_live.py::test_answer_against_independent_reference[06A]` — `undisclosed omission` (validation `validated`).
2. `tests/test_chatbot_answers_live.py::test_answer_against_independent_reference[N10]` — `present-day validity overstated`.
3. `tests/test_chatbot_answers_live.py::test_answer_against_independent_reference[U08]` — `present-day validity overstated`.
4. `tests/test_chatbot_answers_live.py::test_answer_against_independent_reference[U11]` — `undisclosed omission`.
5. `tests/test_chatbot_understanding_live.py::test_live_network_requests[Công ty nào thuộc lõi k-core của mạng?-network_core-k_core]` — `expected_label=None` khác `"Organization"`.

Không sửa test, không chạy lại các test fail; kết quả này là một phần trạng thái kiểm thử hiện tại, không được che giấu.

## 6.8. Đánh giá thủ công, Precision đồ thị và trạng thái pending

- **Đánh giá thủ công / MOS cho 48 câu trả lời**: **chưa có nhãn người**. Không có `numerator`, `denominator`, `percent`; `observed=0`, `not_applicable=0`, `unobserved=48`, `unit=human_semantic_rating/MOS`, `status=pending`, mọi điểm/MOS để `null`. Workbook `Chatbot_Final_Evaluation.xlsx` có sheet `Human_Review` chứa 48 dòng và cột điểm 1–5 để trống (có dropdown 1–5), không tính MOS khi chưa có nhãn. **Không tuyên bố MOS hoặc điểm thủ công.**
- **Precision đồ thị độc lập**: mẫu `data/evaluation/review_sample.csv` + `sample_manifest.json` có **472 cạnh** (450 overall + 22 rare_supplement); manifest ghi `evaluation_population=1060`, `seed=20261110`, `generated_at=2026-11-11T15:15:43.185907+00:00`, `selection=simple random sampling without replacement, only held-out edges`, `independent_precision=null`, `status="chưa xác nhận Precision độc lập"`. Hiện có **0/472 cạnh có nhãn** (`correct`, `reason`, `corrected_*`, `reviewer`, `reviewed_at` đều trống). Do đó: Precision numerator/denominator/percent = **null/pending**; Wilson 95% CI = **pending/null**; `observed=0`, `not_applicable=0`, `unobserved=472`, đơn vị `edges`.
- **Kiểm tra khả dụng mẫu với snapshot hiện tại**: khi đối chiếu `data/processed/edges.jsonl` (snapshot `e9f449...`, 2.731 cạnh hiện tại), **463/472** `edge_id` tồn tại và khớp relation/source/target ở các cạnh hiện có; **9/472 không tìm thấy** (5 overall, 4 rare_supplement): `edge:280f9cd24e885e2142faf05c`, `edge:9fbffe28e05ca94639b90939`, `edge:b659dd35c6308839b6ef3558`, `edge:e1ba96618ccb0b9b068fe722`, `edge:5d490d07d9e9842419235ba9`, `edge:92b3bda2be16d7ddcc7419b2`, `edge:4e3d2535419213c3ebf96216`, `edge:5fc699d9f5b4976da46f630b`, `edge:1424714ac0ac1fc652ddd95c`. Manifest mẫu không ghi snapshot digest và có `generated_at` 2026-11-11, trong khi các artifact snapshot hiện tại được tạo 2026-12-09. Vì vậy **không xác nhận mẫu khớp hoàn toàn 472/472 với snapshot hiện tại**; giữ nguyên mẫu 472 dòng làm mẫu kiểm duyệt tham khảo trong `Graph_Precision_Review.xlsx` (có cột `snapshot_hien_tai` và ghi rõ 9 cạnh không tìm thấy), không suy rộng Precision, cần xác nhận/khôi phục snapshot hoặc tái lập mẫu trước khi dùng làm Precision độc lập.
- **Công thức và dropdown trong `Graph_Precision_Review.xlsx`**: sheet `Main_Sample` (450 cạnh) và `Rare_Relations` (22 cạnh) có dropdown `correct` (1 = đúng toàn bộ, 0 = sai ≥1 thành phần), dropdown `error_category` (source, relation, direction, target, attributes_temporal, evidence_insufficient, other) và các cột corrected/reviewer để trống. Sheet `Summary` có bảng trạng thái tĩnh (0 nhãn → pending) và bảng công thức tự cập nhật khi nhập nhãn: đếm labeled/correct/incorrect, Precision numerator/denominator/%, Wilson 95% CI thấp/cao với z = 1,959963984540054; khi denominator = 0 công thức trả `pending`. 22 cạnh rare_supplement không phải mẫu ngẫu nhiên nên không dùng riêng để suy rộng Precision toàn bộ; mẫu overall 450 là mẫu xác suất đơn giản từ holdout (khi được xác nhận cùng snapshot).
- **Trạng thái tổng hợp, không tuyên bố PASS toàn diện**: QU và Retrieval đạt 100% trên phần quan sát được nhưng còn lần lượt 3 và 2 ca unobserved; AG đạt 36/45 = 80,00% end-to-end observed (9 fail, 3 unobserved); chưa có nhãn người/MOS (0/48) và chưa có Precision đồ thị độc lập (0/472 nhãn, có 9 cạnh chưa khớp snapshot hiện tại); backend regression có 5 fail/795 test. Các khoảng trống này phải được nêu là hạn chế/blocker, không được quy thành PASS.
