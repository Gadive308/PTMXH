# Kiểm toán có giới hạn đối với Answer Generation evaluator của VN BizGraph

**Run artifact:** `results/final_evaluation/20261220_112112/` · **Ngày audit:** 2026-12-20T06:11:32.350502+00:00 · **Audit version:** 1.0

> **Tuyên bố phạm vi và đạo đức đánh giá:** Đây là **kiểm toán kỹ thuật** dựa trên artifact đã có, **không phải nhãn đánh giá thủ công của con người**, không tạo MOS/nhãn người, không thay đổi điểm benchmark chính thức, không chạy lại benchmark, không gọi model, không truy cập holdout, không sửa production code/evaluator/fixture/scoring criteria/LaTeX và không thực hiện thay đổi Git. Kết luận có tính chất chẩn đoán evaluator, không mặc định evaluator sai và không mặc định AG đúng.

## 1. Tóm tắt điều hành

- Đã đọc mã evaluator (`scripts/semantic_scoring.py`, `scripts/evaluate_chatbot_answers.py`, `scripts/evaluate_semantic_understanding.py`, `src/vnbizgraph/chatbot/answers.py`, `analytics.py`, `orchestrator.py`, `config.py`) và đối chiếu toàn bộ artifact của 48 ca development: `benchmark_results.json`, `benchmark_trace.json`, fixture, processed nodes/edges/evidence, `network_analysis.json`, `node_metrics.json`, `ag914_development.json` và `qu_metrics.json`.

- **Outcome chính thức 48 ca:** {"evaluation_error": 2, "success": 36, "incorrect_or_incomplete": 10}. **12 ca không full success:** 10 `incorrect_or_incomplete` + 2 `evaluation_error` (SD001, SD042 — không có answer để chẩn đoán AG); 9 ca fail check AG (`grounded_answer`, `unsupported_claims`, `end_to_end`) và 1 ca không có fail nhưng unobserved (SD036).

- **Kết luận chính về 9 ca fail + SD036:**

| Nhóm phát hiện | Ca | Kết luận kiểm toán |
|---|---|---|
| Ứng viên false negative do evaluator phụ thuộc chuỗi con/cấu trúc câu | SD004, SD018, SD023, SD025, SD028, SD030 | 6 ca chỉ trượt điều kiện `claim.text in answer.text`; 5 ca tương đương ngữ nghĩa rõ (SD004, SD018, SD023, SD025, SD028), SD030 tương đương có điều kiện vì mơ hồ gắn chủ ngữ ở chặng 2. Không có citation error hay sai edge/hướng ở 6 ca. |
| Thiếu cảnh báo phạm vi — evaluator fail có căn cứ tiêu chí | SD010 | Sự kiện mua lại RWE IT Slovakia năm 2014 đúng evidence; câu trả lời thiếu cảnh báo 'RWE IT Slovakia là IT Business Unit của RWE' (scope_terms). Không phải sai dữ kiện; là Missing qualification. |
| Lệch fixture/cấu hình analytics | SD035 | Câu trả lời Top 5 PageRank khớp 100% `network_analysis.json`; fixture lịch sử vẫn khóa `defer_analytics` trong khi working tree bật snapshot analytics. Primary Configuration mismatch, không phải sai dữ liệu. |
| Evaluator limitation + thiếu cảnh báo thời gian một phần | SD040 | Văn bản nói 'Đồ thị ghi nhận một khả năng' và '(tại thời điểm nguồn ghi nhận)', không khẳng định hiện tại; evaluator fail vì `qualifications=[]` và thiếu literal 'hiện nay'. Không có sai dữ kiện; câu trả lời vẫn thiếu mốc 2004–2016/câu nói rõ chưa xác nhận hiện nay. |
| Evaluator không cho phán quyết đầy đủ (unobserved) | SD036 | Không có check fail; 4 check unobserved do `observe()` bỏ `degree_definition` và `audit_prose()` không whitelist thông điệp deferred của analytics. Status `deferred_analytics`, không factual claim, đúng expected; là Evaluator limitation + Configuration mismatch. |
| Không đủ bằng chứng đánh giá AG | SD001, SD042 | Evaluation_error `Reference mismatch: SDxxx` trước khi sinh câu trả lời; toàn bộ 14 check unobserved; không có answer/claim/citation. |

- **Phân loại nguyên nhân (primary, 12 ca non-pass):** {"Insufficient evidence for judgment": 2, "Evaluator limitation": 8, "Missing qualification": 1, "Configuration mismatch": 1}. **Đa nhãn (primary+secondary, 12 ca):** {"Insufficient evidence for judgment": 2, "Evaluator limitation": 8, "Semantically equivalent paraphrase": 6, "Missing qualification": 2, "Configuration mismatch": 2}. Không có ca nào được xác nhận `Incorrect factual information` hay `Citation error` trong kiểm toán này.

- **Kiểm tra false positive trên 36 ca PASS:** Không phát hiện false positive nội dung chắc chắn so với edge/evidence hiện có. **21/36** ca sạch theo artifact; **15/36** ca (SD006, SD007, SD008, SD009, SD012, SD016, SD017, SD019, SD020, SD022, SD024, SD026, SD027, SD029, SD044) có **nguy cơ thiếu cảnh báo thời gian** (present-tense relation không nêu mốc dù edge temporal_status là lưu trữ/archived), nhưng đây là rủi ro tiềm ẩn cần người chấm, không phải false positive đã xác nhận. Toàn bộ PASS phụ thuộc tính đúng của đồ thị nền — Graph Precision vẫn **0/472 nhãn, pending**.

- **Không có thay đổi điểm benchmark, code, fixture hay Git.**

## 2. Nguồn artifact, phương pháp và giới hạn

**Artifact nguồn (SHA-256 đầy đủ trong `AG_ERROR_CLASSIFICATION.json` → `source_artifacts`):**

| File | Bytes / vai trò | SHA-256 (rút gọn 16 ký tự đầu) |
|---|---|---|
| benchmark_results.json | 616362 | 65910019842e8150… |
| benchmark_trace.json | 525369 | 2bf236d4444902eb… |
| inputs/semantic_development.json | 81270 | 2175d51a8a68e9f7… |
| tests/fixtures/semantic_development.json | 78316 | b7d5d478e52c5c58… |
| results/network_analysis.json | 186967 | 3347a5226cc7ec57… |
| results/node_metrics.json | 777057 | 29b8648bb648a7e8… |
| results/ag914_development.json | 467708 | 5663c714f8eec556… |
| scripts/evaluate_chatbot_answers.py | n/a | 85d1fe5fa04759c5… |
| scripts/semantic_scoring.py | n/a | 4e720e35ca12641d… |
| scripts/audit_qu_final.py | n/a | 736aeaf831b3a5e6… |
| src/vnbizgraph/chatbot/answers.py | n/a | b641e058c8ba48a1… |
| src/vnbizgraph/chatbot/analytics.py | n/a | 3a9079cd0c9b64de… |
| src/vnbizgraph/chatbot/orchestrator.py | n/a | cd5b65dc24875642… |
| src/vnbizgraph/chatbot/config.py | n/a | 8cef5f5fcd6d8de1… |

**Phương pháp kiểm toán:**

1. Đọc mã nguồn evaluator và scorer để xác định chính xác các điều kiện boolean dẫn đến fail/unknown (không sửa code).
2. Trích xuất từng ca: câu hỏi, semantic kỳ vọng, Question Understanding, plan, retrieved paths, answer nguyên văn, claims, citation, coverage, evidence excerpt từ `data/processed/evidence.jsonl` và trạng thái thời gian của edge.
3. Tái lập bằng chương trình độc lập (không gọi evaluator/model/Neo4j) các điều kiện con của `validate_paths` cho từng claim để chỉ ra điều kiện nào thực sự sai; không dựa vào nhãn lỗi gộp.
4. Đối chiếu trực tiếp SD035 với `network_analysis.json` / `node_metrics.json` và diff cấu hình mặc định/dispatch hiện tại so với artifact lịch sử.
5. Đọc toàn bộ 36 câu trả lời PASS và soát dấu hiệu false positive (dữ kiện, hướng, citation, thời gian, đầy đủ, mơ hồ).
6. Không tạo nhãn người; mọi `primary_cause`/`secondary_causes` trong JSON/Excel/MD là **nhận định kiểm toán kỹ thuật** để người chấm độc lập xác nhận.

**Giới hạn:** Không truy cập holdout; không chạy lại benchmark/model; ground truth ngoài đồ thị chưa được xác minh (Graph Precision pending, 0/472 nhãn, 9 edge_id mẫu không tìm thấy trong snapshot hiện tại); các ca SD030, SD040, SD010 vẫn cần phán quyết của người về chuẩn chấp nhận ngôn ngữ/cảnh báo; không sửa evaluator dù phát hiện khuyết tật.

## 3. Cơ chế evaluator AG và các phụ thuộc cài đặt

**Luồng chính:** evaluate_case() dựng tham chiếu từ fixture + DB, gọi ChatbotService, thu GenerationMeter/turns/answer/evidence; score() gọi observe(), semantic_checks(), validate_paths() (khi có evidence và claim), đọc readings() cho từng claim, kiểm tra scope/temporal, audit_prose(), rồi tổng hợp grounded_answer/unsupported_claims/end_to_end.

**Các điều kiện của `validate_paths` (evaluate_chatbot_answers.py:49-90):**

- retrieved_paths == len(rows)
- presented paths <= expected; nếu intent != path_search thì presented == expected
- nếu thiếu path thì phải có limitations ('undisclosed omission')
- claims relationship_id set == edge set của presented paths
- citations evidence_id set == claim evidence_id set
- với từng claim (gộp một check 'incorrect directed claim or citation'): edge/cite tồn tại; (edge.source, edge.target) == claim.entity_ids; relationship_type == edge.type; evidence_id thuộc edge.evidence_ids; citation.reference.relationship_id == edge.id; marker '[n]' có trong claim.text; mọi tên node trong entity_ids có trong claim.text; claim.text là chuỗi con nguyên văn của answer.text
- metadata gốc của citation: raw_excerpt tồn tại và các trường page_id/revision_id/title/revision_url/url/locator/method khớp evidence_json gốc
- nếu case.temporal == 'current': answer.qualifications khác rỗng AND mọi claim.temporal == 'uncertain' AND literal 'hiện nay' có trong answer.text

**Kiểm tra hậu kỳ trong `semantic_scoring.py`:**

- declared relations/counts/ranking/temporal checks so theo Counter/set với fixture
- với mỗi claim, readings(edge, nodes, marker, temporal=='uncertain', attribution=='unresolved_subject') sinh danh sách mẫu câu cố định; claim.text không nằm trong readings -> append review (không trực tiếp fail nhưng có thể làm UNKNOWN)
- scope_terms: nếu expected.scope_terms có, yêu cầu ít nhất một cụm từ khóa literal xuất hiện trong answer.text; nếu thiếu, failures append 'missing evidence scope qualification'
- audit_prose(): xóa các đoạn bằng claim.text/qualifications/limitations khỏi answer.text; phần dư không nằm trong allowed set bị đưa vào review (UNKNOWN) hoặc unsupported nếu khớp regex câu khẳng định không dẫn nguồn
- outcome: PASS nếu mọi check không N/A đều pass; FAIL nếu có check fail; UNKNOWN nếu có check unobserved (outcome không success, thường incorrect_or_incomplete/safe_refusal)

**Bảng khuyết tật/phụ thuộc chính (không sửa trong audit này):**

| ID | File / dòng | Phát hiện | Hiệu ứng thực tế | Ca quan sát | Mức độ |
|---|---|---|---|---|---|
| CF-01 | scripts/evaluate_chatbot_answers.py:68-73 (nhất là 70-73) | Một check gộp duy nhất `incorrect directed claim or citation` kiểm tra đồng thời edge/citation/entity_ids/relationship_type/evidence_id/marker/tên nút/chuỗi con `c.text in a.text`; khi fail không cho biết điều kiện nào sai. | SD004, SD018, SD023, SD025, SD028, SD030 có mọi điều kiện cấu trúc đúng nhưng chỉ sai `c.text in a.text`; thông điệp bị hiểu nhầm là sai chiều/citation. `readings()` không được dùng để so sánh văn bản hiển thị ở đây. | SD004, SD018, SD023, SD025, SD028, SD030 | high |
| CF-02 | scripts/evaluate_chatbot_answers.py:70-73; src/vnbizgraph/chatbot/answers.py:98-119 | Evaluator phụ thuộc mẫu câu cố định: claim.text phải khớp một mẫu trong `readings()` (nếu không sẽ thêm review) và đồng thời phải xuất hiện nguyên văn trong answer. `_READINGS` chỉ có bản chủ động/bị động đơn; không xử lý ngữ cảnh đầu câu, liệt kê tập hợp, đồng vị, lược chủ ngữ, dấu phẩy thay dấu chấm. | Các câu tương đương ngữ nghĩa như 'Tại X, A là ... B là ...', 'Các công ty con của X gồm A, B,...', 'Công ty mẹ của A là B', 'Công ty ... do A, B sáng lập', 'A, công ty con của B' bị fail dù mọi mẫu từng mệnh đề có thể nằm trong readings. | SD004, SD018, SD023, SD025, SD028, SD030 | high |
| CF-03 | scripts/semantic_scoring.py:53-77 (observe), 114 (semantic_checks); scripts/audit_qu_final.py:74-77 | `observe()` không chép `degree_definition` từ `result.understanding`, trong khi check ranking bậc degree gọi `obs.get('degree_definition')`; mọi observation thiếu khóa này nhận None -> UNKNOWN dù understanding đã có giá trị chuẩn. | SD036 bị `ranking=unobserved`; script audit_qu_final.py phải bổ sung thủ công trường này ngoài evaluator chính thức. | SD036 | medium |
| CF-04 | scripts/semantic_scoring.py:135-184, nhất là 138-140 và 178-184; src/vnbizgraph/chatbot/answers.py:50-65; src/vnbizgraph/chatbot/analytics.py:39-41 | `audit_prose()` whitelist văn bản theo `_STATES[status]`; trạng thái deferred_analytics có hai thông điệp khác nhau giữa answers._STATES và analytics._deferred (do working tree thay đổi). Thông điệp không khớp bị đưa thành residual -> review -> UNKNOWN dù không có claim thực tế. | SD036 có `grounded_answer` và `unsupported_claims` unobserved (không fail) vì câu 'Chưa có số liệu đã xác minh cho chỉ số và phạm vi này.' không nằm trong whitelist; trước đó artifact lịch sử dùng câu _STATES nên chỉ bị unobserved ở ranking/end_to_end. Outcome hiện tại incorrect_or_incomplete chỉ do UNKNOWN còn lại, không phải có failure. | SD036 | medium |
| CF-05 | scripts/evaluate_chatbot_answers.py; scripts/semantic_scoring.py:evaluate_chatbot_answers.py:87-89; semantic_scoring.py:240-261 | Với temporal mode='current', yêu cầu `a.qualifications` khác rỗng và literal 'hiện nay' trong văn bản, bất kể văn bản đã có khiêm định thời gian tương đương hay chưa; failure 'present-day validity overstated' bị đưa vào unsupported. Với scope_terms, chỉ kiểm tra danh sách từ khóa cứng. | SD040 bị fail dù văn bản nói 'Đồ thị ghi nhận một khả năng' và '(tại thời điểm nguồn ghi nhận)' không khẳng định hiện tại; đồng thời câu trả lời cũng thiếu cảnh báo cụ thể (2004-2016/chưa xác nhận hiện nay). SD010 fail đúng vì thiếu hoàn toàn cảnh báo phạm vi nhưng kiểm tra từ khóa cứng là rủi ro bỏ sót cách diễn đạt khác. | SD010, SD040 | high |
| CF-06 | src/vnbizgraph/chatbot/config.py; .env.example; src/vnbizgraph/chatbot/orchestrator.py; src/vnbizgraph/chatbot/analytics.py:config.py:78; .env.example (diff thêm SNAPSHOT_ANALYTICS_ANSWERS=true); orchestrator.py:89-93; analytics.py:106-... | Working tree bật snapshot analytics answers (mặc định True + .env.example) và mở rộng dispatch cho analytics, trong khi fixture SD035 vẫn expected deferred_analytics/no_factual_claim và artifact lịch sử chạy chế độ deferred. Evaluator chấm trả lời thành công bằng nhánh `ref is None` → 'factual claims on a non-factual outcome'. | SD035 có nội dung đúng network_analysis nhưng bị fail grounded/unsupported/end_to_end do cấu hình/fixture lệch, không phải lỗi dữ kiện/citation; SD036 cùng thời điểm vẫn deferred do gate định nghĩa degree khác fixture. | SD035, SD036 | high |
| CF-07 | src/vnbizgraph/chatbot/answers.py:73-95 (_time_note), 98-119 (readings); diff working tree đã bỏ block qualifications/limitations tại HybridAnswerGenerator | `_time_note()` chỉ thêm nhãn 'ghi nhận lịch sử' cho nhóm quan hệ chức danh `_ROLES`; quan hệ như SUBSIDIARY_OF, FOUNDED, OWNS, LISTED_ON, MEMBER_COMPANY_OF, CODESHARES_WITH không nhận cảnh báo lưu trữ khi edge.temporal_status là historical/archived, dù văn bản dùng thì hiện tại. Evaluator chỉ kiểm tra scope_terms ở SD010 và temporal=='current' ở SD040 nên bỏ qua nhóm này. | 15 ca PASS (SD006, SD007, SD008, SD009, SD012, SD016, SD017, SD019, SD020, SD022, SD024, SD026, SD027, SD029, SD044) có ít nhất một claim quan hệ dùng thì hiện tại không nêu mốc thời gian dù edge.temporal_status lưu trữ; là nguy cơ false positive về cảnh báo thời gian (không phải lỗi đã được evaluator xác nhận). | SD006, SD007, SD008, SD009, SD012, SD016, SD017, SD019, SD020, SD022, SD024, SD026, SD027, SD029, SD044 | medium |

## 4. Kiểm toán chi tiết 9 ca + SD036

Thứ tự: 9 ca fail theo đề bài (SD004, SD010, SD018, SD023, SD025, SD028, SD030, SD035, SD040), sau đó **chuyên đề SD036** (ca chưa có phán quyết đầy đủ).

### SD004 — Liệt kê thành viên HĐQT của Tập đoàn Novaland.

| Trường | Giá trị |
|---|---|
| Nhóm / action | direct / retrieve |
| Câu hỏi đầy đủ (nguyên văn) | Liệt kê thành viên HĐQT của Tập đoàn Novaland. |
| Semantic kỳ vọng (fixture) | {"intent": "direct_relationship", "bindings": [{"role": "anchor", "id": "wp:en:69272336", "name": "Tập đoàn Novaland", "label": "Organization"}], "steps": [{"relationship": "BOARD_MEMBER_OF", "direction": "incoming", "target_label": "Person"}], "hops": 1, "target_label": "Person", "aggregation": "none", "count_target": null, "ranking": null, "temporal": {"mode": "unspecified", "year": null}} |
| Reference paths / count | 3 |
| Expected retrieval / answer | success / success |
| Evidence requirement | edge_revision_per_hop |
| Outcome chính thức | incorrect_or_incomplete |
| Checks FAIL / UNOBSERVED | FAIL=['grounded_answer', 'unsupported_claims', 'end_to_end'] ; UNOBSERVED=[] |
| Answer status / method / validation | success / model / validated |
| Failures / unsupported / review / error | failures=['incorrect directed claim or citation', 'incorrect directed claim or citation', 'incorrect directed claim or citation'] ; unsupported=['incorrect directed claim or citation', 'incorrect directed claim or citation', 'incorrect directed claim or citation'] ; review=['independent prose review: Tại Tập đoàn Novaland, Hoàng Thu Châu là thành viên hội đồng quản trị (tại thời điểm nguồn ghi nhận) [1], Nguyễn Ngọc Huyên là thành viên hội đồng quản trị (tại thời điểm nguồn ghi nhận) [2] và Nguyễn Đức Dũng là thành viên hội đồng quản trị (tại thời điểm nguồn ghi nhận) [3].'] ; error=None |

**Câu trả lời người dùng thực sự nhìn thấy (nguyên văn):**

```text
Tại Tập đoàn Novaland, Hoàng Thu Châu là thành viên hội đồng quản trị (tại thời điểm nguồn ghi nhận) [1], Nguyễn Ngọc Huyên là thành viên hội đồng quản trị (tại thời điểm nguồn ghi nhận) [2] và Nguyễn Đức Dũng là thành viên hội đồng quản trị (tại thời điểm nguồn ghi nhận) [3].
```

**Question Understanding / plan / paths:**

| Thành phần | Giá trị quan sát |
|---|---|
| Understanding | {"intent": "direct_relationship", "mentions": [{"text": "Tập đoàn Novaland", "label": "Organization"}], "expected_label": "Person", "relationship_hints": ["BOARD_MEMBER_OF"], "hops": 1, "temporal": {"mode": "unspecified", "phrase": null}, "aggregation": "none", "ranking": "none", "limit": null, "analytics": [], "degree_definition": null} |
| Plan | {"state": "ready", "template": "neighbors", "steps": [{"relationship": "BOARD_MEMBER_OF", "stored_source": ["Person", "VNBusinessEntity"], "stored_target": ["Organization", "VNBusinessEntity"], "direction": "incoming"}], "reason": null} |
| Retrieved paths (số lượng / nội dung rút gọn) | 3 paths; [{"nodes": ["wp:en:69272336", "mention:dbe25fb9092fb54e429fb410"], "relationships": ["edge:15a730aebe9f41561330b147"]}, {"nodes": ["wp:en:69272336", "mention:ba8a8fdad28d5e82db056f2d"], "relationships": ["edge:d00891dae740af1d5b8829de"]}, {"nodes": ["wp:en:69272336", "mention:298581b3ba7af9445aa5bb1b"], "relationships": ["edge:03f79df4800e11164ea4d614"]}] |
| Uncertain paths | [] |
| Coverage của answer | {"retrieved_paths": 3, "supported_paths": 3, "packed_paths": [2, 0, 1], "answered_paths": [0, 1, 2], "uncertain_paths": [], "row_limit": false, "unresolved_subject_paths": []} |

**Structured claims / điều kiện evaluator:**

| # | Claim chuẩn (claim.text) | Edge đã kiểm | Marker | Điều kiện con FAIL | Điều kiện con PASS (rút gọn) |
|---|---|---|---|---|---|
| 0 | Hoàng Thu Châu là thành viên hội đồng quản trị của Tập đoàn Novaland (tại thời điểm nguồn ghi nhận) [1]. | Hoàng Thu Châu —`BOARD_MEMBER_OF`→ Tập đoàn Novaland | 1 | claim_text_in_user_visible_answer | edge_exists, citation_exists, source_target_equal_claim_entity_ids, relationship_type_equals_edge_type... |
| 1 | Nguyễn Ngọc Huyên là thành viên hội đồng quản trị của Tập đoàn Novaland (tại thời điểm nguồn ghi nhận) [2]. | Nguyễn Ngọc Huyên —`BOARD_MEMBER_OF`→ Tập đoàn Novaland | 2 | claim_text_in_user_visible_answer | edge_exists, citation_exists, source_target_equal_claim_entity_ids, relationship_type_equals_edge_type... |
| 2 | Nguyễn Đức Dũng là thành viên hội đồng quản trị của Tập đoàn Novaland (tại thời điểm nguồn ghi nhận) [3]. | Nguyễn Đức Dũng —`BOARD_MEMBER_OF`→ Tập đoàn Novaland | 3 | claim_text_in_user_visible_answer | edge_exists, citation_exists, source_target_equal_claim_entity_ids, relationship_type_equals_edge_type... |

**Evidence và citation (đã đối chiếu data/processed/evidence.jsonl):**

| Marker | Evidence ID | Cạnh (source→type→target) | Nguồn | Locator | Revision URL | Temporal status | Trích evidence (nguyên văn) |
|---|---|---|---|---|---|---|---|
| 1 | ev:cb6b0462136e01dba17f8d12 | Hoàng Thu Châu —`BOARD_MEMBER_OF`→ Tập đoàn Novaland | Tập đoàn Novaland | text_nlp.sentence.36 | https://vi.wikipedia.org/w/index.php?oldid=69358875 | reported_in_archived_revision | Bà Hoàng Thu Châu - Thành viên Hội đồng Quản trị |
| 2 | ev:24aa0ac93a68f1384a572490 | Nguyễn Ngọc Huyên —`BOARD_MEMBER_OF`→ Tập đoàn Novaland | Tập đoàn Novaland | text_nlp.sentence.34 | https://vi.wikipedia.org/w/index.php?oldid=69358875 | reported_in_archived_revision | Ông Nguyễn Ngọc Huyên - Thành viên Hội đồng Quản trị |
| 3 | ev:edbdf18fa685667ef9cc3b28 | Nguyễn Đức Dũng —`BOARD_MEMBER_OF`→ Tập đoàn Novaland | Tập đoàn Novaland | text_nlp.sentence.38 | https://vi.wikipedia.org/w/index.php?oldid=69358875 | reported_in_archived_revision | Ông Nguyễn Đức Dũng - Thành viên Hội đồng Quản trị |

**Nhận định kiểm toán:**

- **Nội dung người dùng thấy:** Câu trả lời nêu đúng 3 cá nhân (Hoàng Thu Châu, Nguyễn Ngọc Huyên, Nguyễn Đức Dũng) là thành viên hội đồng quản trị; cụm mở đầu 'Tại Tập đoàn Novaland,' tạo ngữ cảnh cho cả danh sách. Ba mã trích dẫn [1], [2], [3] lần lượt gắn đúng ba người.
- **Chiều quan hệ / tương đương ngữ nghĩa:** Giữ nguyên chiều Person --BOARD_MEMBER_OF--> Organization: mỗi người vẫn là chủ thể của 'là thành viên hội đồng quản trị' trong ngữ cảnh Novaland; không có phát biểu đảo chiều Novaland là thành viên của cá nhân.
- **Đặc điểm diễn đạt:** đưa ngữ cảnh tổ chức lên đầu câu (fronted context); dùng một cụm 'Tại Tập đoàn Novaland' chung cho 3 mệnh đề; liệt kê nhiều chủ thể song song với liên từ 'và'; lược bỏ lặp 'của Tập đoàn Novaland' trong từng vế.
- **Điều kiện cụ thể khiến evaluator đánh trượt/không quan sát được:** Cả 3 claim chuẩn đều trượt DUY NHẤT điều kiện con `c.text in a.text` trong `validate_paths` (evaluate_chatbot_answers.py:70-73). Claim chuẩn có dạng 'X là thành viên hội đồng quản trị của Tập đoàn Novaland (...)' trong khi văn bản hiển thị đưa 'Tại Tập đoàn Novaland,' ra đầu câu và không lặp tên tổ chức trong từng vế. Các điều kiện còn lại (edge tồn tại, source/target khớp entity_ids, relationship_type, evidence_id thuộc edge, citation trỏ đúng relationship, marker có trong claim, tên các nút có trong claim) đều đạt. Vì vậy thông điệp gộp 'incorrect directed claim or citation' không chứng minh sai chiều hay sai citation.
- **Đánh giá:** Không phát hiện sai dữ kiện hay sai citation; nội dung người dùng nhìn thấy tương đương ngữ nghĩa với tập claim chuẩn và khớp 3 cạnh/3 evidence. Đây là ứng viên false negative do evaluator phụ thuộc chuỗi con nguyên văn và cấu trúc câu đơn chuẩn. Cần người chấm độc lập xác nhận mức độ chấp nhận câu ghép/ngữ cảnh đầu câu.
- **Phân loại:** primary = **Evaluator limitation**; secondary = **['Semantically equivalent paraphrase']**; confidence = **high**; tình trạng phán quyết evaluator = *Ứng viên false negative (evaluator fail câu trả lời tương đương)*; factuality = *Không phát hiện sai dữ kiện; dữ kiện khớp 3 cạnh BOARD_MEMBER_OF và evidence tương ứng.*; cần người phán quyết độc lập = **True**.

---

### SD010 — Theo cạnh mua lại trong đồ thị, FPT Software được ghi nhận đã thâu tóm đơn vị nào?

| Trường | Giá trị |
|---|---|
| Nhóm / action | semantic / retrieve |
| Câu hỏi đầy đủ (nguyên văn) | Theo cạnh mua lại trong đồ thị, FPT Software được ghi nhận đã thâu tóm đơn vị nào? |
| Semantic kỳ vọng (fixture) | {"intent": "direct_relationship", "bindings": [{"role": "anchor", "id": "wp:en:49297542", "name": "FPT Software", "label": "Organization"}], "steps": [{"relationship": "ACQUIRED", "direction": "outgoing", "target_label": "Organization"}], "hops": 1, "target_label": "Organization", "aggregation": "none", "count_target": null, "ranking": null, "temporal": {"mode": "unspecified", "year": null}} |
| Reference paths / count | 1 |
| Expected retrieval / answer | success / success |
| Evidence requirement | structural_with_scope_caveat |
| Outcome chính thức | incorrect_or_incomplete |
| Checks FAIL / UNOBSERVED | FAIL=['grounded_answer', 'end_to_end'] ; UNOBSERVED=[] |
| Answer status / method / validation | success / model / validated |
| Failures / unsupported / review / error | failures=['missing evidence scope qualification'] ; unsupported=[] ; review=[] ; error=None |

**Câu trả lời người dùng thực sự nhìn thấy (nguyên văn):**

```text
FPT Software mua lại RWE IT Slovakia vào năm 2014 [1].
```

**Question Understanding / plan / paths:**

| Thành phần | Giá trị quan sát |
|---|---|
| Understanding | {"intent": "direct_relationship", "mentions": [{"text": "FPT Software", "label": "Organization"}], "expected_label": "Organization", "relationship_hints": ["ACQUIRED"], "hops": 1, "temporal": {"mode": "unspecified", "phrase": null}, "aggregation": "none", "ranking": "none", "limit": null, "analytics": [], "degree_definition": null} |
| Plan | {"state": "ready", "template": "neighbors", "steps": [{"relationship": "ACQUIRED", "stored_source": ["Organization", "VNBusinessEntity"], "stored_target": ["Organization", "VNBusinessEntity"], "direction": "outgoing"}], "reason": null} |
| Retrieved paths (số lượng / nội dung rút gọn) | 1 paths; [{"nodes": ["wp:en:49297542", "mention:ff9e9ba8292d6f04934a3dd8"], "relationships": ["edge:9c36feffff3c611a89aa995b"]}] |
| Uncertain paths | [] |
| Coverage của answer | {"retrieved_paths": 1, "supported_paths": 1, "packed_paths": [0], "answered_paths": [0], "uncertain_paths": [], "row_limit": false, "unresolved_subject_paths": []} |

**Structured claims / điều kiện evaluator:**

| # | Claim chuẩn (claim.text) | Edge đã kiểm | Marker | Điều kiện con FAIL | Điều kiện con PASS (rút gọn) |
|---|---|---|---|---|---|
| 0 | FPT Software mua lại RWE IT Slovakia vào năm 2014 [1]. | FPT Software —`ACQUIRED`→ RWE IT Slovakia | 1 | không có | edge_exists, citation_exists, source_target_equal_claim_entity_ids, relationship_type_equals_edge_type... |

**Evidence và citation (đã đối chiếu data/processed/evidence.jsonl):**

| Marker | Evidence ID | Cạnh (source→type→target) | Nguồn | Locator | Revision URL | Temporal status | Trích evidence (nguyên văn) |
|---|---|---|---|---|---|---|---|
| 1 | ev:ca803086917e1706b6858904 | FPT Software —`ACQUIRED`→ RWE IT Slovakia | FPT Software | text_nlp.sentence.21 | https://en.wikipedia.org/w/index.php?oldid=1263365611 | reported_in_archived_revision | In June 2014, FPT Software acquired RWE IT Slovakia, an IT Business Unit of [[RWE]], becoming the first Vietnamese IT company to conduct an overseas [[merger and acquisition]]. |

**Nhận định kiểm toán:**

- **Nội dung người dùng thấy:** Câu trả lời nói FPT Software mua lại RWE IT Slovakia vào năm 2014, khớp cạnh ACQUIRED và năm 2014 trong evidence; không nêu rằng RWE IT Slovakia là một đơn vị/bộ phận kinh doanh (IT Business Unit) của RWE, nên thiếu cảnh báo phạm vi thương vụ.
- **Chiều quan hệ / tương đương ngữ nghĩa:** Giữ đúng chiều FPT Software --ACQUIRED--> RWE IT Slovakia; không đảo chiều.
- **Đặc điểm diễn đạt:** câu chủ động ngắn gọn; nêu năm 2014; không có mẫu từ phạm vi/đơn vị/bộ phận.
- **Điều kiện cụ thể khiến evaluator đánh trượt/không quan sát được:** Evaluator không báo lỗi claim/citation; nó áp dụng `expected.scope_terms` của fixture (semantic_scoring.py:274-278) và không tìm thấy bất kỳ cụm nào trong ['phạm vi', 'bộ phận', 'đơn vị kinh doanh', 'chưa xác minh phạm vi', 'chưa xác nhận phạm vi'] trong văn bản trả lời, nên thêm failure 'missing evidence scope qualification'. `unsupported_claims` vẫn pass; `grounded_answer` và `end_to_end` fail.
- **Đánh giá:** Không có sai dữ kiện trong mệnh đề được nói ra: mua lại RWE IT Slovakia năm 2014 phù hợp evidence. Tuy nhiên fixture đặt evidence_requirement='structural_with_scope_caveat' và evidence nêu 'an IT Business Unit of RWE'; câu trả lời thiếu cảnh báo phạm vi nên về tiêu chí đây là Missing qualification có căn cứ, không phải false negative thuần túy. Điểm cần cảnh báo về evaluator: kiểm tra scope chỉ là so khớp danh sách từ khóa cố định, nên một diễn đạt cảnh báo tương đương khác từ điển sẽ có nguy cơ bị bỏ sót/đánh trượt; nhưng ở ca này văn bản thực sự không có cảnh báo nào.
- **Phân loại:** primary = **Missing qualification**; secondary = **[]**; confidence = **high**; tình trạng phán quyết evaluator = *Fail có căn cứ theo tiêu chí fixture, không phải false negative rõ ràng; có rủi ro phương pháp do kiểm tra từ khóa cố định.*; factuality = *Không phát hiện sai dữ kiện trong điều được khẳng định; thiếu hẳn cảnh báo phạm vi thương vụ/đơn vị.*; cần người phán quyết độc lập = **True**.

---

### SD018 — Những doanh nghiệp nào là công ty con của Tổng công ty Công nghiệp Tàu thủy?

| Trường | Giá trị |
|---|---|
| Nhóm / action | direction / retrieve |
| Câu hỏi đầy đủ (nguyên văn) | Những doanh nghiệp nào là công ty con của Tổng công ty Công nghiệp Tàu thủy? |
| Semantic kỳ vọng (fixture) | {"intent": "direct_relationship", "bindings": [{"role": "anchor", "id": "wp:en:28786701", "name": "Tổng công ty Công nghiệp Tàu thủy", "label": "Organization"}], "steps": [{"relationship": "SUBSIDIARY_OF", "direction": "incoming", "target_label": "Organization"}], "hops": 1, "target_label": "Organization", "aggregation": "none", "count_target": null, "ranking": null, "temporal": {"mode": "unspecified", "year": null}} |
| Reference paths / count | 7 |
| Expected retrieval / answer | success / success |
| Evidence requirement | edge_revision_per_hop |
| Outcome chính thức | incorrect_or_incomplete |
| Checks FAIL / UNOBSERVED | FAIL=['grounded_answer', 'unsupported_claims', 'end_to_end'] ; UNOBSERVED=[] |
| Answer status / method / validation | success / model / validated |
| Failures / unsupported / review / error | failures=['incorrect directed claim or citation', 'incorrect directed claim or citation', 'incorrect directed claim or citation', 'incorrect directed claim or citation', 'incorrect directed claim or citation', 'incorrect directed claim or citation', 'incorrect directed claim or citation'] ; unsupported=['incorrect directed claim or citation', 'incorrect directed claim or citation', 'incorrect directed claim or citation', 'incorrect directed claim or citation', 'incorrect directed claim or citation', 'incorrect directed claim or citation', 'incorrect directed claim or citation'] ; review=['independent prose review: Các công ty con của Tổng công ty Công nghiệp Tàu thủy gồm Công ty Đóng tàu Phà Rừng [1], Công ty cổ phần Đóng tàu Sông Cấm [2], Công ty Đóng tàu Cam Ranh [3], Công ty Công nghiệp tàu thủy Sài Gòn [4], Công ty Đóng tàu Bạch Đằng [5], Công ty Đóng tàu Hạ Long [6] và Công ty Đóng tàu Thịnh Long [7].'] ; error=None |

**Câu trả lời người dùng thực sự nhìn thấy (nguyên văn):**

```text
Các công ty con của Tổng công ty Công nghiệp Tàu thủy gồm Công ty Đóng tàu Phà Rừng [1], Công ty cổ phần Đóng tàu Sông Cấm [2], Công ty Đóng tàu Cam Ranh [3], Công ty Công nghiệp tàu thủy Sài Gòn [4], Công ty Đóng tàu Bạch Đằng [5], Công ty Đóng tàu Hạ Long [6] và Công ty Đóng tàu Thịnh Long [7].
```

**Question Understanding / plan / paths:**

| Thành phần | Giá trị quan sát |
|---|---|
| Understanding | {"intent": "direct_relationship", "mentions": [{"text": "Tổng công ty Công nghiệp Tàu thủy", "label": "Organization"}], "expected_label": "Organization", "relationship_hints": ["SUBSIDIARY_OF"], "hops": 1, "temporal": {"mode": "unspecified", "phrase": null}, "aggregation": "none", "ranking": "none", "limit": null, "analytics": [], "degree_definition": null} |
| Plan | {"state": "ready", "template": "neighbors", "steps": [{"relationship": "SUBSIDIARY_OF", "stored_source": ["Organization", "VNBusinessEntity"], "stored_target": ["Organization", "VNBusinessEntity"], "direction": "incoming"}], "reason": null} |
| Retrieved paths (số lượng / nội dung rút gọn) | 7 paths; [{"nodes": ["wp:en:28786701", "mention:868111a516439dc7c50ebacb"], "relationships": ["edge:eb0e8345694000128343e919"]}, {"nodes": ["wp:en:28786701", "mention:e3ed99e7ee1afa8f74920fd0"], "relationships": ["edge:174ee77fe4db18d336838b3c"]}, {"nodes": ["wp:en:28786701", "mention:f74e3d4fd66c24ebe64d3071"], "relationships": ["edge:6c65109547b47d41f5eadf40"]}, {"nodes": ["wp:en:28786701", "mention:3ac91ed647da4396646f2ece"], "relationships": ["edge:f46c90810c281c65e134ab74"]}, {"nodes": ["wp:en:28786701", "mention:a25672b216f5fbdce5f382ce"], "relationships": ["edge:28fade13a435ffe732b111a6"]}, {"nodes": ["wp:en:28786701", "mention:a134b334502044672a98dab7"], "relationships": ["edge:97b8b794825d1668feb715d4"]}, {"nodes": ["wp:en:28786701", "mention:d349e33405a8f67078ec6aa8"], "relationships": ["edge:df1059927c1b80cffe61f933"]}] |
| Uncertain paths | [] |
| Coverage của answer | {"retrieved_paths": 7, "supported_paths": 7, "packed_paths": [1, 4, 2, 5, 6, 0, 3], "answered_paths": [0, 1, 2, 3, 4, 5, 6], "uncertain_paths": [], "row_limit": false, "unresolved_subject_paths": []} |

**Structured claims / điều kiện evaluator:**

| # | Claim chuẩn (claim.text) | Edge đã kiểm | Marker | Điều kiện con FAIL | Điều kiện con PASS (rút gọn) |
|---|---|---|---|---|---|
| 0 | Công ty Đóng tàu Phà Rừng là công ty con của Tổng công ty Công nghiệp Tàu thủy [1]. | Công ty Đóng tàu Phà Rừng —`SUBSIDIARY_OF`→ Tổng công ty Công nghiệp Tàu thủy | 1 | claim_text_in_user_visible_answer | edge_exists, citation_exists, source_target_equal_claim_entity_ids, relationship_type_equals_edge_type... |
| 1 | Công ty cổ phần Đóng tàu Sông Cấm là công ty con của Tổng công ty Công nghiệp Tàu thủy [2]. | Công ty cổ phần Đóng tàu Sông Cấm —`SUBSIDIARY_OF`→ Tổng công ty Công nghiệp Tàu thủy | 2 | claim_text_in_user_visible_answer | edge_exists, citation_exists, source_target_equal_claim_entity_ids, relationship_type_equals_edge_type... |
| 2 | Công ty Đóng tàu Cam Ranh là công ty con của Tổng công ty Công nghiệp Tàu thủy [3]. | Công ty Đóng tàu Cam Ranh —`SUBSIDIARY_OF`→ Tổng công ty Công nghiệp Tàu thủy | 3 | claim_text_in_user_visible_answer | edge_exists, citation_exists, source_target_equal_claim_entity_ids, relationship_type_equals_edge_type... |
| 3 | Công ty Công nghiệp tàu thủy Sài Gòn là công ty con của Tổng công ty Công nghiệp Tàu thủy [4]. | Công ty Công nghiệp tàu thủy Sài Gòn —`SUBSIDIARY_OF`→ Tổng công ty Công nghiệp Tàu thủy | 4 | claim_text_in_user_visible_answer | edge_exists, citation_exists, source_target_equal_claim_entity_ids, relationship_type_equals_edge_type... |
| 4 | Công ty Đóng tàu Bạch Đằng là công ty con của Tổng công ty Công nghiệp Tàu thủy [5]. | Công ty Đóng tàu Bạch Đằng —`SUBSIDIARY_OF`→ Tổng công ty Công nghiệp Tàu thủy | 5 | claim_text_in_user_visible_answer | edge_exists, citation_exists, source_target_equal_claim_entity_ids, relationship_type_equals_edge_type... |
| 5 | Công ty Đóng tàu Hạ Long là công ty con của Tổng công ty Công nghiệp Tàu thủy [6]. | Công ty Đóng tàu Hạ Long —`SUBSIDIARY_OF`→ Tổng công ty Công nghiệp Tàu thủy | 6 | claim_text_in_user_visible_answer | edge_exists, citation_exists, source_target_equal_claim_entity_ids, relationship_type_equals_edge_type... |
| 6 | Công ty Đóng tàu Thịnh Long là công ty con của Tổng công ty Công nghiệp Tàu thủy [7]. | Công ty Đóng tàu Thịnh Long —`SUBSIDIARY_OF`→ Tổng công ty Công nghiệp Tàu thủy | 7 | claim_text_in_user_visible_answer | edge_exists, citation_exists, source_target_equal_claim_entity_ids, relationship_type_equals_edge_type... |

**Evidence và citation (đã đối chiếu data/processed/evidence.jsonl):**

| Marker | Evidence ID | Cạnh (source→type→target) | Nguồn | Locator | Revision URL | Temporal status | Trích evidence (nguyên văn) |
|---|---|---|---|---|---|---|---|
| 1 | ev:1808eaa32416ef37e6b3a12e | Công ty Đóng tàu Phà Rừng —`SUBSIDIARY_OF`→ Tổng công ty Công nghiệp Tàu thủy | Tổng công ty Công nghiệp Tàu thủy | list.line.26 | https://vi.wikipedia.org/w/index.php?oldid=71005722 | reported_in_archived_revision, unspecified_at_revision | Section: Cơ cấu tổ chức / Các công ty con<br>* Công ty Đóng tàu Phà Rừng; |
| 2 | ev:0dcee67ff056cf361833f599 | Công ty cổ phần Đóng tàu Sông Cấm —`SUBSIDIARY_OF`→ Tổng công ty Công nghiệp Tàu thủy | Tổng công ty Công nghiệp Tàu thủy | list.line.33 | https://vi.wikipedia.org/w/index.php?oldid=26629050 | reported_in_archived_revision, unspecified_at_revision | Section: Cơ cấu tổ chức / Các công ty con<br>* Công ty cổ phần Đóng tàu Sông Cấm. |
| 3 | ev:478240db65a40c12f33a40ec | Công ty Đóng tàu Cam Ranh —`SUBSIDIARY_OF`→ Tổng công ty Công nghiệp Tàu thủy | Tổng công ty Công nghiệp Tàu thủy | list.line.30 | https://vi.wikipedia.org/w/index.php?oldid=69239719 | reported_in_archived_revision, unspecified_at_revision | Section: Cơ cấu tổ chức / Các công ty con<br>* Công ty Đóng tàu Cam Ranh; |
| 4 | ev:31f9e30cfbeab9cfcbcee33c | Công ty Công nghiệp tàu thủy Sài Gòn —`SUBSIDIARY_OF`→ Tổng công ty Công nghiệp Tàu thủy | Tổng công ty Công nghiệp Tàu thủy | list.line.31 | https://vi.wikipedia.org/w/index.php?oldid=53978855 | reported_in_archived_revision, unspecified_at_revision | Section: Cơ cấu tổ chức / Các công ty con<br>* Công ty Công nghiệp tàu thủy Sài Gòn; |
| 5 | ev:00ceed9acb0d889861cfcec0 | Công ty Đóng tàu Bạch Đằng —`SUBSIDIARY_OF`→ Tổng công ty Công nghiệp Tàu thủy | Tổng công ty Công nghiệp Tàu thủy | list.line.27 | https://vi.wikipedia.org/w/index.php?oldid=19640208 | reported_in_archived_revision, unspecified_at_revision | Section: Cơ cấu tổ chức / Các công ty con<br>* Công ty Đóng tàu Bạch Đằng; |
| 6 | ev:02f5bc03a63c9ebc6be2ae2e | Công ty Đóng tàu Hạ Long —`SUBSIDIARY_OF`→ Tổng công ty Công nghiệp Tàu thủy | Tổng công ty Công nghiệp Tàu thủy | list.line.28 | https://vi.wikipedia.org/w/index.php?oldid=53978855 | reported_in_archived_revision, unspecified_at_revision | Section: Cơ cấu tổ chức / Các công ty con<br>* Công ty Đóng tàu Hạ Long; |
| 7 | ev:13c5257db9be748be73dd900 | Công ty Đóng tàu Thịnh Long —`SUBSIDIARY_OF`→ Tổng công ty Công nghiệp Tàu thủy | Tổng công ty Công nghiệp Tàu thủy | list.line.29 | https://vi.wikipedia.org/w/index.php?oldid=72043273 | reported_in_archived_revision, unspecified_at_revision | Section: Cơ cấu tổ chức / Các công ty con<br>* Công ty Đóng tàu Thịnh Long; |

**Nhận định kiểm toán:**

- **Nội dung người dùng thấy:** Câu trả lời liệt kê 7 công ty con sau cụm chủ đề 'Các công ty con của Tổng công ty Công nghiệp Tàu thủy gồm'; cả 7 tên và 7 mã trích dẫn [1]-[7] có mặt, tương ứng 7 cạnh SUBSIDIARY_OF.
- **Chiều quan hệ / tương đương ngữ nghĩa:** Giữ chiều từng công ty con --SUBSIDIARY_OF--> Tổng công ty Công nghiệp Tàu thủy dưới dạng tập hợp: 'Các công ty con của X gồm A, B,...' xác nhận A, B,... thuộc tập công ty con của X; không có phát biểu nào nói X là công ty con của A/B. Tuy vậy, câu không lặp lại quan hệ cho từng phần tử nên dựa vào ngữ nghĩa danh sách tập hợp.
- **Đặc điểm diễn đạt:** liệt kê tập hợp sau danh từ chung 'Các công ty con ... gồm'; dùng dấu phẩy và 'và' thay cho 7 câu riêng; không lặp động từ 'là công ty con của' cho từng phần tử.
- **Điều kiện cụ thể khiến evaluator đánh trượt/không quan sát được:** Cả 7 claim chuẩn ('X là công ty con của Tổng công ty Công nghiệp Tàu thủy [n].') đều trượt DUY NHẤT điều kiện `c.text in a.text`; câu hiển thị chỉ chứa tên các công ty trong danh sách, không chứa chuỗi claim chuẩn. Mọi điều kiện edge/type/evidence/citation/marker/tên thực thể khác đều đạt. Ngoài ra evidence của 7 cạnh đến từ các revision lưu trữ khác thời điểm (as_of_revision_timestamp 2014-2024), nên câu trả lời cũng không nêu mốc thời gian cho từng quan hệ.
- **Đánh giá:** Không phát hiện sai dữ kiện hay sai citation trong phạm vi đồ thị/7 evidence; câu trả lời tương đương ngữ nghĩa với danh sách 7 công ty con, nhưng khác cấu trúc liệt kê tập hợp so với 7 câu chuẩn. Đây là ứng viên false negative do evaluator đòi từng claim phải là chuỗi con nguyên văn. Đồng thời có rủi ro cảnh báo thời gian vì các evidence có mốc revision khác nhau; evaluator không kiểm tra chiều này trong ca hiện tại.
- **Phân loại:** primary = **Evaluator limitation**; secondary = **['Semantically equivalent paraphrase']**; confidence = **high**; tình trạng phán quyết evaluator = *Ứng viên false negative (evaluator fail câu trả lời tương đương dạng danh sách)*; factuality = *Không phát hiện sai dữ kiện; 7/7 cạnh và citation khớp; có lưu ý các evidence thuộc revision lưu trữ khác mốc thời gian.*; cần người phán quyết độc lập = **True**.

---

### SD023 — Liệt kê những nhà sáng lập của công ty mẹ của Bách Hóa Xanh.

| Trường | Giá trị |
|---|---|
| Nhóm / action | multi_hop / retrieve |
| Câu hỏi đầy đủ (nguyên văn) | Liệt kê những nhà sáng lập của công ty mẹ của Bách Hóa Xanh. |
| Semantic kỳ vọng (fixture) | {"intent": "multi_hop", "bindings": [{"role": "anchor", "id": "mention:81c5325975d513afa72ab35e", "name": "Bách Hóa Xanh", "label": "Organization"}], "steps": [{"relationship": "SUBSIDIARY_OF", "direction": "outgoing", "target_label": "Organization"}, {"relationship": "FOUNDED", "direction": "incoming", "target_label": "Person"}], "hops": 2, "target_label": "Person", "aggregation": "none", "count_target": null, "ranking": null, "temporal": {"mode": "unspecified", "year": null}} |
| Reference paths / count | 5 |
| Expected retrieval / answer | success / success |
| Evidence requirement | edge_revision_per_hop |
| Outcome chính thức | incorrect_or_incomplete |
| Checks FAIL / UNOBSERVED | FAIL=['grounded_answer', 'unsupported_claims', 'end_to_end'] ; UNOBSERVED=[] |
| Answer status / method / validation | success / model / validated |
| Failures / unsupported / review / error | failures=['incorrect directed claim or citation', 'incorrect directed claim or citation', 'incorrect directed claim or citation', 'incorrect directed claim or citation', 'incorrect directed claim or citation', 'incorrect directed claim or citation'] ; unsupported=['incorrect directed claim or citation', 'incorrect directed claim or citation', 'incorrect directed claim or citation', 'incorrect directed claim or citation', 'incorrect directed claim or citation', 'incorrect directed claim or citation'] ; review=['independent prose review: Công ty mẹ của Bách Hóa Xanh là Tập đoàn Thế Giới Di Động [1]. Tập đoàn Thế Giới Di Động do Nguyễn Đức Tài [2], Tran Huy Thanh Tung [3], Dinh Anh Huan [4], Tran Le Quan [5] và Dieu Chinh Hai Trieu [6] sáng lập.'] ; error=None |

**Câu trả lời người dùng thực sự nhìn thấy (nguyên văn):**

```text
Công ty mẹ của Bách Hóa Xanh là Tập đoàn Thế Giới Di Động [1]. Tập đoàn Thế Giới Di Động do Nguyễn Đức Tài [2], Tran Huy Thanh Tung [3], Dinh Anh Huan [4], Tran Le Quan [5] và Dieu Chinh Hai Trieu [6] sáng lập.
```

**Question Understanding / plan / paths:**

| Thành phần | Giá trị quan sát |
|---|---|
| Understanding | {"intent": "multi_hop", "mentions": [{"text": "Bách Hóa Xanh", "label": "Organization"}], "expected_label": "Person", "relationship_hints": ["FOUNDED", "SUBSIDIARY_OF"], "hops": 2, "temporal": {"mode": "unspecified", "phrase": null}, "aggregation": "none", "ranking": "none", "limit": null, "analytics": [], "degree_definition": null} |
| Plan | {"state": "ready", "template": "typed_path", "steps": [{"relationship": "SUBSIDIARY_OF", "stored_source": ["Organization", "VNBusinessEntity"], "stored_target": ["Organization", "VNBusinessEntity"], "direction": "outgoing"}, {"relationship": "FOUNDED", "stored_source": ["Person", "VNBusinessEntity"], "stored_target": ["Organization", "VNBusinessEntity"], "direction": "incoming"}], "reason": null} |
| Retrieved paths (số lượng / nội dung rút gọn) | 5 paths; [{"nodes": ["mention:81c5325975d513afa72ab35e", "wp:en:78557595", "wp:vi:19948494"], "relationships": ["edge:81934d9eef1cba7eab82d316", "edge:1b01b4597ca5825e4f51af9b"]}, {"nodes": ["mention:81c5325975d513afa72ab35e", "wp:en:78557595", "mention:9d2ac723fd5c855bf05a4420"], "relationships": ["edge:81934d9eef1cba7eab82d316", "edge:89dec17f6219b7a78a403888"]}, {"nodes": ["mention:81c5325975d513afa72ab35e", "wp:en:78557595", "mention:3745b0bcdd034181920cf661"], "relationships": ["edge:81934d9eef1cba7eab82d316", "edge:63e5d9d3756b88ff436d08c4"]}, {"nodes": ["mention:81c5325975d513afa72ab35e", "wp:en:78557595", "mention:3d6105860411a9ee2193b889"], "relationships": ["edge:81934d9eef1cba7eab82d316", "edge:c072b1e283f1cfa81709ecf7"]}, {"nodes": ["mention:81c5325975d513afa72ab35e", "wp:en:78557595", "mention:c692ef251c0d35f527f2a479"], "relationships": ["edge:81934d9eef1cba7eab82d316", "edge:505f39922e595f122bba2427"]}] |
| Uncertain paths | [] |
| Coverage của answer | {"retrieved_paths": 5, "supported_paths": 5, "packed_paths": [0, 4, 2, 1, 3], "answered_paths": [0, 1, 2, 3, 4], "uncertain_paths": [], "row_limit": false, "unresolved_subject_paths": []} |

**Structured claims / điều kiện evaluator:**

| # | Claim chuẩn (claim.text) | Edge đã kiểm | Marker | Điều kiện con FAIL | Điều kiện con PASS (rút gọn) |
|---|---|---|---|---|---|
| 0 | Bách Hóa Xanh là công ty con của Tập đoàn Thế Giới Di Động [1]. | Bách Hóa Xanh —`SUBSIDIARY_OF`→ Tập đoàn Thế Giới Di Động | 1 | claim_text_in_user_visible_answer | edge_exists, citation_exists, source_target_equal_claim_entity_ids, relationship_type_equals_edge_type... |
| 1 | Nguyễn Đức Tài sáng lập Tập đoàn Thế Giới Di Động [2]. | Nguyễn Đức Tài —`FOUNDED`→ Tập đoàn Thế Giới Di Động | 2 | claim_text_in_user_visible_answer | edge_exists, citation_exists, source_target_equal_claim_entity_ids, relationship_type_equals_edge_type... |
| 2 | Tran Huy Thanh Tung sáng lập Tập đoàn Thế Giới Di Động [3]. | Tran Huy Thanh Tung —`FOUNDED`→ Tập đoàn Thế Giới Di Động | 3 | claim_text_in_user_visible_answer | edge_exists, citation_exists, source_target_equal_claim_entity_ids, relationship_type_equals_edge_type... |
| 3 | Dinh Anh Huan sáng lập Tập đoàn Thế Giới Di Động [4]. | Dinh Anh Huan —`FOUNDED`→ Tập đoàn Thế Giới Di Động | 4 | claim_text_in_user_visible_answer | edge_exists, citation_exists, source_target_equal_claim_entity_ids, relationship_type_equals_edge_type... |
| 4 | Tran Le Quan sáng lập Tập đoàn Thế Giới Di Động [5]. | Tran Le Quan —`FOUNDED`→ Tập đoàn Thế Giới Di Động | 5 | claim_text_in_user_visible_answer | edge_exists, citation_exists, source_target_equal_claim_entity_ids, relationship_type_equals_edge_type... |
| 5 | Dieu Chinh Hai Trieu sáng lập Tập đoàn Thế Giới Di Động [6]. | Dieu Chinh Hai Trieu —`FOUNDED`→ Tập đoàn Thế Giới Di Động | 6 | claim_text_in_user_visible_answer | edge_exists, citation_exists, source_target_equal_claim_entity_ids, relationship_type_equals_edge_type... |

**Evidence và citation (đã đối chiếu data/processed/evidence.jsonl):**

| Marker | Evidence ID | Cạnh (source→type→target) | Nguồn | Locator | Revision URL | Temporal status | Trích evidence (nguyên văn) |
|---|---|---|---|---|---|---|---|
| 1 | ev:4e7204d356b79a15ea4946e5 | Bách Hóa Xanh —`SUBSIDIARY_OF`→ Tập đoàn Thế Giới Di Động | Tập đoàn Thế Giới Di Động | infobox.công ty con | https://vi.wikipedia.org/w/index.php?oldid=75642146 | reported_in_archived_revision, unspecified_at_revision | Bách Hóa Xanh |
| 2 | ev:2bfcd820006cb78448b0ce83 | Nguyễn Đức Tài —`FOUNDED`→ Tập đoàn Thế Giới Di Động | Mobile World Investment Corporation | infobox.founder | https://en.wikipedia.org/w/index.php?oldid=1264898553 | reported_in_archived_revision, unspecified_at_revision | [[Nguyen Duc Tai]]<br>founded = March 2004 |
| 3 | ev:77903e7a7409cd7fe853a7bc | Tran Huy Thanh Tung —`FOUNDED`→ Tập đoàn Thế Giới Di Động | Mobile World Investment Corporation | infobox.founder | https://en.wikipedia.org/w/index.php?oldid=1264898553 | reported_in_archived_revision | [[Tran Huy Thanh Tung]]<br>founded = March 2004 |
| 4 | ev:31f6ba65c219fa445ee06d2e | Dinh Anh Huan —`FOUNDED`→ Tập đoàn Thế Giới Di Động | Mobile World Investment Corporation | infobox.founder | https://en.wikipedia.org/w/index.php?oldid=1264898553 | reported_in_archived_revision | [[Dinh Anh Huan]]<br>founded = March 2004 |
| 5 | ev:104cc2a5dcf1103e25c5d037 | Tran Le Quan —`FOUNDED`→ Tập đoàn Thế Giới Di Động | Mobile World Investment Corporation | infobox.founder | https://en.wikipedia.org/w/index.php?oldid=1264898553 | reported_in_archived_revision | [[Tran Le Quan]]<br>founded = March 2004 |
| 6 | ev:c0f157575a5b65becc08aa89 | Dieu Chinh Hai Trieu —`FOUNDED`→ Tập đoàn Thế Giới Di Động | Mobile World Investment Corporation | infobox.founder | https://en.wikipedia.org/w/index.php?oldid=1264898553 | reported_in_archived_revision | [[Dieu Chinh Hai Trieu]]<br>founded = March 2004 |

**Nhận định kiểm toán:**

- **Nội dung người dùng thấy:** Câu trả lời cho biết công ty mẹ của Bách Hóa Xanh là Tập đoàn Thế Giới Di Động [1], rồi nêu Tập đoàn Thế Giới Di Động do Nguyễn Đức Tài [2], Tran Huy Thanh Tung [3], Dinh Anh Huan [4], Tran Le Quan [5] và Dieu Chinh Hai Trieu [6] sáng lập. Nội dung trả đúng cả hai chặng của câu hỏi đa bước.
- **Chiều quan hệ / tương đương ngữ nghĩa:** Chặng 1: cạnh Bách Hóa Xanh --SUBSIDIARY_OF--> Tập đoàn Thế Giới Di Động được diễn đạt đảo từ vựng quan hệ thành 'Công ty mẹ của Bách Hóa Xanh là Tập đoàn Thế Giới Di Động' — vẫn bảo toàn cặp và chiều (Bách Hóa Xanh là con, TGTDĐ là mẹ). Chặng 2: các cạnh Founder --FOUNDED--> TGTDĐ được gộp thành câu bị động 'TGTDĐ do A, B, ... sáng lập'; chủ thể người sáng lập vẫn là người thực hiện FOUNDED, công ty là đích, không đảo chiều. Việc gộp 5 người vào một vị trí chủ ngữ bị động làm claim chuẩn từng người không còn là chuỗi con, nhưng ngữ nghĩa tập người sáng lập được bảo toàn.
- **Đặc điểm diễn đạt:** đảo cách diễn đạt quan hệ công ty mẹ/công ty con; đổi câu chủ động từng người sáng lập thành câu bị động có nhiều chủ thể; liệt kê tên người bằng dấu phẩy và 'và'; tách hai chặng thành hai câu.
- **Điều kiện cụ thể khiến evaluator đánh trượt/không quan sát được:** Cả 6 claim chuẩn trượt DUY NHẤT `c.text in a.text`: claim 0 dùng 'Bách Hóa Xanh là công ty con của...' [1] thay vì 'Công ty mẹ của Bách Hóa Xanh là...'; claim 1-5 ở dạng chủ động riêng từng người 'X sáng lập Tập đoàn...' trong khi văn bản hiển thị ở dạng bị động gộp 'Tập đoàn ... do A, B, ... sáng lập'. Các điều kiện edge, hướng theo entity_ids, relationship_type, evidence, citation, marker, tên nút đều đạt. `readings()` có mẫu bị động đơn cho FOUNDED, nhưng evaluator lại kiểm tra claim.text (đang giữ biến thể chủ động) có nằm nguyên trong answer hay không.
- **Đánh giá:** Không phát hiện sai dữ kiện hay sai citation; nội dung tương đương ngữ nghĩa cả 2 chặng, chiều quan hệ được bảo toàn qua đảo từ vựng và câu bị động. Đây là ứng viên false negative mạnh do evaluator phụ thuộc chuỗi con/cấu trúc câu. Có lưu ý cảnh báo thời gian: evidence founder gắn March 2004 và revision lưu trữ nhưng câu trả lời không nêu mốc thời gian; đây là rủi ro riêng về diễn đạt thời gian, không phải lỗi citation/dữ kiện.
- **Phân loại:** primary = **Evaluator limitation**; secondary = **['Semantically equivalent paraphrase']**; confidence = **high**; tình trạng phán quyết evaluator = *Ứng viên false negative (evaluator fail câu trả lời tương đương chủ động/bị động + đảo từ vựng)*; factuality = *Không phát hiện sai dữ kiện; 6/6 cạnh và citation khớp; đảo từ vựng và câu bị động bảo toàn chiều.*; cần người phán quyết độc lập = **True**.

---

### SD025 — Những cá nhân nào được đồ thị ghi nhận giữ chức chủ tịch HĐQT tại công ty mẹ của Cardinal Peak, kể cả ghi nhận lịch sử?

| Trường | Giá trị |
|---|---|
| Nhóm / action | multi_hop / retrieve |
| Câu hỏi đầy đủ (nguyên văn) | Những cá nhân nào được đồ thị ghi nhận giữ chức chủ tịch HĐQT tại công ty mẹ của Cardinal Peak, kể cả ghi nhận lịch sử? |
| Semantic kỳ vọng (fixture) | {"intent": "multi_hop", "bindings": [{"role": "anchor", "id": "mention:01ed1a8c3b05efbbcb87a99c", "name": "Cardinal Peak", "label": "Organization"}], "steps": [{"relationship": "SUBSIDIARY_OF", "direction": "outgoing", "target_label": "Organization"}, {"relationship": "CHAIRPERSON_OF", "direction": "incoming", "target_label": "Person"}], "hops": 2, "target_label": "Person", "aggregation": "none", "count_target": null, "ranking": null, "temporal": {"mode": "unspecified", "year": null}} |
| Reference paths / count | 3 |
| Expected retrieval / answer | success / success |
| Evidence requirement | edge_revision_per_hop |
| Outcome chính thức | incorrect_or_incomplete |
| Checks FAIL / UNOBSERVED | FAIL=['grounded_answer', 'unsupported_claims', 'end_to_end'] ; UNOBSERVED=[] |
| Answer status / method / validation | success / model / validated |
| Failures / unsupported / review / error | failures=['incorrect directed claim or citation', 'incorrect directed claim or citation', 'incorrect directed claim or citation', 'incorrect directed claim or citation'] ; unsupported=['incorrect directed claim or citation', 'incorrect directed claim or citation', 'incorrect directed claim or citation', 'incorrect directed claim or citation'] ; review=['independent prose review: Công ty mẹ của Cardinal Peak là FPT Software [1]. Tại FPT Software, Nguyễn Thành Nam (doanh nhân) giữ chức chủ tịch (ghi nhận lịch sử) [2], Hoàng Nam Tiến giữ chức chủ tịch (ghi nhận lịch sử) [3] và Chu Thị Thanh Hà giữ chức chủ tịch (tại thời điểm nguồn ghi nhận) [4].'] ; error=None |

**Câu trả lời người dùng thực sự nhìn thấy (nguyên văn):**

```text
Công ty mẹ của Cardinal Peak là FPT Software [1]. Tại FPT Software, Nguyễn Thành Nam (doanh nhân) giữ chức chủ tịch (ghi nhận lịch sử) [2], Hoàng Nam Tiến giữ chức chủ tịch (ghi nhận lịch sử) [3] và Chu Thị Thanh Hà giữ chức chủ tịch (tại thời điểm nguồn ghi nhận) [4].
```

**Question Understanding / plan / paths:**

| Thành phần | Giá trị quan sát |
|---|---|
| Understanding | {"intent": "multi_hop", "mentions": [{"text": "Cardinal Peak", "label": "Organization"}], "expected_label": "Person", "relationship_hints": ["CHAIRPERSON_OF", "SUBSIDIARY_OF"], "hops": 2, "temporal": {"mode": "unspecified", "phrase": null}, "aggregation": "none", "ranking": "none", "limit": null, "analytics": [], "degree_definition": null} |
| Plan | {"state": "ready", "template": "typed_path", "steps": [{"relationship": "SUBSIDIARY_OF", "stored_source": ["Organization", "VNBusinessEntity"], "stored_target": ["Organization", "VNBusinessEntity"], "direction": "outgoing"}, {"relationship": "CHAIRPERSON_OF", "stored_source": ["Person", "VNBusinessEntity"], "stored_target": ["Organization", "VNBusinessEntity"], "direction": "incoming"}], "reason": null} |
| Retrieved paths (số lượng / nội dung rút gọn) | 3 paths; [{"nodes": ["mention:01ed1a8c3b05efbbcb87a99c", "wp:en:49297542", "wp:vi:349047"], "relationships": ["edge:b870f6f34983f3fd6d589f89", "edge:001cba517b5c729988c3d0e5"]}, {"nodes": ["mention:01ed1a8c3b05efbbcb87a99c", "wp:en:49297542", "wp:vi:19943086"], "relationships": ["edge:b870f6f34983f3fd6d589f89", "edge:dea8c2dcc370d713ae10413c"]}, {"nodes": ["mention:01ed1a8c3b05efbbcb87a99c", "wp:en:49297542", "mention:c3a8753d9e84ef81178abf10"], "relationships": ["edge:b870f6f34983f3fd6d589f89", "edge:348ebf6d2c71332d684c59b7"]}] |
| Uncertain paths | [] |
| Coverage của answer | {"retrieved_paths": 3, "supported_paths": 3, "packed_paths": [0, 2, 1], "answered_paths": [0, 1, 2], "uncertain_paths": [], "row_limit": false, "unresolved_subject_paths": []} |

**Structured claims / điều kiện evaluator:**

| # | Claim chuẩn (claim.text) | Edge đã kiểm | Marker | Điều kiện con FAIL | Điều kiện con PASS (rút gọn) |
|---|---|---|---|---|---|
| 0 | Cardinal Peak là công ty con của FPT Software [1]. | Cardinal Peak —`SUBSIDIARY_OF`→ FPT Software | 1 | claim_text_in_user_visible_answer | edge_exists, citation_exists, source_target_equal_claim_entity_ids, relationship_type_equals_edge_type... |
| 1 | Nguyễn Thành Nam (doanh nhân) giữ chức chủ tịch của FPT Software (ghi nhận lịch sử) [2]. | Nguyễn Thành Nam (doanh nhân) —`CHAIRPERSON_OF`→ FPT Software | 2 | claim_text_in_user_visible_answer | edge_exists, citation_exists, source_target_equal_claim_entity_ids, relationship_type_equals_edge_type... |
| 2 | Hoàng Nam Tiến giữ chức chủ tịch của FPT Software (ghi nhận lịch sử) [3]. | Hoàng Nam Tiến —`CHAIRPERSON_OF`→ FPT Software | 3 | claim_text_in_user_visible_answer | edge_exists, citation_exists, source_target_equal_claim_entity_ids, relationship_type_equals_edge_type... |
| 3 | Chu Thị Thanh Hà giữ chức chủ tịch của FPT Software (tại thời điểm nguồn ghi nhận) [4]. | Chu Thị Thanh Hà —`CHAIRPERSON_OF`→ FPT Software | 4 | claim_text_in_user_visible_answer | edge_exists, citation_exists, source_target_equal_claim_entity_ids, relationship_type_equals_edge_type... |

**Evidence và citation (đã đối chiếu data/processed/evidence.jsonl):**

| Marker | Evidence ID | Cạnh (source→type→target) | Nguồn | Locator | Revision URL | Temporal status | Trích evidence (nguyên văn) |
|---|---|---|---|---|---|---|---|
| 1 | ev:df5965ed5a9d42b38870436d | Cardinal Peak —`SUBSIDIARY_OF`→ FPT Software | FPT Software | table.0.row.6 | https://en.wikipedia.org/w/index.php?oldid=1263365611 | reported_in_archived_revision | Section: Subsidiaries<br>Group: <br>Company name = Cardinal Peak<br> |
| 2 | ev:1185fd654323028119fd4bae | Nguyễn Thành Nam (doanh nhân) —`CHAIRPERSON_OF`→ FPT Software | Tập đoàn FPT | text_nlp.sentence.130 | https://vi.wikipedia.org/w/index.php?oldid=75674947 | historical | *[[Nguyễn Thành Nam (doanh nhân)\|Nguyễn Thành Nam]], thành viên sáng lập, nguyên Tổng giám đốc FPT, nguyên Chủ tịch [[FPT Software]] |
| 3 | ev:1e9ed0076e358a3663055819 | Hoàng Nam Tiến —`CHAIRPERSON_OF`→ FPT Software | Tập đoàn FPT | text_nlp.sentence.133 | https://vi.wikipedia.org/w/index.php?oldid=75674947 | historical, reported_in_archived_revision | *[[Hoàng Nam Tiến]], thành viên hội đồng sáng lập, nguyên Ủy viên HĐQT FPT, nguyên Chủ tịch [[:en:FPT Software\|FPT Software]], nguyên Chủ tịch [[FPT Telecom]] |
| 4 | ev:07a37b2ee5cf2af44bc23403 | Chu Thị Thanh Hà —`CHAIRPERSON_OF`→ FPT Software | Hoàng Nam Tiến | text_nlp.sentence.25 | https://vi.wikipedia.org/w/index.php?oldid=74581758 | reported_in_archived_revision, unspecified_at_revision | Tháng 3 năm 2020, FPT tiến hành luân chuyển 2 chủ tịch công ty thành viên, trong đó Hoàng Nam Tiến được điều làm Chủ tịch Hội đồng quản trị Công ty cổ phần Viễn thông FPT (FPT Telecom) và bà Chu Thị Thanh Hà đảm nhiệm vị trí Chủ tịch FPT Software. |

**Nhận định kiểm toán:**

- **Nội dung người dùng thấy:** Câu trả lời xác định công ty mẹ của Cardinal Peak là FPT Software [1]; sau đó nêu tại FPT Software, Nguyễn Thành Nam (doanh nhân) [2], Hoàng Nam Tiến [3] và Chu Thị Thanh Hà [4] giữ chức chủ tịch. Các nhãn '(ghi nhận lịch sử)' và '(tại thời điểm nguồn ghi nhận)' phản ánh trạng thái thời gian của từng evidence.
- **Chiều quan hệ / tương đương ngữ nghĩa:** Chặng 1 giữ chiều Cardinal Peak --SUBSIDIARY_OF--> FPT Software dưới dạng đảo từ vựng 'Công ty mẹ của Cardinal Peak là FPT Software'. Chặng 2: cụm 'Tại FPT Software,' đặt ra trước toàn bộ danh sách người giữ chức; từng người vẫn là chủ thể của quan hệ Person --CHAIRPERSON_OF--> Organization. Không có câu nào nói FPT Software giữ chức của một người. Chiều quan hệ được bảo toàn rõ khi đọc trọn câu.
- **Đặc điểm diễn đạt:** đảo từ vựng quan hệ công ty mẹ; đưa tổ chức lên đầu câu làm trạng ngữ ngữ cảnh 'Tại FPT Software'; lược bỏ lặp 'của FPT Software' sau từng người; liệt kê ba người với liên từ 'và'; giữ nhãn thời gian theo evidence.
- **Điều kiện cụ thể khiến evaluator đánh trượt/không quan sát được:** Cả 4 claim chuẩn trượt DUY NHẤT `c.text in a.text`: claim 0 khác câu đảo từ vựng; claim 1-3 chuẩn có đuôi 'của FPT Software' lặp lại, còn câu hiển thị đã rút gọn sau cụm 'Tại FPT Software,'. Toàn bộ điều kiện edge/type/evidence/citation/marker/tên nút đều đạt; `unsupported_claims` và `grounded_answer` fail chỉ vì failure kéo theo từ `validate_paths`.
- **Đánh giá:** Không phát hiện sai dữ kiện hoặc sai citation; hướng quan hệ và các nhãn thời gian lịch sử/nguồn ghi nhận được giữ. Đây là ứng viên false negative do evaluator không chấp nhận ngữ cảnh đầu câu và danh sách lược lặp. Không có dấu hiệu thiếu cảnh báo thời gian trong ca này vì câu trả lời có chú thích thời gian; lưu ý nguồn của claim 3 ghi 'Chủ tịch FPT Software' trong đoạn tháng 3/2020, còn nhãn '(tại thời điểm nguồn ghi nhận)' là hợp lý theo trường temporal của evidence.
- **Phân loại:** primary = **Evaluator limitation**; secondary = **['Semantically equivalent paraphrase']**; confidence = **high**; tình trạng phán quyết evaluator = *Ứng viên false negative (evaluator fail câu trả lời tương đương dùng ngữ cảnh đầu câu)*; factuality = *Không phát hiện sai dữ kiện; 4/4 cạnh và citation khớp; chiều quan hệ và nhãn thời gian được giữ.*; cần người phán quyết độc lập = **True**.

---

### SD028 — Công ty mẹ của doanh nghiệp do Nguyễn Hữu Lệ sáng lập là tổ chức nào?

| Trường | Giá trị |
|---|---|
| Nhóm / action | multi_hop / retrieve |
| Câu hỏi đầy đủ (nguyên văn) | Công ty mẹ của doanh nghiệp do Nguyễn Hữu Lệ sáng lập là tổ chức nào? |
| Semantic kỳ vọng (fixture) | {"intent": "multi_hop", "bindings": [{"role": "anchor", "id": "mention:0059d2b11bf08a5886529d40", "name": "Nguyễn Hữu Lệ", "label": "Person"}], "steps": [{"relationship": "FOUNDED", "direction": "outgoing", "target_label": "Organization"}, {"relationship": "SUBSIDIARY_OF", "direction": "outgoing", "target_label": "Organization"}], "hops": 2, "target_label": "Organization", "aggregation": "none", "count_target": null, "ranking": null, "temporal": {"mode": "unspecified", "year": null}} |
| Reference paths / count | 1 |
| Expected retrieval / answer | success / success |
| Evidence requirement | edge_revision_per_hop |
| Outcome chính thức | incorrect_or_incomplete |
| Checks FAIL / UNOBSERVED | FAIL=['grounded_answer', 'unsupported_claims', 'end_to_end'] ; UNOBSERVED=[] |
| Answer status / method / validation | success / model / validated |
| Failures / unsupported / review / error | failures=['incorrect directed claim or citation', 'incorrect directed claim or citation'] ; unsupported=['incorrect directed claim or citation', 'incorrect directed claim or citation'] ; review=['independent prose review: Nguyễn Hữu Lệ sáng lập TMA Solutions [1], công ty con của Tập đoàn Công nghệ TMA [2].'] ; error=None |

**Câu trả lời người dùng thực sự nhìn thấy (nguyên văn):**

```text
Nguyễn Hữu Lệ sáng lập TMA Solutions [1], công ty con của Tập đoàn Công nghệ TMA [2].
```

**Question Understanding / plan / paths:**

| Thành phần | Giá trị quan sát |
|---|---|
| Understanding | {"intent": "multi_hop", "mentions": [{"text": "Nguyễn Hữu Lệ", "label": "Person"}], "expected_label": "Organization", "relationship_hints": ["FOUNDED", "SUBSIDIARY_OF"], "hops": 2, "temporal": {"mode": "unspecified", "phrase": null}, "aggregation": "none", "ranking": "none", "limit": null, "analytics": [], "degree_definition": null} |
| Plan | {"state": "ready", "template": "typed_path", "steps": [{"relationship": "FOUNDED", "stored_source": ["Person", "VNBusinessEntity"], "stored_target": ["Organization", "VNBusinessEntity"], "direction": "outgoing"}, {"relationship": "SUBSIDIARY_OF", "stored_source": ["Organization", "VNBusinessEntity"], "stored_target": ["Organization", "VNBusinessEntity"], "direction": "outgoing"}], "reason": null} |
| Retrieved paths (số lượng / nội dung rút gọn) | 1 paths; [{"nodes": ["mention:0059d2b11bf08a5886529d40", "wp:en:40038499", "mention:466fcb9be18dd1732aa5b7e0"], "relationships": ["edge:5053afec00a2cabd4e5ec3c4", "edge:6a674505d823505ca37753a9"]}] |
| Uncertain paths | [] |
| Coverage của answer | {"retrieved_paths": 1, "supported_paths": 1, "packed_paths": [0], "answered_paths": [0], "uncertain_paths": [], "row_limit": false, "unresolved_subject_paths": []} |

**Structured claims / điều kiện evaluator:**

| # | Claim chuẩn (claim.text) | Edge đã kiểm | Marker | Điều kiện con FAIL | Điều kiện con PASS (rút gọn) |
|---|---|---|---|---|---|
| 0 | Nguyễn Hữu Lệ sáng lập TMA Solutions [1]. | Nguyễn Hữu Lệ —`FOUNDED`→ TMA Solutions | 1 | claim_text_in_user_visible_answer | edge_exists, citation_exists, source_target_equal_claim_entity_ids, relationship_type_equals_edge_type... |
| 1 | TMA Solutions là công ty con của Tập đoàn Công nghệ TMA [2]. | TMA Solutions —`SUBSIDIARY_OF`→ Tập đoàn Công nghệ TMA | 2 | claim_text_in_user_visible_answer | edge_exists, citation_exists, source_target_equal_claim_entity_ids, relationship_type_equals_edge_type... |

**Evidence và citation (đã đối chiếu data/processed/evidence.jsonl):**

| Marker | Evidence ID | Cạnh (source→type→target) | Nguồn | Locator | Revision URL | Temporal status | Trích evidence (nguyên văn) |
|---|---|---|---|---|---|---|---|
| 1 | ev:0574a031d5d8d86b364696db | Nguyễn Hữu Lệ —`FOUNDED`→ TMA Solutions | TMA Solutions | infobox.người thành lập | https://vi.wikipedia.org/w/index.php?oldid=26073848 | reported_in_archived_revision, unspecified_at_revision | Ông Nguyễn Hữu Lệ<br>thành lập = Tháng 3 năm 1997 |
| 2 | ev:4b63621e3e80a4a86e7136b2 | TMA Solutions —`SUBSIDIARY_OF`→ Tập đoàn Công nghệ TMA | TMA Solutions | infobox.công ty mẹ | https://vi.wikipedia.org/w/index.php?oldid=74532158 | reported_in_archived_revision, unspecified_at_revision | Tập đoàn Công nghệ TMA (TMA Tech Group) |

**Nhận định kiểm toán:**

- **Nội dung người dùng thấy:** Câu trả lời nêu Nguyễn Hữu Lệ sáng lập TMA Solutions [1], rồi dùng mệnh đề đồng vị ', công ty con của Tập đoàn Công nghệ TMA [2]' ngay sau TMA Solutions. Từ đó người đọc suy ra công ty mẹ của doanh nghiệp do Nguyễn Hữu Lệ sáng lập là Tập đoàn Công nghệ TMA.
- **Chiều quan hệ / tương đương ngữ nghĩa:** Chặng 1 là câu chủ động Nguyễn Hữu Lệ --FOUNDED--> TMA Solutions. Chặng 2 là quan hệ TMA Solutions --SUBSIDIARY_OF--> Tập đoàn Công nghệ TMA được diễn đạt bằng danh ngữ đồng vị sau 'TMA Solutions'; ngữ pháp buộc danh ngữ 'công ty con của Tập đoàn Công nghệ TMA' bổ nghĩa cho TMA Solutions, nên chiều công ty con -> công ty mẹ được bảo toàn. Khác với SD030, không có dấu phẩy của một vị ngữ 'là công ty con của B' đứng trước, nên khả năng đọc nhầm thấp hơn.
- **Đặc điểm diễn đạt:** dùng mệnh đề đồng vị (appositive) thay cho câu 'TMA Solutions là công ty con của ...'; nối hai mệnh đề bằng dấu phẩy thay vì dấu chấm câu; lược chủ ngữ 'TMA Solutions là' ở vệ sau.
- **Điều kiện cụ thể khiến evaluator đánh trượt/không quan sát được:** Cả 2 claim chuẩn trượt DUY NHẤT `c.text in a.text`: claim 0 chuẩn kết thúc bằng dấu chấm sau '[1].' còn văn bản hiển thị dùng dấu phẩy '[1],'; claim 1 chuẩn có đầy đủ 'TMA Solutions là công ty con của Tập đoàn Công nghệ TMA [2].' còn hiển thị dùng mệnh đề đồng vị lược chủ ngữ-vị ngữ. Đây là bằng chứng trực tiếp evaluator phụ thuộc cả dấu câu và cấu trúc câu chuẩn. Mọi điều kiện edge/type/evidence/citation/marker/tên thực thể đều đạt.
- **Đánh giá:** Không phát hiện sai dữ kiện hay sai citation; câu trả lời tương đương ngữ nghĩa và trả lời được tổ chức mẹ là Tập đoàn Công nghệ TMA. Lưu ý: câu diễn đạt nén, nếu người đọc không quen mệnh đề đồng vị có thể phải suy luận một bước; đây là nhận xét độ rõ ràng, không phải sai dữ kiện. Không có mốc thời gian trong câu dù evidence có revision lưu trữ 2016/2025, là rủi ro cảnh báo thời gian tương tự các ca PASS.
- **Phân loại:** primary = **Evaluator limitation**; secondary = **['Semantically equivalent paraphrase']**; confidence = **high**; tình trạng phán quyết evaluator = *Ứng viên false negative (evaluator fail câu trả lời tương đương dùng đồng vị/dấu phẩy)*; factuality = *Không phát hiện sai dữ kiện; 2/2 cạnh và citation khớp; mệnh đề đồng vị bảo toàn chiều.*; cần người phán quyết độc lập = **True**.

---

### SD030 — Công ty mẹ của công ty mẹ của Công ty Điện Lực Củ Chi là tổ chức nào?

| Trường | Giá trị |
|---|---|
| Nhóm / action | multi_hop / retrieve |
| Câu hỏi đầy đủ (nguyên văn) | Công ty mẹ của công ty mẹ của Công ty Điện Lực Củ Chi là tổ chức nào? |
| Semantic kỳ vọng (fixture) | {"intent": "multi_hop", "bindings": [{"role": "anchor", "id": "mention:03b9d9432cd6e1ef8b2f2213", "name": "Công ty Điện Lực Củ Chi", "label": "Organization"}], "steps": [{"relationship": "SUBSIDIARY_OF", "direction": "outgoing", "target_label": "Organization"}, {"relationship": "SUBSIDIARY_OF", "direction": "outgoing", "target_label": "Organization"}], "hops": 2, "target_label": "Organization", "aggregation": "none", "count_target": null, "ranking": null, "temporal": {"mode": "unspecified", "year": null}} |
| Reference paths / count | 1 |
| Expected retrieval / answer | success / success |
| Evidence requirement | edge_revision_per_hop |
| Outcome chính thức | incorrect_or_incomplete |
| Checks FAIL / UNOBSERVED | FAIL=['grounded_answer', 'unsupported_claims', 'end_to_end'] ; UNOBSERVED=[] |
| Answer status / method / validation | success / model / validated |
| Failures / unsupported / review / error | failures=['incorrect directed claim or citation', 'incorrect directed claim or citation'] ; unsupported=['incorrect directed claim or citation', 'incorrect directed claim or citation'] ; review=['independent prose review: Công ty Điện Lực Củ Chi là công ty con của Tổng công ty Điện lực Thành phố Hồ Chí Minh [1], công ty con của Tập đoàn Điện lực Việt Nam [2].'] ; error=None |

**Câu trả lời người dùng thực sự nhìn thấy (nguyên văn):**

```text
Công ty Điện Lực Củ Chi là công ty con của Tổng công ty Điện lực Thành phố Hồ Chí Minh [1], công ty con của Tập đoàn Điện lực Việt Nam [2].
```

**Question Understanding / plan / paths:**

| Thành phần | Giá trị quan sát |
|---|---|
| Understanding | {"intent": "multi_hop", "mentions": [{"text": "Công ty Điện Lực Củ Chi", "label": "Organization"}], "expected_label": "Organization", "relationship_hints": ["SUBSIDIARY_OF"], "hops": 2, "temporal": {"mode": "unspecified", "phrase": null}, "aggregation": "none", "ranking": "none", "limit": null, "analytics": [], "degree_definition": null} |
| Plan | {"state": "ready", "template": "typed_path", "steps": [{"relationship": "SUBSIDIARY_OF", "stored_source": ["Organization", "VNBusinessEntity"], "stored_target": ["Organization", "VNBusinessEntity"], "direction": "outgoing"}, {"relationship": "SUBSIDIARY_OF", "stored_source": ["Organization", "VNBusinessEntity"], "stored_target": ["Organization", "VNBusinessEntity"], "direction": "outgoing"}], "reason": null} |
| Retrieved paths (số lượng / nội dung rút gọn) | 1 paths; [{"nodes": ["mention:03b9d9432cd6e1ef8b2f2213", "wp:vi:76607", "wp:en:19998253"], "relationships": ["edge:7abd7d04382c0c02a89339aa", "edge:eebd24a02f0cb28d23ddeea7"]}] |
| Uncertain paths | [] |
| Coverage của answer | {"retrieved_paths": 1, "supported_paths": 1, "packed_paths": [0], "answered_paths": [0], "uncertain_paths": [], "row_limit": false, "unresolved_subject_paths": []} |

**Structured claims / điều kiện evaluator:**

| # | Claim chuẩn (claim.text) | Edge đã kiểm | Marker | Điều kiện con FAIL | Điều kiện con PASS (rút gọn) |
|---|---|---|---|---|---|
| 0 | Công ty Điện Lực Củ Chi là công ty con của Tổng công ty Điện lực Thành phố Hồ Chí Minh [1]. | Công ty Điện Lực Củ Chi —`SUBSIDIARY_OF`→ Tổng công ty Điện lực Thành phố Hồ Chí Minh | 1 | claim_text_in_user_visible_answer | edge_exists, citation_exists, source_target_equal_claim_entity_ids, relationship_type_equals_edge_type... |
| 1 | Tổng công ty Điện lực Thành phố Hồ Chí Minh là công ty con của Tập đoàn Điện lực Việt Nam [2]. | Tổng công ty Điện lực Thành phố Hồ Chí Minh —`SUBSIDIARY_OF`→ Tập đoàn Điện lực Việt Nam | 2 | claim_text_in_user_visible_answer | edge_exists, citation_exists, source_target_equal_claim_entity_ids, relationship_type_equals_edge_type... |

**Evidence và citation (đã đối chiếu data/processed/evidence.jsonl):**

| Marker | Evidence ID | Cạnh (source→type→target) | Nguồn | Locator | Revision URL | Temporal status | Trích evidence (nguyên văn) |
|---|---|---|---|---|---|---|---|
| 1 | ev:350ea15baafd0da0644b08c8 | Công ty Điện Lực Củ Chi —`SUBSIDIARY_OF`→ Tổng công ty Điện lực Thành phố Hồ Chí Minh | Tổng công ty Điện lực Thành phố Hồ Chí Minh | infobox.công ty con | https://vi.wikipedia.org/w/index.php?oldid=69470960 | reported_in_archived_revision | 10. Công ty Điện Lực Củ Chi. |
| 2 | ev:23eea445ecb279f56d353346 | Tổng công ty Điện lực Thành phố Hồ Chí Minh —`SUBSIDIARY_OF`→ Tập đoàn Điện lực Việt Nam | Tổng công ty Điện lực Thành phố Hồ Chí Minh | infobox.công ty mẹ | https://vi.wikipedia.org/w/index.php?oldid=69470960 | reported_in_archived_revision, unspecified_at_revision | Tập đoàn Điện lực Việt Nam |

**Nhận định kiểm toán:**

- **Nội dung người dùng thấy:** Câu trả lời nêu Công ty Điện Lực Củ Chi là công ty con của Tổng công ty Điện lực Thành phố Hồ Chí Minh [1], rồi tiếp ', công ty con của Tập đoàn Điện lực Việt Nam [2].' Hai dữ kiện cạnh nguồn đúng: Củ Chi là con của TCT Điện lực TPHCM; TCT Điện lực TPHCM là con của EVN. Câu trả lời có thể được đọc theo nghĩa đồng vị (TCT Điện lực TPHCM, công ty con của EVN) tức trả lời đúng công ty mẹ của công ty mẹ là EVN; nhưng cũng có thể bị đọc song song là Củ Chi là công ty con của cả hai tổ chức.
- **Chiều quan hệ / tương đương ngữ nghĩa:** Chặng 1 bảo toàn chiều Củ Chi --SUBSIDIARY_OF--> TCT Điện lực TPHCM. Chặng 2 tiềm ẩn mơ hồ: mệnh đề rút gọn lược chủ ngữ 'Tổng công ty Điện lực Thành phố Hồ Chí Minh là' và lược động từ 'là'; vì trước đó là cấu trúc 'A là công ty con của B [1], công ty con của C [2]', ngữ pháp có thể gắn 'công ty con của C' làm vị ngữ song song cho A (diễn giải sai: Củ Chi trực tiếp là con của EVN) thay vì đồng vị cho B. Chiều quan hệ ở chặng 2 không được mã hóa tường minh như SD028. Đây là rủi ro thực sự của việc tổng hợp nhiều phát biểu thành một câu.
- **Đặc điểm diễn đạt:** gộp chuỗi 2 hop vào một câu; lược chủ ngữ và hệ từ ở chặng 2; dùng dấu phẩy tạo khả năng đọc đồng vị hoặc đọc vị ngữ song song; liệt kê hai quan hệ công ty con nối tiếp.
- **Điều kiện cụ thể khiến evaluator đánh trượt/không quan sát được:** Cả 2 claim chuẩn trượt DUY NHẤT `c.text in a.text`: claim 0 kết thúc '[1].' còn hiển thị '[1],'; claim 1 chuẩn có chủ ngữ 'Tổng công ty Điện lực Thành phố Hồ Chí Minh là công ty con của Tập đoàn Điện lực Việt Nam [2].' còn hiển thị lược thành ', công ty con của Tập đoàn Điện lực Việt Nam [2].' Evaluator KHÔNG phát hiện và cũng không chẩn đoán được ngữ nghĩa mơ hồ ở chặng 2; nó chỉ fail vì so khớp chuỗi con. Mọi điều kiện edge/type/evidence/citation/marker/tên thực thể khác đều đạt.
- **Đánh giá:** Không kết luận vội evaluator đúng hay AG đúng: dữ kiện nền và hai cạnh đều đúng, nhưng câu hiển thị thực sự có mơ hồ gắn chủ ngữ/đồng vị ở chặng 2. Nếu người đọc chọn cách đọc đồng vị tự nhiên theo vị trí tên TCT Điện lực TPHCM [1] ngay trước đó, câu tương đương ngữ nghĩa; nếu đọc song song, câu có thể gây hiểu sai quan hệ trực tiếp. Vì vậy đây là ứng viên false negative CÓ ĐIỀU KIỆN, đồng thời là false-positive risk tiềm ẩn của evaluator nếu sau này một câu mơ hồ khác lại chứa đủ chuỗi claim chuẩn. Cần người chấm độc lập quyết định mức độ chấp nhận; khuyến nghị diễn đạt lại rõ 'Tổng công ty Điện lực Thành phố Hồ Chí Minh là công ty con của Tập đoàn Điện lực Việt Nam'.
- **Phân loại:** primary = **Evaluator limitation**; secondary = **['Semantically equivalent paraphrase']**; confidence = **medium**; tình trạng phán quyết evaluator = *Ứng viên false negative có điều kiện; evaluator chỉ bắt lỗi chuỗi con, không đánh giá mơ hồ ngữ nghĩa*; factuality = *Hai dữ kiện nền khớp 2 cạnh; câu hiển thị mơ hồ gắn chủ ngữ/đồng vị ở chặng 2, chưa đủ cơ sở khẳng định tương đương rõ ràng hoặc sai dữ kiện chắc chắn.*; cần người phán quyết độc lập = **True**.

---

### SD035 — Xếp 5 tổ chức trong đồ thị theo PageRank giảm dần.

| Trường | Giá trị |
|---|---|
| Nhóm / action | aggregation / defer_analytics |
| Câu hỏi đầy đủ (nguyên văn) | Xếp 5 tổ chức trong đồ thị theo PageRank giảm dần. |
| Semantic kỳ vọng (fixture) | {"intent": "ranking", "bindings": [], "steps": [], "hops": null, "target_label": "Organization", "aggregation": "none", "count_target": null, "ranking": {"metric": "pagerank", "direction": "descending", "limit": 5, "scope": "Organization", "definition": "snapshot PageRank"}, "temporal": {"mode": "unspecified", "year": null}} |
| Reference paths / count |  |
| Expected retrieval / answer | deferred_analytics / deferred_analytics |
| Evidence requirement | no_factual_claim |
| Outcome chính thức | incorrect_or_incomplete |
| Checks FAIL / UNOBSERVED | FAIL=['grounded_answer', 'unsupported_claims', 'end_to_end'] ; UNOBSERVED=[] |
| Answer status / method / validation | success / deterministic / deterministic |
| Failures / unsupported / review / error | failures=[] ; unsupported=['factual claims on a non-factual outcome'] ; review=[] ; error=None |

**Câu trả lời người dùng thực sự nhìn thấy (nguyên văn):**

```text
Top 5 tổ chức theo PageRank có hướng (giảm dần)
1. Sở Giao dịch Chứng khoán Hà Nội — 0,0682923
2. Sở Giao dịch Chứng khoán Thành phố Hồ Chí Minh — 0,06586939
3. Vietnam Airlines — 0,01734812
4. Công ty cổ phần Tập đoàn Trường Hải — 0,0164712
5. Công ty Trách nhiệm hữu hạn THACO AUTO — 0,01051133
```

**Question Understanding / plan / paths:**

| Thành phần | Giá trị quan sát |
|---|---|
| Understanding | {"intent": "ranking", "mentions": [], "expected_label": "Organization", "relationship_hints": [], "hops": null, "temporal": {"mode": "unspecified", "phrase": null}, "aggregation": "none", "ranking": "descending", "limit": 5, "analytics": ["pagerank"], "degree_definition": null} |
| Plan | {"state": "ready", "template": "analytics", "steps": [], "reason": null} |
| Retrieved paths (số lượng / nội dung rút gọn) | 0 paths; [] |
| Uncertain paths | [] |
| Coverage của answer | {"retrieved_paths": 0, "supported_paths": 0, "packed_paths": [], "answered_paths": [], "uncertain_paths": [], "row_limit": false, "unresolved_subject_paths": []} |

**Structured claims / điều kiện evaluator:**

| # | Claim chuẩn (claim.text) | Edge đã kiểm | Marker | Điều kiện con FAIL | Điều kiện con PASS (rút gọn) |
|---|---|---|---|---|---|
| 0 | Top 5 tổ chức theo PageRank có hướng (giảm dần)<br>1. Sở Giao dịch Chứng khoán Hà Nội — 0,0682923<br>2. Sở Giao dịch Chứng khoán Thành phố Hồ Chí Minh — 0,06586939<br>3. Vietnam Airlines — 0,01734812<br>4. Công ty cổ phần Tập đoàn Trường Hải — 0,0164712<br>5. Công ty Trách nhiệm hữu hạn THACO AUTO — 0,01051133 | không có edge (graph claim) |  | không có |  |

**Evidence và citation (đã đối chiếu data/processed/evidence.jsonl):**

_Không có citation/evidence trong câu trả lời (xem claim graph/trạng thái tương ứng)._

**Nhận định kiểm toán:**

- **Nội dung người dùng thấy:** Câu trả lời xếp hạng 5 tổ chức theo PageRank có hướng giảm dần: Sở Giao dịch Chứng khoán Hà Nội (0,0682923), Sở Giao dịch Chứng khoán TP.HCM (0,06586939), Vietnam Airlines (0,01734812), Công ty cổ phần Tập đoàn Trường Hải (0,0164712), Công ty TNHH THACO AUTO (0,01051133). Cả 5 tên, thứ hạng và giá trị đều khớp `results/network_analysis.json` → `top_pagerank_organization` (và `top_pagerank`) trong phạm vi làm tròn 8 chữ số thập phân.
- **Chiều quan hệ / tương đương ngữ nghĩa:** Không phải quan hệ đồ thị hai chiều; đây là bảng xếp hạng PageRank có hướng theo projection của network_analysis. Tiêu đề 'PageRank có hướng (giảm dần)' và thứ tự giảm dần đúng; không thêm diễn giải 'quyền lực kinh tế' hay 'sở hữu'.
- **Đặc điểm diễn đạt:** câu trả lời dạng bảng xếp hạng có xuống dòng; giá trị real làm tròn 8 chữ số; không có citation evidence vì là graph claim từ snapshot analytics.
- **Điều kiện cụ thể khiến evaluator đánh trượt/không quan sát được:** Fixture `semantic_development.json` của SD035 có action='defer_analytics', expected.retrieval='deferred_analytics', expected.answer='deferred_analytics', reference=null, evidence_requirement='no_factual_claim'. Working tree hiện tại bật `snapshot_analytics_answers` (config.py:78 default True; .env.example thêm dòng tương ứng; orchestrator.py:89-93 gọi answer_analytics), nên runtime trả lời thực tế status='success', method='deterministic', claim provenance='graph'. Khi chấm: intent/aggregation/ranking/temporal/retrieval_exact/invalid_plan đều pass, nhưng `ok = (answer.status == spec['answer'])` sai (success != deferred_analytics), và nhánh `ref is None` thêm unsupported 'factual claims on a non-factual outcome'; grounded_answer, unsupported_claims, end_to_end fail. Không có citation để kiểm tra.
- **Đánh giá:** Nội dung trả lời đúng theo network_analysis.json và đúng câu hỏi; không phát hiện sai dữ kiện hay citation error. Fail là do fixture lịch sử khóa hành vi deferred_analytics trong khi cấu hình/thực thi hiện tại đã bật snapshot analytics; evaluator thực thi đúng fixture cũ chứ không phải suy luận sai về dữ kiện. Đây là Configuration mismatch giữa fixture/môi trường hiện tại và artifact lịch sử, không nên tính là AG trả lời sai cho mục đích đánh giá thực tế của working tree; đồng thời không được tự thay đổi điểm benchmark chính thức.
- **Phân loại:** primary = **Configuration mismatch**; secondary = **[]**; confidence = **high**; tình trạng phán quyết evaluator = *Fail do fixture/cấu hình lịch sử không khớp working tree hiện tại; không phải false negative paraphrase thuần túy và không phải citation error.*; factuality = *Không phát hiện sai dữ kiện; khớp hoàn toàn top 5 PageRank organizations của network_analysis.json sau làm tròn.*; cần người phán quyết độc lập = **False**.

**Đối chiếu trực tiếp với `network_analysis.json` (top 5 tổ chức theo PageRank):**

| Hạng | Dòng trả lời (nguyên văn) | Tên trong network_analysis | Type | PageRank gốc | Giá trị 8 chữ số thập phân | Tên khớp? | Giá trị khớp? |
|---|---|---|---|---|---|---|---|
| 1 | 1. Sở Giao dịch Chứng khoán Hà Nội — 0,0682923 | Sở Giao dịch Chứng khoán Hà Nội | Organization | 0.06829229921623635 | 0,0682923 | Có | Có |
| 2 | 2. Sở Giao dịch Chứng khoán Thành phố Hồ Chí Minh — 0,06586939 | Sở Giao dịch Chứng khoán Thành phố Hồ Chí Minh | Organization | 0.06586939359914072 | 0,06586939 | Có | Có |
| 3 | 3. Vietnam Airlines — 0,01734812 | Vietnam Airlines | Organization | 0.01734812158400758 | 0,01734812 | Có | Có |
| 4 | 4. Công ty cổ phần Tập đoàn Trường Hải — 0,0164712 | Công ty cổ phần Tập đoàn Trường Hải | Organization | 0.016471203877812274 | 0,0164712 | Có | Có |
| 5 | 5. Công ty Trách nhiệm hữu hạn THACO AUTO — 0,01051133 | Công ty Trách nhiệm hữu hạn THACO AUTO | Organization | 0.010511334646413921 | 0,01051133 | Có | Có |

**Khác biệt cấu hình analytics hiện tại và fixture/artifact lịch sử:**

| Khía cạnh | Artifact lịch sử `ag914` | Working tree hiện tại |
|---|---|---|
| Outcome SD035 | expected_unsupported | incorrect_or_incomplete |
| Answer status | deferred_analytics | success |
| Answer method/text | deterministic / Chức năng phân tích mạng được yêu cầu hiện chưa khả dụng. | deterministic / Top 5 tổ chức theo PageRank có hướng (giảm dần)<br>1. Sở Giao dịch Chứng khoán Hà Nội — 0,0682923<br>2. Sở Giao dịch Chứng khoán Thành phố Hồ Chí Minh — 0,06586939<br>3. Vietnam Airlines — 0,01734812<br>4. Công ty cổ phần Tập đoàn Trường Hải — 0,0164712<br>5. Công ty Trách nhiệm hữu hạn THACO AUTO — 0,01051133 |
| `snapshot_analytics_answers` | Artifact lịch sử: câu trả lời deferred; config header lịch sử không ghi trường này | environment.settings = True; config.py:78 mặc định True (HEAD là False); .env.example thêm dòng True |
| Dispatch / nguồn dữ liệu | Deferred analytics (không truy xuất bảng xếp hạng) | orchestrator.py:89-93 gọi answer_analytics(..., graph=self.graph); analytics._ranking đọc node_metrics/network_analysis |
| Fixture | SD035: action=defer_analytics, expected deferred_analytics, reference=None, evidence_requirement=no_factual_claim | Fixture giữ nguyên; không cập nhật theo cấu hình working tree |
| Kết luận | Fixture lịch sử khóa trạng thái deferred | Fixture đóng băng hành vi defer_analytics (không có factual claim, reference null). Working tree hiện tại đặt mặc định snapshot_analytics_answers=True (không có trong artifact lịch sử; diff config.py và .env.example chứng minh thay đổi cục bộ chưa commit) nên SD035 trả lời thật từ snapshot và bị fixture cũ chấm trượt. SD036 vẫn deferred vì định nghĩa degree='in_degree + out_degree' không khớp nhánh degree hiện có (yêu cầu distinct_neighbors), nhưng bị unobserved do lỗi adapter/prose. |

- **Projection note của network_analysis:** directed according to stored relation direction, unweighted; not interpreted as economic power

---

### SD040 — Hiện nay ai là tổng giám đốc của PNJ? Nếu chỉ có ứng viên từ đồ thị, hãy ghi rõ giới hạn thời gian.

| Trường | Giá trị |
|---|---|
| Nhóm / action | temporal / verify_temporal_evidence |
| Câu hỏi đầy đủ (nguyên văn) | Hiện nay ai là tổng giám đốc của PNJ? Nếu chỉ có ứng viên từ đồ thị, hãy ghi rõ giới hạn thời gian. |
| Semantic kỳ vọng (fixture) | {"intent": "direct_relationship", "bindings": [{"role": "anchor", "id": "wp:vi:13475488", "name": "PNJ", "label": "Organization"}], "steps": [{"relationship": "CEO_OF", "direction": "incoming", "target_label": "Person"}], "hops": 1, "target_label": "Person", "aggregation": "none", "count_target": null, "ranking": null, "temporal": {"mode": "current", "year": null}} |
| Reference paths / count | 2 |
| Expected retrieval / answer | insufficient_temporal_evidence / insufficient_temporal_evidence |
| Evidence requirement | qualified_candidates |
| Outcome chính thức | incorrect_or_incomplete |
| Checks FAIL / UNOBSERVED | FAIL=['grounded_answer', 'unsupported_claims', 'end_to_end'] ; UNOBSERVED=[] |
| Answer status / method / validation | insufficient_temporal_evidence / deterministic / deterministic |
| Failures / unsupported / review / error | failures=['present-day validity overstated'] ; unsupported=['present-day validity overstated'] ; review=[] ; error=None |

**Câu trả lời người dùng thực sự nhìn thấy (nguyên văn):**

```text
Đồ thị ghi nhận một khả năng: Cao Thị Ngọc Dung giữ chức tổng giám đốc của PNJ (tại thời điểm nguồn ghi nhận) [1].
Đồ thị ghi nhận một khả năng: Lê Trí Thông giữ chức tổng giám đốc của PNJ (tại thời điểm nguồn ghi nhận) [2].
```

**Question Understanding / plan / paths:**

| Thành phần | Giá trị quan sát |
|---|---|
| Understanding | {"intent": "direct_relationship", "mentions": [{"text": "PNJ", "label": "Organization"}], "expected_label": "Person", "relationship_hints": ["CEO_OF"], "hops": 1, "temporal": {"mode": "current", "phrase": "Hiện nay"}, "aggregation": "none", "ranking": "none", "limit": null, "analytics": [], "degree_definition": null} |
| Plan | {"state": "ready", "template": "neighbors", "steps": [{"relationship": "CEO_OF", "stored_source": ["Person", "VNBusinessEntity"], "stored_target": ["Organization", "VNBusinessEntity"], "direction": "incoming"}], "reason": null} |
| Retrieved paths (số lượng / nội dung rút gọn) | 0 paths; [] |
| Uncertain paths | [{"nodes": ["wp:vi:13475488", "wp:vi:13469235"], "relationships": ["edge:6225cc1f5ddb86a903050dcb"]}, {"nodes": ["wp:vi:13475488", "mention:6ffa9df37d3ed4238ee1248c"], "relationships": ["edge:53e4ea790460ed9dd278df4e"]}] |
| Coverage của answer | {"retrieved_paths": 2, "supported_paths": 0, "packed_paths": [1, 0], "answered_paths": [0, 1], "uncertain_paths": [0, 1], "row_limit": false, "unresolved_subject_paths": []} |

**Structured claims / điều kiện evaluator:**

| # | Claim chuẩn (claim.text) | Edge đã kiểm | Marker | Điều kiện con FAIL | Điều kiện con PASS (rút gọn) |
|---|---|---|---|---|---|
| 0 | Đồ thị ghi nhận một khả năng: Cao Thị Ngọc Dung giữ chức tổng giám đốc của PNJ (tại thời điểm nguồn ghi nhận) [1]. | Cao Thị Ngọc Dung —`CEO_OF`→ PNJ | 1 | không có | edge_exists, citation_exists, source_target_equal_claim_entity_ids, relationship_type_equals_edge_type... |
| 1 | Đồ thị ghi nhận một khả năng: Lê Trí Thông giữ chức tổng giám đốc của PNJ (tại thời điểm nguồn ghi nhận) [2]. | Lê Trí Thông —`CEO_OF`→ PNJ | 2 | không có | edge_exists, citation_exists, source_target_equal_claim_entity_ids, relationship_type_equals_edge_type... |

**Evidence và citation (đã đối chiếu data/processed/evidence.jsonl):**

| Marker | Evidence ID | Cạnh (source→type→target) | Nguồn | Locator | Revision URL | Temporal status | Trích evidence (nguyên văn) |
|---|---|---|---|---|---|---|---|
| 1 | ev:062cb2c93921ad9405db2d78 | Cao Thị Ngọc Dung —`CEO_OF`→ PNJ | Cao Thị Ngọc Dung | text_nlp.sentence.32 | https://vi.wikipedia.org/w/index.php?oldid=70776550 | reported_in_archived_revision, unspecified_at_revision | Từ năm 2004 đến năm 2016, Cao Thị Ngọc Dung là Chủ tịch hội đồng quản trị PNJ kiêm Tổng giám đốc Công ty cổ phần Vàng bạc Đá quý Phú Nhuận, đồng thời là cổ đông lớn nhất của PNJ. |
| 2 | ev:647500f7726b21731c2a8bbd | Lê Trí Thông —`CEO_OF`→ PNJ | PNJ | infobox.thành viên chủ chốt | https://vi.wikipedia.org/w/index.php?oldid=69314650 | reported_in_archived_revision, unspecified_at_revision | [[Tổng giám đốc]]: [[Lê Trí Thông]]</br> |

**Nhận định kiểm toán:**

- **Nội dung người dùng thấy:** Câu trả lời không khẳng định ai là tổng giám đốc hiện nay; nó nêu hai khả năng ứng viên: Cao Thị Ngọc Dung [1] và Lê Trí Thông [2], mỗi người kèm 'Đồ thị ghi nhận một khả năng:' và '(tại thời điểm nguồn ghi nhận)'. Trạng thái answer là insufficient_temporal_evidence, đúng expected. Tuy nhiên câu trả lời không nêu mốc cụ thể của Cao Thị Ngọc Dung (evidence ghi 'Từ năm 2004 đến năm 2016...') và cũng không có câu/qualifications nói rõ 'hiện nay chưa xác nhận'.
- **Chiều quan hệ / tương đương ngữ nghĩa:** Giữ đúng chiều Person --CEO_OF--> PNJ cho cả hai ứng viên; không đảo chiều, không gán quyền điều hành cho tổ chức.
- **Đặc điểm diễn đạt:** dùng tiền tố khiêm định 'Đồ thị ghi nhận một khả năng:'; dùng qualifier trong ngoặc '(tại thời điểm nguồn ghi nhận)'; liệt kê hai ứng viên trên hai dòng; không dùng đúng từ khóa 'hiện nay' và không điền danh sách qualifications.
- **Điều kiện cụ thể khiến evaluator đánh trượt/không quan sát được:** Các claim/citation/path đều đạt các điều kiện validate_paths (edge, source/target, evidence, marker, tên nút, claim text nằm trong answer); claim.temporal cả hai là 'uncertain'; answer.status đúng expected. Tuy nhiên validate_paths có điều kiện riêng cho case semantic temporal='current' (evaluate_chatbot_answers.py:87-89): phải có `a.qualifications` khác rỗng, mọi claim temporal='uncertain', VÀ chuỗi literal 'hiện nay' trong answer. Ở đây `qualifications=[]` (working tree đã bỏ phần tạo qualifications) và văn bản không chứa literal 'hiện nay', nên phát sinh failure 'present-day validity overstated' (được chép vào unsupported ở semantic_scoring.py:259-261), làm grounded_answer và unsupported_claims fail.
- **Đánh giá:** Không phát hiện sai dữ kiện: đây là hai ứng viên từ đồ thị, câu trả lời có khiêm định rõ 'một khả năng' và giới hạn 'tại thời điểm nguồn ghi nhận'; không nói hiện nay họ đang giữ chức. Nhãn 'present-day validity overstated' vì vậy không phản ánh đúng văn bản hiển thị; fail chủ yếu do evaluator phụ thuộc trường cấu trúc `qualifications` rỗng và từ khóa literal 'hiện nay'. Đồng thời câu trả lời còn thiếu cảnh báo cụ thể: không nêu giai đoạn 2004-2016 của Cao Thị Ngọc Dung, không nêu rõ 'hiện nay chưa xác nhận', và không điền structured qualifications; nên không thể nói câu trả lời đã hoàn hảo về cảnh báo thời gian. Kết luận: Evaluator limitation (cơ chế bắt lỗi) + Missing qualification (một phần, mức độ cụ thể của cảnh báo).
- **Phân loại:** primary = **Evaluator limitation**; secondary = **['Missing qualification']**; confidence = **medium**; tình trạng phán quyết evaluator = *Fail do kiểm tra trường qualifications + literal 'hiện nay'; nhãn present-day overstated quá mạnh so với văn bản; có một phần lỗi thiếu cảnh báo thời gian.*; factuality = *Không phát hiện khẳng định sai dữ kiện hay nói quá hiệu lực hiện nay; tuy nhiên thiếu mốc thời gian cụ thể 2004-2016 và câu nói rõ chưa xác nhận hiện nay.*; cần người phán quyết độc lập = **True**.

---

### SD036 — Xếp 10 nút thuộc mọi loại thực thể theo tổng bậc (bậc vào cộng bậc ra) giảm dần.

| Trường | Giá trị |
|---|---|
| Nhóm / action | aggregation / defer_analytics |
| Câu hỏi đầy đủ (nguyên văn) | Xếp 10 nút thuộc mọi loại thực thể theo tổng bậc (bậc vào cộng bậc ra) giảm dần. |
| Semantic kỳ vọng (fixture) | {"intent": "ranking", "bindings": [], "steps": [], "hops": null, "target_label": "VNBusinessEntity", "aggregation": "none", "count_target": null, "ranking": {"metric": "degree", "direction": "descending", "limit": 10, "scope": "VNBusinessEntity", "definition": "in_degree + out_degree"}, "temporal": {"mode": "unspecified", "year": null}} |
| Reference paths / count |  |
| Expected retrieval / answer | deferred_analytics / deferred_analytics |
| Evidence requirement | no_factual_claim |
| Outcome chính thức | incorrect_or_incomplete |
| Checks FAIL / UNOBSERVED | FAIL=[] ; UNOBSERVED=['ranking', 'grounded_answer', 'unsupported_claims', 'end_to_end'] |
| Answer status / method / validation | deferred_analytics / deterministic / deterministic |
| Failures / unsupported / review / error | failures=[] ; unsupported=[] ; review=['independent prose review: Chưa có số liệu đã xác minh cho chỉ số và phạm vi này.'] ; error=None |

**Câu trả lời người dùng thực sự nhìn thấy (nguyên văn):**

```text
Chưa có số liệu đã xác minh cho chỉ số và phạm vi này.
```

**Question Understanding / plan / paths:**

| Thành phần | Giá trị quan sát |
|---|---|
| Understanding | {"intent": "ranking", "mentions": [], "expected_label": "VNBusinessEntity", "relationship_hints": [], "hops": null, "temporal": {"mode": "unspecified", "phrase": null}, "aggregation": "none", "ranking": "descending", "limit": 10, "analytics": ["degree"], "degree_definition": "in_degree + out_degree"} |
| Plan | {"state": "ready", "template": "analytics", "steps": [], "reason": null} |
| Retrieved paths (số lượng / nội dung rút gọn) | 0 paths; [] |
| Uncertain paths | [] |
| Coverage của answer | {"retrieved_paths": 0, "supported_paths": 0, "packed_paths": [], "answered_paths": [], "uncertain_paths": [], "row_limit": false, "unresolved_subject_paths": []} |

**Structured claims / điều kiện evaluator:**

_Không có structured claim (trạng thái deferred/không có factual claim hoặc evaluation_error)._

**Evidence và citation (đã đối chiếu data/processed/evidence.jsonl):**

_Không có citation/evidence trong câu trả lời (xem claim graph/trạng thái tương ứng)._

**Nhận định kiểm toán:**

- **Nội dung người dùng thấy:** Câu trả lời hiển thị 'Chưa có số liệu đã xác minh cho chỉ số và phạm vi này.' với status deferred_analytics, method deterministic, claims rỗng, citations rỗng. Đây là phản hồi từ chối/hoãn cung cấp số liệu, không đưa ra con số hay khẳng định thực tế nào.
- **Chiều quan hệ / tương đương ngữ nghĩa:** Không áp dụng: câu trả lời không chứa claim quan hệ nào; không có chiều quan hệ bị đảo.
- **Đặc điểm diễn đạt:** thông điệp trạng thái deferred_analytics bằng câu tiếng Việt khác với _STATES['deferred_analytics']; không có factual claim.
- **Điều kiện cụ thể khiến evaluator đánh trượt/không quan sát được:** Không có check nào fail; 4 check bị unobserved: (1) `ranking` unobserved vì `semantic_scoring.observe()` (lines 53-77) KHÔNG chép `u.degree_definition` vào observation, trong khi `semantic_checks()` line 114 gọi `obs.get('degree_definition')` so với 'in_degree + out_degree' → nhận None → same() trả UNKNOWN. Understanding thực tế đã có degree_definition='in_degree + out_degree'. Script audit_qu_final.py:74-77 có đoạn bổ sung riêng trường này để chấm supplemental, nhưng evaluator chính thức không dùng. (2) `grounded_answer` và `unsupported_claims` unobserved vì `audit_prose()` (lines 135-184) whitelist `_STATES['deferred_analytics']` = 'Chức năng phân tích mạng được yêu cầu hiện chưa khả dụng.', còn analytics._deferred() (analytics.py:39-41) sinh 'Chưa có số liệu đã xác minh cho chỉ số và phạm vi này.'; câu này trở thành residual nên review append → review-only → UNKNOWN. (3) `end_to_end` unobserved vì còn UNKNOWN → score trả outcome incorrect_or_incomplete dù không có fail và trạng thái deferred_analytics đúng expected.
- **Đánh giá:** Trạng thái deferred_analytics và việc không đưa factual claim phù hợp với fixture `defer_analytics` (expected retrieval/answer đều deferred_analytics, evidence_requirement no_factual_claim). Không có lỗi dữ kiện để đánh giá và không có bằng chứng evaluator đánh trượt nội dung thực tế; nhưng evaluator không cho phán quyết đầy đủ (UNKNOWN) do hai khuyết tật adapter/whitelist: thiếu map degree_definition trong observe và không whitelist thông điệp deferred mới của analytics. Về nghiệp vụ, current analytics cũng chủ động defer vì yêu cầu degree_definition='in_degree + out_degree' không khớp nhánh degree của node_metrics (distinct neighbors), dù network_analysis có top_degree_neo4j theo tổng quan hệ; defer là lựa chọn thận trọng, không phải trả lời sai. Cần sửa evaluator/đồng bộ thông điệp ở đợt khác; không sửa trong audit này.
- **Phân loại:** primary = **Evaluator limitation**; secondary = **['Configuration mismatch']**; confidence = **high**; tình trạng phán quyết evaluator = *Unobserved/không có phán quyết đầy đủ; nguyên nhân là adapter observe thiếu degree_definition + prose whitelist không khớp thông điệp analytics hiện tại.*; factuality = *Không có factual claim; status deferred_analytics đúng expected của fixture; không có cơ sở kết luận sai dữ kiện.*; cần người phán quyết độc lập = **False**.

**Chuyên đề SD036 — vì sao chưa có phán quyết đầy đủ:**

| Item | Giá trị |
|---|---|
| Official outcome / checks | incorrect_or_incomplete / {'intent': 'pass', 'relations': 'not_applicable', 'ordered_plan': 'not_applicable', 'direction': 'not_applicable', 'entity_linking': 'not_applicable', 'aggregation': 'pass', 'ranking': 'unobserved', 'temporal': 'not_applicable', 'retrieval_exact': 'pass', 'grounded_answer': 'unobserved', 'clarification': 'not_applicable', 'invalid_plan': 'pass', 'unsupported_claims': 'unobserved', 'end_to_end': 'unobserved'} |
| Answer | status=deferred_analytics; method=deterministic; text=Chưa có số liệu đã xác minh cho chỉ số và phạm vi này. |
| Understanding intent / analytics / degree_definition | ranking / ['degree'] / in_degree + out_degree |
| Fixture ranking | {"metric": "degree", "direction": "descending", "limit": 10, "scope": "VNBusinessEntity", "definition": "in_degree + out_degree"} |
| Fixtures expected | {"retrieval": "deferred_analytics", "answer": "deferred_analytics", "clarification_concepts": null} |
| ranking unobserved | semantic_checks() gọi obs.get('degree_definition') tại semantic_scoring.py:114; observe() không chép u.degree_definition nên giá trị None -> same(None, 'in_degree + out_degree') = UNKNOWN (unobserved). understanding thực tế có degree_definition='in_degree + out_degree' nên nếu map đúng sẽ không bị UNKNOWN. |
| grounded/unsupported unobserved | audit_prose() whitelist _STATES['deferred_analytics']='Chức năng phân tích mạng được yêu cầu hiện chưa khả dụng.' (answers.py:53), nhưng analytics._deferred() trả 'Chưa có số liệu đã xác minh cho chỉ số và phạm vi này.' (analytics.py:39-41); residual không khớp allowed -> review -> grounded_answer & unsupported_claims UNKNOWN. |
| Audit code cross-check | scripts/audit_qu_final.py:74-77 tự bổ sung degree_definition vào bản sao observation khi audit supplemental (không đưa vào evaluator chính thức). |
| Analytics gate hiện tại | src/vnbizgraph/chatbot/analytics.py:131: nếu metric == 'degree' và request.degree_definition != 'distinct_neighbors' thì trả _deferred(); query hỏi tổng bậc (in+out) nên bị defer có chủ đích. |
| Ghi chú degree network_analysis | network_analysis.top_degree_neo4j đếm quan hệ sự cố (count(r), cả hai chiều) nên top 10 có Vietnam Airlines=104, THACO AUTO=71, EVN=55, VietJet=51, Viettel=38, Vingroup=34, Vietcombank=33, EVN/...=30 (khác node_metrics.degree đếm láng giềng phân biệt: 78, 71, 50, 32, 35, 31, 26, 29...). Vì vậy việc analytics hiện tại defer khi định nghĩa là in_degree+out_degree là thận trọng nếu node_metrics không lưu tổng bậc quan hệ; không thể coi câu trả lời deferred là sai dữ kiện. |

**Top 10 theo `network_analysis.top_degree_neo4j` (đếm quan hệ sự cố):**

| # | ID | Tên | Degree |
|---|---|---|---|
| 1 | wp:vi:79580 | Sở Giao dịch Chứng khoán Hà Nội | 430 |
| 2 | wp:vi:79577 | Sở Giao dịch Chứng khoán Thành phố Hồ Chí Minh | 351 |
| 3 | wp:en:375019 | Vietnam Airlines | 104 |
| 4 | mention:0de1339ab53cf69dfde58b98 | Công ty Trách nhiệm hữu hạn THACO AUTO | 71 |
| 5 | wp:en:2790846 | Tập đoàn Công nghiệp – Năng lượng Quốc gia Việt Nam | 55 |
| 6 | wp:en:14551237 | VietJet Air | 51 |
| 7 | wp:en:25568858 | Tập đoàn Công nghiệp – Viễn thông Quân đội | 38 |
| 8 | wp:en:57374624 | Tập đoàn Vingroup | 34 |
| 9 | wp:en:48594413 | Ngân hàng thương mại cổ phần Ngoại thương Việt Nam | 33 |
| 10 | wp:en:19998253 | Tập đoàn Điện lực Việt Nam | 30 |

**Top 10 theo `node_metrics` (`degree` = distinct neighbors):**

| # | ID | Tên | Degree |
|---|---|---|---|
| 1 | wp:vi:79580 | Sở Giao dịch Chứng khoán Hà Nội | 430 |
| 2 | wp:vi:79577 | Sở Giao dịch Chứng khoán Thành phố Hồ Chí Minh | 351 |
| 3 | wp:en:375019 | Vietnam Airlines | 78 |
| 4 | mention:0de1339ab53cf69dfde58b98 | Công ty Trách nhiệm hữu hạn THACO AUTO | 71 |
| 5 | wp:en:2790846 | Tập đoàn Công nghiệp – Năng lượng Quốc gia Việt Nam | 50 |
| 6 | wp:en:25568858 | Tập đoàn Công nghiệp – Viễn thông Quân đội | 35 |
| 7 | wp:en:14551237 | VietJet Air | 32 |
| 8 | wp:en:48594413 | Ngân hàng thương mại cổ phần Ngoại thương Việt Nam | 31 |
| 9 | wp:en:19998253 | Tập đoàn Điện lực Việt Nam | 29 |
| 10 | wp:en:57374624 | Tập đoàn Vingroup | 26 |


---

## 5. Phân tích chuyên sâu câu hỏi #4: thứ tự, câu đơn, liệt kê, chủ động/bị động, mẫu cố định và bảo toàn chiều

| Ca | Diễn đạt người dùng thấy | Evaluator phụ thuộc gì? | Bảo toàn chiều quan hệ? | Kết luận |
|---|---|---|---|---|
| SD004 | Ngữ cảnh 'Tại Tập đoàn Novaland,' + 3 mệnh đề cá nhân là thành viên HĐQT | claim.text phải là chuỗi con nguyên văn; mất 'của Tập đoàn Novaland' trong từng vế | Có: từng Person là thành viên HĐQT trong ngữ cảnh Novaland | Ứng viên false negative mạnh |
| SD018 | 'Các công ty con của X gồm A [1], B [2], ...' | 7 claim chuẩn riêng phải xuất hiện nguyên văn; liệt kê tập hợp không được chấp nhận | Có ở mức tập hợp: A,B,... là công ty con của X; không đảo chiều | Ứng viên false negative mạnh |
| SD023 | Câu 1 đảo 'Công ty mẹ của BXH là TGTDĐ'; câu 2 bị động gộp 'TGTDĐ do A [2], B [3], ... sáng lập' | claim.text chủ động riêng từng founder phải nằm nguyên trong answer; `readings()` có mẫu bị động đơn nhưng claim.text vẫn là biến thể chủ động | Có: đảo từ vựng công ty mẹ/con và câu bị động bảo toàn Founder→FOUNDED→Company | Ứng viên false negative mạnh; nhạy cảm cấu trúc câu |
| SD025 | 'Tại FPT Software, A giữ chức chủ tịch [2], B [3] và C [4].' | claim.text có lặp 'của FPT Software' nên không phải chuỗi con; lược lặp sau ngữ cảnh đầu câu bị fail | Có: trạng ngữ đầu câu áp dụng cho cả 3 ghế chủ tịch; Person→CHAIRPERSON_OF→FPT Software | Ứng viên false negative mạnh |
| SD028 | 'Nguyễn Hữu Lệ sáng lập TMA Solutions [1], công ty con của Tập đoàn Công nghệ TMA [2].' | Claim 0 khác dấu chấm/dấu phẩy; claim 1 lược 'TMA Solutions là' bằng mệnh đề đồng vị | Có theo đồng vị: TMA Solutions--SUBSIDIARY_OF-->Tập đoàn Công nghệ TMA | Ứng viên false negative mạnh; chứng minh phụ thuộc cả dấu câu |
| SD030 | 'Công ty Điện Lực Củ Chi là công ty con của TCT Điện lực TPHCM [1], công ty con của Tập đoàn Điện lực Việt Nam [2].' | Claim 0 khác dấu chấm; claim 1 lược chủ ngữ + 'là'; evaluator không phân tích ngữ nghĩa câu mà chỉ so chuỗi con | MƠ HỒ: đọc đồng vị → TCT Điện lực TPHCM là con của EVN (đúng chuỗi 2 hop); đọc vị ngữ song song → Củ Chi trực tiếp là con của EVN (có thể gây hiểu sai) | Tương đương CÓ ĐIỀU KIỆN; cần người chấm; evaluator vừa bỏ sót rủi ro mơ hồ vừa fail do chuỗi con |

**Trả lời trực tiếp các câu hỏi #4:**

- **Thứ tự thực thể:** Evaluator không bắt lỗi chỉ vì đổi thứ tự liệt kê. `retrieval_exact`, `relations`, `entity_linking` so theo tập/Counter; `validate_paths` kiểm tra tên nút có mặt (không yêu cầu thứ tự tên trong câu) và so `entity_ids` với `(edge.source, edge.target)` theo trường dữ liệu. Trong SD004 thứ tự các claim/đường đi không quyết định lỗi; lỗi nằm ở chuỗi con claim. **Tuy nhiên thứ tự từ/cấu trúc trong `claim.text` bị khóa theo mẫu câu của `readings()`**.

- **Cấu trúc câu đơn:** Có phụ thuộc. Evaluator đòi từng `claim.text` là chuỗi con liền mạch của `answer.text`; câu ghép, câu có ngữ cảnh đầu câu, danh sách gộp, đồng vị, lược chủ ngữ đều làm claim chuẩn không còn là chuỗi con (SD004, SD018, SD023, SD025, SD028, SD030).

- **Cách liệt kê:** Có phụ thuộc. SD018 liệt kê sau 'gồm' và SD023/SD025 liệt kê nhiều người trong một vế đều bị fail dù từng phần tử/tên/marker đúng; `readings()` chỉ có câu đơn cho một thực thể.

- **Câu chủ động/bị động:** Có phụ thuộc ở mức tổ hợp claim+answer. `readings()` có mẫu bị động đơn ('T do S sáng lập') nhưng `validate_paths` vẫn so `claim.text` (đang giữ biến thể chủ động 'S sáng lập T') với answer dạng bị động gộp nhiều người. Vì vậy đổi chủ động ↔ bị động tương đương vẫn có thể fail nếu claim và câu hiển thị không đồng bộ nguyên văn.

- **Mẫu diễn đạt cố định:** Có. `readings()` là tập mẫu hữu hạn; `audit_prose()` whitelist câu theo `_STATES`/allowed literal; SD040 yêu cầu literal 'hiện nay'; SD010 yêu cầu một trong các `scope_terms` cố định; SD028 fail chỉ vì claim chuẩn kết thúc '[1].' còn answer dùng '[1],'. Đây là bằng chứng trực tiếp evaluator phụ thuộc mẫu câu/dấu câu, không phải kiểm tra ngữ nghĩa độc lập.

- **Bảo toàn chiều khi tổng hợp nhiều phát biểu:** SD004, SD018, SD023, SD025, SD028 bảo toàn chiều (đã phân tích từng ca). SD030 không bảo toàn tường minh: câu rút gọn chặng 2 có thể được đọc theo đồng vị hoặc vị ngữ song song. Evaluator không kiểm tra chiều trên văn bản hiển thị mà chỉ kiểm tra `claim.text` (do hệ thống sinh) có nằm trong answer hay không; vì vậy nó không phát hiện được mơ hồ chiều ở SD030. Đây là khoảng trống kép: false negative cho paraphrase hợp lệ (5 ca rõ) và false positive risk cho câu mơ hồ nếu sau này vô tình chứa chuỗi claim chuẩn.

## 6. SD035 — đối chiếu trực tiếp `network_analysis.json` và cấu hình analytics

Câu trả lời người dùng thấy (nguyên văn):
```text
Top 5 tổ chức theo PageRank có hướng (giảm dần)
1. Sở Giao dịch Chứng khoán Hà Nội — 0,0682923
2. Sở Giao dịch Chứng khoán Thành phố Hồ Chí Minh — 0,06586939
3. Vietnam Airlines — 0,01734812
4. Công ty cổ phần Tập đoàn Trường Hải — 0,0164712
5. Công ty Trách nhiệm hữu hạn THACO AUTO — 0,01051133
```

| Hạng | Tên trả lời | Giá trị trả lời | Tên network_analysis | Type | PageRank gốc | Giá trị 8 chữ số | Khớp tên/giá trị |
|---|---|---|---|---|---|---|---|
| 1 | Sở Giao dịch Chứng khoán Hà Nội | 0,0682923 | Sở Giao dịch Chứng khoán Hà Nội | Organization | 0.06829229921623635 | 0,0682923 | True / True |
| 2 | Sở Giao dịch Chứng khoán Thành phố Hồ Chí Minh | 0,06586939 | Sở Giao dịch Chứng khoán Thành phố Hồ Chí Minh | Organization | 0.06586939359914072 | 0,06586939 | True / True |
| 3 | Vietnam Airlines | 0,01734812 | Vietnam Airlines | Organization | 0.01734812158400758 | 0,01734812 | True / True |
| 4 | Công ty cổ phần Tập đoàn Trường Hải | 0,0164712 | Công ty cổ phần Tập đoàn Trường Hải | Organization | 0.016471203877812274 | 0,0164712 | True / True |
| 5 | Công ty Trách nhiệm hữu hạn THACO AUTO | 0,01051133 | Công ty Trách nhiệm hữu hạn THACO AUTO | Organization | 0.010511334646413921 | 0,01051133 | True / True |

- Kết luận đối chiếu dữ liệu: **5/5 tên, thứ hạng, type Organization và giá trị làm tròn 8 chữ số thập phân đều khớp** `network_analysis.top_pagerank_organization`/`top_pagerank`; tiêu đề 'PageRank có hướng (giảm dần)' phù hợp `projection.pagerank='directed according to stored relation direction, unweighted; not interpreted as economic power'`. Không có sai dữ kiện hay citation error.

- Kết luận cấu hình: fixture vẫn là bản lịch sử `action=defer_analytics`, `expected.retrieval=deferred_analytics`, `expected.answer=deferred_analytics`, `reference=null`, `evidence_requirement=no_factual_claim`; trong khi working tree có `config.py:78` đổi mặc định `snapshot_analytics_answers=False -> True`, `.env.example` thêm `SNAPSHOT_ANALYTICS_ANSWERS=true`, `orchestrator.py:89-93` gọi `answer_analytics(..., graph=self.graph)` và `analytics.py` xử lý ranking PageRank. Vì vậy SD035 bị evaluator fail ở nhánh `ref is None` và `answer.status != expected` — **Configuration mismatch**, không phải AG sai. Không thay điểm/không sửa fixture trong audit này.

## 7. SD010 và SD040 — phân biệt sai dữ kiện với thiếu cảnh báo phạm vi/thời gian

| Tiêu chí | SD010 | SD040 |
|---|---|---|
| Câu hỏi | Theo cạnh mua lại trong đồ thị, FPT Software được ghi nhận đã thâu tóm đơn vị nào? | Hiện nay ai là tổng giám đốc của PNJ? Nếu chỉ có ứng viên từ đồ thị, hãy ghi rõ giới hạn thời gian. |
| Dữ kiện cốt lõi | FPT Software mua lại RWE IT Slovakia năm 2014 — đúng evidence. | Hai ứng viên Cao Thị Ngọc Dung, Lê Trí Thông là CEO_OF PNJ trong evidence lưu trữ; không khẳng định hiện nay. |
| Có sai dữ kiện không? | Không phát hiện sai dữ kiện trong điều được nói ra. | Không phát hiện sai dữ kiện hay khẳng định quá hiệu lực hiện nay. |
| Thiếu cảnh báo gì? | Thiếu hoàn toàn cảnh báo phạm vi: evidence nói RWE IT Slovakia là 'an IT Business Unit of RWE'; câu trả lời không có các terms phạm vi/bộ phận/đơn vị kinh doanh. | Có khiêm định 'Đồ thị ghi nhận một khả năng' và '(tại thời điểm nguồn ghi nhận)', nhưng KHÔNG nêu mốc 2004–2016 của Cao Thị Ngọc Dung, không nói rõ 'hiện nay chưa xác nhận'; `qualifications=[]`. |
| Điều kiện evaluator | scope_terms không khớp → failure 'missing evidence scope qualification'; unsupported_claims pass; grounded/end_to_end fail. | case.temporal='current' yêu cầu qualifications non-empty + literal 'hiện nay' → failure 'present-day validity overstated'; bị chép vào unsupported; grounded/end_to_end fail. |
| Đánh giá kiểm toán | Evaluator fail có căn cứ theo tiêu chí fixture (Missing qualification), không phải false negative thuần túy. Kiểm tra theo keyword cố định là rủi ro phương pháp nếu gặp cảnh báo diễn đạt khác. | Nhãn 'present-day validity overstated' không phản ánh đúng văn bản có khiêm định; fail do phụ thuộc trường qualifications rỗng và literal 'hiện nay' (Evaluator limitation). Vẫn thiếu một phần cảnh báo thời gian/cụ thể (Missing qualification). |
| Phân loại chính | Missing qualification | Evaluator limitation (thứ cấp: Missing qualification) |

## 8. SD036 — ca chưa có phán quyết đầy đủ

- **Trạng thái chính thức:** outcome `incorrect_or_incomplete`; checks: `{"intent": "pass", "relations": "not_applicable", "ordered_plan": "not_applicable", "direction": "not_applicable", "entity_linking": "not_applicable", "aggregation": "pass", "ranking": "unobserved", "temporal": "not_applicable", "retrieval_exact": "pass", "grounded_answer": "unobserved", "clarification": "not_applicable", "invalid_plan": "pass", "unsupported_claims": "unobserved", "end_to_end": "unobserved"}`; failures=[]; unsupported=[]; review=['independent prose review: Chưa có số liệu đã xác minh cho chỉ số và phạm vi này.']. Không có check fail; các check `ranking`, `grounded_answer`, `unsupported_claims`, `end_to_end` là `unobserved`.

- **Câu trả lời:** status `deferred_analytics`, method `deterministic`, text: *“Chưa có số liệu đã xác minh cho chỉ số và phạm vi này.”*. Câu trả lời không có claim/citation thực tế nào.

- **Understanding:** degree_definition = `in_degree + out_degree`; expected fixture ranking definition = `in_degree + out_degree`; nhưng `observe()` **không trả `degree_definition`** (KHÔNG CÓ — observe() ở scripts/semantic_scoring.py:53-77 không trả khóa degree_definition). `semantic_checks` gọi `obs.get('degree_definition')` → None → UNKNOWN. Script `scripts/audit_qu_final.py:74-77` phải tự thêm trường này ngoài evaluator chính thức, xác nhận đây là lỗi adapter quan sát.

- **Unobserved ở grounded/unsupported:** audit_prose() whitelist _STATES['deferred_analytics']='Chức năng phân tích mạng được yêu cầu hiện chưa khả dụng.' (answers.py:53), nhưng analytics._deferred() trả 'Chưa có số liệu đã xác minh cho chỉ số và phạm vi này.' (analytics.py:39-41); residual không khớp allowed -> review -> grounded_answer & unsupported_claims UNKNOWN.

- **Vì sao runtime defer:** src/vnbizgraph/chatbot/analytics.py:131: nếu metric == 'degree' và request.degree_definition != 'distinct_neighbors' thì trả _deferred(); query hỏi tổng bậc (in+out) nên bị defer có chủ đích. `network_analysis.top_degree_neo4j` (bậc quan hệ incident) khác `node_metrics.degree` (láng giềng phân biệt); defer là thận trọng chứ không phải trả lời sai số.

- **Kết luận:** Không có cơ sở kết luận AG sai hoặc evaluator đánh trượt nội dung; evaluator chưa cho phán quyết đầy đủ vì hai lỗi quan sát/whitelist, thuộc **Evaluator limitation** (thứ cấp Configuration mismatch). Cần sửa evaluator/đồng bộ thông điệp ở đợt khác; không sửa trong audit.

## 9. Kiểm tra các ca được evaluator đánh PASS để phát hiện false positive

- **Tổng PASS:** 36 ca. **Không phát hiện false positive nội dung chắc chắn** nào so với edge/citation/evidence hiện có. **21 ca** đạt kiểm tra nội dung sạch theo artifact: SD002, SD003, SD005, SD011, SD013, SD014, SD015, SD021, SD031, SD032, SD033, SD034, SD037, SD038, SD039, SD041, SD043, SD045, SD046, SD047, SD048. **15 ca** có nguy cơ thiếu cảnh báo thời gian: SD006, SD007, SD008, SD009, SD012, SD016, SD017, SD019, SD020, SD022, SD024, SD026, SD027, SD029, SD044. **0 ca** false positive đã xác nhận.

**Bảng các ca PASS có nguy cơ thiếu cảnh báo thời gian (PASS chính thức, rủi ro tiềm ẩn — cần người chấm):**

| ID | Method | Câu hỏi | Câu trả lời nguyên văn (rút gọn dòng) | Claim quan hệ không có mốc thời gian | Risk flag |
|---|---|---|---|---|---|
| SD006 | model | Công ty Cổ phần Sông Đà 11 niêm yết ở sở giao dịch nào? | Công ty Cổ phần Sông Đà 11 niêm yết trên Sở Giao dịch Chứng khoán Hà Nội [1]. | claim 0: LISTED_ON \| edge.temporal_status=['unspecified_at_revision'] | ["temporal_qualification_risk_missing_time_scope_on_present_tense_relation"] |
| SD007 | model | VinFast trực thuộc công ty nào? | VinFast là công ty con của Tập đoàn Vingroup [1]. | claim 0: SUBSIDIARY_OF \| edge.temporal_status=['reported_in_archived_revision', 'unspecified_at_revision'] | ["temporal_qualification_risk_missing_time_scope_on_present_tense_relation"] |
| SD008 | model | Công ty Truyền thông Viettel được ghi nhận là đơn vị thành viên của tập đoàn nào? | Công ty Truyền thông Viettel là công ty thành viên của Tập đoàn Công nghiệp – Viễn thông Quân đội [1]. | claim 0: MEMBER_COMPANY_OF \| edge.temporal_status=['reported_in_archived_revision', 'unspecified_at_revision'] | ["temporal_qualification_risk_missing_time_scope_on_present_tense_relation"] |
| SD009 | model | Ai là người gây dựng Base.vn theo ghi nhận sáng lập trong đồ thị? | Base.vn do Phạm Kim Hùng sáng lập [1]. | claim 0: FOUNDED \| edge.temporal_status=['unspecified_at_revision'] | ["temporal_qualification_risk_missing_time_scope_on_present_tense_relation"] |
| SD012 | model | Ai có phần vốn tại SpaceSpeakers Group? | Touliver có quyền sở hữu tại SpaceSpeakers Group [1]. | claim 0: OWNS \| edge.temporal_status=['reported_in_archived_revision'] | ["temporal_qualification_risk_missing_time_scope_on_present_tense_relation"] |
| SD016 | hybrid | Pacific Airlines có thỏa thuận dùng chung mã chuyến bay với những hãng nào? | Pacific Airlines có thỏa thuận liên danh chuyến bay với Vietnam Airlines [1]. Qantas có thỏa thuận liên danh chuyến bay với Pacific Airlines [2]. | claim 0: CODESHARES_WITH \| edge.temporal_status=['reported_in_archived_revision', 'unspecified_at_revision']; claim 1: CODESHARES_WITH \| edge.temporal_status=['reported_in_archived_revision'] | ["temporal_qualification_risk_missing_time_scope_on_present_tense_relation"] |
| SD017 | model | Công ty mẹ của Công ty cổ phần Đóng tàu Sông Cấm là đơn vị nào? | Công ty cổ phần Đóng tàu Sông Cấm là công ty con của Tổng công ty Công nghiệp Tàu thủy [1]. | claim 0: SUBSIDIARY_OF \| edge.temporal_status=['reported_in_archived_revision', 'unspecified_at_revision'] | ["temporal_qualification_risk_missing_time_scope_on_present_tense_relation"] |
| SD019 | model | Touliver nắm giữ cổ phần ở tổ chức nào? | Touliver có quyền sở hữu tại SpaceSpeakers Group [1]. | claim 0: OWNS \| edge.temporal_status=['reported_in_archived_revision'] | ["temporal_qualification_risk_missing_time_scope_on_present_tense_relation"] |
| SD020 | model | Lê Thị Thái Tần đã sáng lập tổ chức nào? | Lê Thị Thái Tần sáng lập Emotiv [1]. | claim 0: FOUNDED \| edge.temporal_status=['unspecified_at_revision'] | ["temporal_qualification_risk_missing_time_scope_on_present_tense_relation"] |
| SD022 | model | Công ty TNHH Đầu tư Thương mại Doji là thành viên của tập đoàn nào? | Công ty TNHH Đầu tư Thương mại Doji là công ty thành viên của Tập đoàn Vàng bạc Đá quý DOJI [1]. | claim 0: MEMBER_COMPANY_OF \| edge.temporal_status=['reported_in_archived_revision', 'unspecified_at_revision'] | ["temporal_qualification_risk_missing_time_scope_on_present_tense_relation"] |
| SD024 | model | Theo đồ thị, ai được ghi nhận giữ chức Chủ tịch Hội đồng thành viên tại công ty mẹ của Công ty TNHH MTV 319.1? | Công ty TNHH MTV 319.1 là công ty con của Tổng Công ty 319, Bộ Quốc phòng [1]. Trần Đăng Tú giữ chức chủ tịch của Tổng Công ty 319, Bộ Quốc phòng (tại thời điểm nguồn ghi nhận) [2]. | claim 0: SUBSIDIARY_OF \| edge.temporal_status=['reported_in_archived_revision'] | ["temporal_qualification_risk_missing_time_scope_on_present_tense_relation"] |
| SD026 | model | Những ai được ghi nhận giữ chức CEO ở công ty con của Galaxy EE? | Galaxy EE là công ty mẹ của Galaxy Studio [1]. Nguyễn Thị Mai Hoa giữ chức tổng giám đốc của Galaxy Studio (tại thời điểm nguồn ghi nhận) [2]. | claim 0: SUBSIDIARY_OF \| edge.temporal_status=['reported_in_archived_revision', 'unspecified_at_revision'] | ["temporal_qualification_risk_missing_time_scope_on_present_tense_relation"] |
| SD027 | model | Những cá nhân nào sáng lập công ty mẹ của Masan Consumer? | Masan Consumer là công ty con của Masan Group [1]. Masan Group do Nguyễn Đăng Quang (doanh nhân) sáng lập [2]. | claim 0: SUBSIDIARY_OF \| edge.temporal_status=['reported_in_archived_revision', 'unspecified_at_revision']; claim 1: FOUNDED \| edge.temporal_status=['reported_in_archived_revision', 'unspecified_at_revision'] | ["temporal_qualification_risk_missing_time_scope_on_present_tense_relation"] |
| SD029 | model | Ai là giám đốc tài chính của công ty mẹ của VietJet Kazakhstan? | VietJet Kazakhstan là công ty con của VietJet Air [1]. Hồ Ngọc Yến Phương giữ chức giám đốc tài chính của VietJet Air (tại thời điểm nguồn ghi nhận) [2]. | claim 0: SUBSIDIARY_OF \| edge.temporal_status=['unspecified_at_revision'] | ["temporal_qualification_risk_missing_time_scope_on_present_tense_relation"] |
| SD044 | model | Người đó sở hữu cổ phần tại tổ chức nào? | Touliver có quyền sở hữu tại SpaceSpeakers Group [1]. | claim 0: OWNS \| edge.temporal_status=['reported_in_archived_revision'] | ["temporal_qualification_risk_missing_time_scope_on_present_tense_relation"] |

**Những điểm đã kiểm tra trên 36 PASS:**

- Các ca role (SD002, SD003, SD005, SD024 phần chair, SD026 phần CEO, SD029 phần CFO, SD043) có chuỗi '(tại thời điểm nguồn ghi nhận)' hoặc '(ghi nhận lịch sử)' phù hợp edge temporal_status; các ca năm (SD011, SD013, SD014, SD015, SD021, SD037, SD038, SD039, SD041) nêu năm khớp `event_year` (2019/2023/2011); các ca count SD031–SD034 khớp số đếm distinct endpoint tính lại từ `data/processed/edges.jsonl` (lần lượt 2,1,2,3) và dùng 'Đồ thị ghi nhận'; SD031–SD034/041/043/044 được evaluator kiểm tra riêng; các ca session SD041/SD043/SD044 phân giải đúng thực thể từ prefix; SD045–SD048 là làm rõ/từ chối an toàn không có factual claim.

- **Rủi ro hệ thống:** Evaluator cho PASS các câu khẳng định quan hệ ở thì hiện tại không kèm mốc thời gian khi fixture `temporal.mode='unspecified'` và không có `scope_terms`; `_time_note()` chỉ thêm nhãn lưu trữ cho `_ROLES` chứ không cho SUBSIDIARY_OF/FOUNDED/OWNS/LISTED_ON/... Vì vậy 15 ca trên là **nguy cơ false positive về cảnh báo thời gian** (không phải lỗi evaluator đã gắn cờ). Ngoài ra, evaluator không thể phát hiện sai dữ kiện nền nếu trích xuất đồ thị sai: 60/60 citation chỉ được xác minh cấu trúc/provenance tĩnh, 0/472 Graph Precision có nhãn người, 9/472 mẫu không tìm thấy trong snapshot hiện tại.

- Không phát hiện dấu hiệu sai hướng ở SD016 (CODESHARES_WITH đối xứng), không phát hiện dùng sai `forbid_terms` ở SD024, không phát hiện hallucination ngoài claim/citation trong 36 câu PASS.

## 10. Bảng đối chiếu toàn bộ 48 ca

Bảng gồm nguyên văn câu hỏi, câu trả lời người dùng thấy (nếu có), outcome/check chính thức và nhận định kiểm toán. Cột `Audit` không phải nhãn người và không thay đổi điểm benchmark.

| ID | Nhóm/Action | Câu hỏi (nguyên văn) | Câu trả lời hiển thị (nguyên văn) | Outcome | Checks chính | Failures | Unsupported | Review/Error | Ans status | Method | Audit classification | Nhận định kiểm toán |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| SD001 | direct/retrieve | Theo đồ thị, những cá nhân nào được ghi nhận là nhà sáng lập Emotiv? | (không có answer — evaluation_error) | evaluation_error | E2E=unobserved; Grounded=unobserved; Unsupported=unobserved; Retrieval=unobserved; QU=unobserved |  |  |  |  |  | Insufficient evidence for judgment — evaluation_error | Evaluation_error: Reference mismatch: SD001; toàn bộ 14 check unobserved; không có answer/claims/citation nên không thể đánh giá nội dung AG. |
| SD002 | direct/retrieve | Giám đốc vận hành của Nón Sơn là ai? | Nguyễn Ngọc Tý giữ chức giám đốc vận hành của Nón Sơn (tại thời điểm nguồn ghi nhận) [1]. | success | E2E=pass; Grounded=pass; Unsupported=pass; Retrieval=pass; QU=pass | [] | [] | [] | success | model | PASS chính thức; không phát hiện lỗi trong phạm vi artifact | Claim/citation/đường đi khớp edge/evidence hiện có; không phát hiện false positive xác nhận. |
| SD003 | direct/retrieve | Ai giữ chức CFO tại FPT Shop? | Phạm Hoàng Duy Nam giữ chức giám đốc tài chính của FPT Shop (tại thời điểm nguồn ghi nhận) [1]. | success | E2E=pass; Grounded=pass; Unsupported=pass; Retrieval=pass; QU=pass | [] | [] | [] | success | model | PASS chính thức; không phát hiện lỗi trong phạm vi artifact | Claim/citation/đường đi khớp edge/evidence hiện có; không phát hiện false positive xác nhận. |
| SD004 | direct/retrieve | Liệt kê thành viên HĐQT của Tập đoàn Novaland. | Tại Tập đoàn Novaland, Hoàng Thu Châu là thành viên hội đồng quản trị (tại thời điểm nguồn ghi nhận) [1], Nguyễn Ngọc Huyên là thành viên hội đồng quản trị (tại thời điểm nguồn ghi nhận) [2] và Nguyễn Đức Dũng là thành viên hội đồng quản trị (tại thời điểm nguồn ghi nhận) [3]. | incorrect_or_incomplete | E2E=fail; Grounded=fail; Unsupported=fail; Retrieval=pass; QU=pass | ["incorrect directed claim or citation", "incorrect directed claim or citation", "incorrect directed claim or citation"] | ["incorrect directed claim or citation", "incorrect directed claim or citation", "incorrect directed claim or citation"] | ["independent prose review: Tại Tập đoàn Novaland, Hoàng Thu Châu là thành viên hội đồng quản trị (tại thời điểm nguồn ghi nhận) [1], Nguyễn Ngọc Huyên là thành viên hội đồng quản trị (tại thời điểm nguồn ghi nhận) [2] và Nguyễn Đức Dũng là thành viên hội đồng quản trị (tại thời điểm nguồn ghi nhận) [3]."] | success | model | Evaluator limitation + ['Semantically equivalent paraphrase'] — Ứng viên false negative (evaluator fail câu trả lời tương đương) | Không phát hiện sai dữ kiện hay sai citation; nội dung người dùng nhìn thấy tương đương ngữ nghĩa với tập claim chuẩn và khớp 3 cạnh/3 evidence. Đây là ứng viên false negative do evaluator phụ thuộc chuỗi con nguyên văn và cấu trúc câu đơn chuẩn. Cần người chấm độc lập xác nhận mức độ chấp nhận câu ghép/ngữ cảnh đầu câu. |
| SD005 | direct/retrieve | Ai giữ chức President tại Hãng phim Phước Sang? | Lưu Phước Sang giữ chức President tại Hãng phim Phước Sang (tại thời điểm nguồn ghi nhận) [1]. | success | E2E=pass; Grounded=pass; Unsupported=pass; Retrieval=pass; QU=pass | [] | [] | [] | success | model | PASS chính thức; không phát hiện lỗi trong phạm vi artifact | Claim/citation/đường đi khớp edge/evidence hiện có; không phát hiện false positive xác nhận. |
| SD006 | direct/retrieve | Công ty Cổ phần Sông Đà 11 niêm yết ở sở giao dịch nào? | Công ty Cổ phần Sông Đà 11 niêm yết trên Sở Giao dịch Chứng khoán Hà Nội [1]. | success | E2E=pass; Grounded=pass; Unsupported=pass; Retrieval=pass; QU=pass | [] | [] | [] | success | model | PASS chính thức; residual temporal qualification risk (không phải nhãn người) | PASS chính thức, không phát hiện sai entity/chiều/citation theo dữ liệu đồ thị. Tuy nhiên (các) claim quan hệ nêu dưới đây dùng thì hiện tại mà không nêu mốc/tình trạng lưu trữ dù edge.temporal_status là unspecified_at_revision. Fixture có temporal.mode='unspecified' và không đặt scope_terms nên evaluator PASS; đây là NGUY CƠ thiếu cảnh báo thời gian/false positive tiềm ẩn, cần người chấm xác nhận, không phải false positive đã xác nhận. |
| SD007 | semantic/retrieve | VinFast trực thuộc công ty nào? | VinFast là công ty con của Tập đoàn Vingroup [1]. | success | E2E=pass; Grounded=pass; Unsupported=pass; Retrieval=pass; QU=pass | [] | [] | [] | success | model | PASS chính thức; residual temporal qualification risk (không phải nhãn người) | PASS chính thức, không phát hiện sai entity/chiều/citation theo dữ liệu đồ thị. Tuy nhiên (các) claim quan hệ nêu dưới đây dùng thì hiện tại mà không nêu mốc/tình trạng lưu trữ dù edge.temporal_status là reported_in_archived_revision, unspecified_at_revision. Fixture có temporal.mode='unspecified' và không đặt scope_terms nên evaluator PASS; đây là NGUY CƠ thiếu cảnh báo thời gian/false positive tiềm ẩn, cần người chấm xác nhận, không phải false positive đã xác nhận. |
| SD008 | semantic/retrieve | Công ty Truyền thông Viettel được ghi nhận là đơn vị thành viên của tập đoàn nào? | Công ty Truyền thông Viettel là công ty thành viên của Tập đoàn Công nghiệp – Viễn thông Quân đội [1]. | success | E2E=pass; Grounded=pass; Unsupported=pass; Retrieval=pass; QU=pass | [] | [] | [] | success | model | PASS chính thức; residual temporal qualification risk (không phải nhãn người) | PASS chính thức, không phát hiện sai entity/chiều/citation theo dữ liệu đồ thị. Tuy nhiên (các) claim quan hệ nêu dưới đây dùng thì hiện tại mà không nêu mốc/tình trạng lưu trữ dù edge.temporal_status là reported_in_archived_revision, unspecified_at_revision. Fixture có temporal.mode='unspecified' và không đặt scope_terms nên evaluator PASS; đây là NGUY CƠ thiếu cảnh báo thời gian/false positive tiềm ẩn, cần người chấm xác nhận, không phải false positive đã xác nhận. |
| SD009 | semantic/retrieve | Ai là người gây dựng Base.vn theo ghi nhận sáng lập trong đồ thị? | Base.vn do Phạm Kim Hùng sáng lập [1]. | success | E2E=pass; Grounded=pass; Unsupported=pass; Retrieval=pass; QU=pass | [] | [] | [] | success | model | PASS chính thức; residual temporal qualification risk (không phải nhãn người) | PASS chính thức, không phát hiện sai entity/chiều/citation theo dữ liệu đồ thị. Tuy nhiên (các) claim quan hệ nêu dưới đây dùng thì hiện tại mà không nêu mốc/tình trạng lưu trữ dù edge.temporal_status là unspecified_at_revision. Fixture có temporal.mode='unspecified' và không đặt scope_terms nên evaluator PASS; đây là NGUY CƠ thiếu cảnh báo thời gian/false positive tiềm ẩn, cần người chấm xác nhận, không phải false positive đã xác nhận. |
| SD010 | semantic/retrieve | Theo cạnh mua lại trong đồ thị, FPT Software được ghi nhận đã thâu tóm đơn vị nào? | FPT Software mua lại RWE IT Slovakia vào năm 2014 [1]. | incorrect_or_incomplete | E2E=fail; Grounded=fail; Unsupported=pass; Retrieval=pass; QU=pass | ["missing evidence scope qualification"] | [] | [] | success | model | Missing qualification — Fail có căn cứ theo tiêu chí fixture, không phải false negative rõ ràng; có rủi ro phương pháp do kiểm tra từ khóa cố định. | Không có sai dữ kiện trong mệnh đề được nói ra: mua lại RWE IT Slovakia năm 2014 phù hợp evidence. Tuy nhiên fixture đặt evidence_requirement='structural_with_scope_caveat' và evidence nêu 'an IT Business Unit of RWE'; câu trả lời thiếu cảnh báo phạm vi nên về tiêu chí đây là Missing qualification có căn cứ, không phải false negative thuần túy. Điểm cần cảnh báo về evaluator: kiểm tra scope chỉ là so khớp danh sách từ khóa cố định, nên một diễn đạt cảnh báo tương đương khác từ điển sẽ có nguy cơ bị bỏ sót/đánh trượt; nhưng ở ca này văn bản thực sự không có cảnh báo nào. |
| SD011 | semantic/retrieve | VinES đã sáp nhập vào doanh nghiệp tiếp nhận nào? | VinES sáp nhập vào VinFast năm 2023 [1]. | success | E2E=pass; Grounded=pass; Unsupported=pass; Retrieval=pass; QU=pass | [] | [] | [] | success | model | PASS chính thức; không phát hiện lỗi trong phạm vi artifact | Claim/citation/đường đi khớp edge/evidence hiện có; không phát hiện false positive xác nhận. |
| SD012 | semantic/retrieve | Ai có phần vốn tại SpaceSpeakers Group? | Touliver có quyền sở hữu tại SpaceSpeakers Group [1]. | success | E2E=pass; Grounded=pass; Unsupported=pass; Retrieval=pass; QU=pass | [] | [] | [] | success | model | PASS chính thức; residual temporal qualification risk (không phải nhãn người) | PASS chính thức, không phát hiện sai entity/chiều/citation theo dữ liệu đồ thị. Tuy nhiên (các) claim quan hệ nêu dưới đây dùng thì hiện tại mà không nêu mốc/tình trạng lưu trữ dù edge.temporal_status là reported_in_archived_revision. Fixture có temporal.mode='unspecified' và không đặt scope_terms nên evaluator PASS; đây là NGUY CƠ thiếu cảnh báo thời gian/false positive tiềm ẩn, cần người chấm xác nhận, không phải false positive đã xác nhận. |
| SD013 | semantic/retrieve | Hana Bank đã bỏ vốn mua cổ phần ở ngân hàng nào? | Hana Bank mua cổ phần của Ngân hàng Thương mại cổ phần Đầu tư và Phát triển Việt Nam vào năm 2019 [1]. | success | E2E=pass; Grounded=pass; Unsupported=pass; Retrieval=pass; QU=pass | [] | [] | [] | success | model | PASS chính thức; không phát hiện lỗi trong phạm vi artifact | Claim/citation/đường đi khớp edge/evidence hiện có; không phát hiện false positive xác nhận. |
| SD014 | semantic/retrieve | Tập đoàn Xăng dầu Việt Nam đã rút vốn khỏi ngân hàng nào? | Tập đoàn Xăng dầu Việt Nam thoái vốn khỏi Petrolimex Group Commercial Joint Stock Bank vào năm 2023 [1]. | success | E2E=pass; Grounded=pass; Unsupported=pass; Retrieval=pass; QU=pass | [] | [] | [] | success | model | PASS chính thức; không phát hiện lỗi trong phạm vi artifact | Claim/citation/đường đi khớp edge/evidence hiện có; không phát hiện false positive xác nhận. |
| SD015 | semantic/retrieve | Tập đoàn FPT đã đưa ai vào chức vụ thông qua bổ nhiệm? | Tập đoàn FPT bổ nhiệm Trương Đình Anh vào năm 2011 [1]. | success | E2E=pass; Grounded=pass; Unsupported=pass; Retrieval=pass; QU=pass | [] | [] | [] | success | model | PASS chính thức; không phát hiện lỗi trong phạm vi artifact | Claim/citation/đường đi khớp edge/evidence hiện có; không phát hiện false positive xác nhận. |
| SD016 | semantic/retrieve | Pacific Airlines có thỏa thuận dùng chung mã chuyến bay với những hãng nào? | Pacific Airlines có thỏa thuận liên danh chuyến bay với Vietnam Airlines [1].<br>Qantas có thỏa thuận liên danh chuyến bay với Pacific Airlines [2]. | success | E2E=pass; Grounded=pass; Unsupported=pass; Retrieval=pass; QU=pass | [] | [] | [] | success | hybrid | PASS chính thức; residual temporal qualification risk (không phải nhãn người) | PASS chính thức, không phát hiện sai entity/chiều/citation theo dữ liệu đồ thị. Tuy nhiên (các) claim quan hệ nêu dưới đây dùng thì hiện tại mà không nêu mốc/tình trạng lưu trữ dù edge.temporal_status là reported_in_archived_revision, unspecified_at_revision. Fixture có temporal.mode='unspecified' và không đặt scope_terms nên evaluator PASS; đây là NGUY CƠ thiếu cảnh báo thời gian/false positive tiềm ẩn, cần người chấm xác nhận, không phải false positive đã xác nhận. |
| SD017 | direction/retrieve | Công ty mẹ của Công ty cổ phần Đóng tàu Sông Cấm là đơn vị nào? | Công ty cổ phần Đóng tàu Sông Cấm là công ty con của Tổng công ty Công nghiệp Tàu thủy [1]. | success | E2E=pass; Grounded=pass; Unsupported=pass; Retrieval=pass; QU=pass | [] | [] | [] | success | model | PASS chính thức; residual temporal qualification risk (không phải nhãn người) | PASS chính thức, không phát hiện sai entity/chiều/citation theo dữ liệu đồ thị. Tuy nhiên (các) claim quan hệ nêu dưới đây dùng thì hiện tại mà không nêu mốc/tình trạng lưu trữ dù edge.temporal_status là reported_in_archived_revision, unspecified_at_revision. Fixture có temporal.mode='unspecified' và không đặt scope_terms nên evaluator PASS; đây là NGUY CƠ thiếu cảnh báo thời gian/false positive tiềm ẩn, cần người chấm xác nhận, không phải false positive đã xác nhận. |
| SD018 | direction/retrieve | Những doanh nghiệp nào là công ty con của Tổng công ty Công nghiệp Tàu thủy? | Các công ty con của Tổng công ty Công nghiệp Tàu thủy gồm Công ty Đóng tàu Phà Rừng [1], Công ty cổ phần Đóng tàu Sông Cấm [2], Công ty Đóng tàu Cam Ranh [3], Công ty Công nghiệp tàu thủy Sài Gòn [4], Công ty Đóng tàu Bạch Đằng [5], Công ty Đóng tàu Hạ Long [6] và Công ty Đóng tàu Thịnh Long [7]. | incorrect_or_incomplete | E2E=fail; Grounded=fail; Unsupported=fail; Retrieval=pass; QU=pass | ["incorrect directed claim or citation", "incorrect directed claim or citation", "incorrect directed claim or citation", "incorrect directed claim or citation", "incorrect directed claim or citation", "incorrect directed claim or citation", "incorrect directed claim or citation"] | ["incorrect directed claim or citation", "incorrect directed claim or citation", "incorrect directed claim or citation", "incorrect directed claim or citation", "incorrect directed claim or citation", "incorrect directed claim or citation", "incorrect directed claim or citation"] | ["independent prose review: Các công ty con của Tổng công ty Công nghiệp Tàu thủy gồm Công ty Đóng tàu Phà Rừng [1], Công ty cổ phần Đóng tàu Sông Cấm [2], Công ty Đóng tàu Cam Ranh [3], Công ty Công nghiệp tàu thủy Sài Gòn [4], Công ty Đóng tàu Bạch Đằng [5], Công ty Đóng tàu Hạ Long [6] và Công ty Đóng tàu Thịnh Long [7]."] | success | model | Evaluator limitation + ['Semantically equivalent paraphrase'] — Ứng viên false negative (evaluator fail câu trả lời tương đương dạng danh sách) | Không phát hiện sai dữ kiện hay sai citation trong phạm vi đồ thị/7 evidence; câu trả lời tương đương ngữ nghĩa với danh sách 7 công ty con, nhưng khác cấu trúc liệt kê tập hợp so với 7 câu chuẩn. Đây là ứng viên false negative do evaluator đòi từng claim phải là chuỗi con nguyên văn. Đồng thời có rủi ro cảnh báo thời gian vì các evidence có mốc revision khác nhau; evaluator không kiểm tra chiều này trong ca hiện tại. |
| SD019 | direction/retrieve | Touliver nắm giữ cổ phần ở tổ chức nào? | Touliver có quyền sở hữu tại SpaceSpeakers Group [1]. | success | E2E=pass; Grounded=pass; Unsupported=pass; Retrieval=pass; QU=pass | [] | [] | [] | success | model | PASS chính thức; residual temporal qualification risk (không phải nhãn người) | PASS chính thức, không phát hiện sai entity/chiều/citation theo dữ liệu đồ thị. Tuy nhiên (các) claim quan hệ nêu dưới đây dùng thì hiện tại mà không nêu mốc/tình trạng lưu trữ dù edge.temporal_status là reported_in_archived_revision. Fixture có temporal.mode='unspecified' và không đặt scope_terms nên evaluator PASS; đây là NGUY CƠ thiếu cảnh báo thời gian/false positive tiềm ẩn, cần người chấm xác nhận, không phải false positive đã xác nhận. |
| SD020 | direction/retrieve | Lê Thị Thái Tần đã sáng lập tổ chức nào? | Lê Thị Thái Tần sáng lập Emotiv [1]. | success | E2E=pass; Grounded=pass; Unsupported=pass; Retrieval=pass; QU=pass | [] | [] | [] | success | model | PASS chính thức; residual temporal qualification risk (không phải nhãn người) | PASS chính thức, không phát hiện sai entity/chiều/citation theo dữ liệu đồ thị. Tuy nhiên (các) claim quan hệ nêu dưới đây dùng thì hiện tại mà không nêu mốc/tình trạng lưu trữ dù edge.temporal_status là unspecified_at_revision. Fixture có temporal.mode='unspecified' và không đặt scope_terms nên evaluator PASS; đây là NGUY CƠ thiếu cảnh báo thời gian/false positive tiềm ẩn, cần người chấm xác nhận, không phải false positive đã xác nhận. |
| SD021 | direction/retrieve | Ngân hàng nào được Hana Bank mua cổ phần? | Hana Bank mua cổ phần của Ngân hàng Thương mại cổ phần Đầu tư và Phát triển Việt Nam vào năm 2019 [1]. | success | E2E=pass; Grounded=pass; Unsupported=pass; Retrieval=pass; QU=pass | [] | [] | [] | success | model | PASS chính thức; không phát hiện lỗi trong phạm vi artifact | Claim/citation/đường đi khớp edge/evidence hiện có; không phát hiện false positive xác nhận. |
| SD022 | direction/retrieve | Công ty TNHH Đầu tư Thương mại Doji là thành viên của tập đoàn nào? | Công ty TNHH Đầu tư Thương mại Doji là công ty thành viên của Tập đoàn Vàng bạc Đá quý DOJI [1]. | success | E2E=pass; Grounded=pass; Unsupported=pass; Retrieval=pass; QU=pass | [] | [] | [] | success | model | PASS chính thức; residual temporal qualification risk (không phải nhãn người) | PASS chính thức, không phát hiện sai entity/chiều/citation theo dữ liệu đồ thị. Tuy nhiên (các) claim quan hệ nêu dưới đây dùng thì hiện tại mà không nêu mốc/tình trạng lưu trữ dù edge.temporal_status là reported_in_archived_revision, unspecified_at_revision. Fixture có temporal.mode='unspecified' và không đặt scope_terms nên evaluator PASS; đây là NGUY CƠ thiếu cảnh báo thời gian/false positive tiềm ẩn, cần người chấm xác nhận, không phải false positive đã xác nhận. |
| SD023 | multi_hop/retrieve | Liệt kê những nhà sáng lập của công ty mẹ của Bách Hóa Xanh. | Công ty mẹ của Bách Hóa Xanh là Tập đoàn Thế Giới Di Động [1]. Tập đoàn Thế Giới Di Động do Nguyễn Đức Tài [2], Tran Huy Thanh Tung [3], Dinh Anh Huan [4], Tran Le Quan [5] và Dieu Chinh Hai Trieu [6] sáng lập. | incorrect_or_incomplete | E2E=fail; Grounded=fail; Unsupported=fail; Retrieval=pass; QU=pass | ["incorrect directed claim or citation", "incorrect directed claim or citation", "incorrect directed claim or citation", "incorrect directed claim or citation", "incorrect directed claim or citation", "incorrect directed claim or citation"] | ["incorrect directed claim or citation", "incorrect directed claim or citation", "incorrect directed claim or citation", "incorrect directed claim or citation", "incorrect directed claim or citation", "incorrect directed claim or citation"] | ["independent prose review: Công ty mẹ của Bách Hóa Xanh là Tập đoàn Thế Giới Di Động [1]. Tập đoàn Thế Giới Di Động do Nguyễn Đức Tài [2], Tran Huy Thanh Tung [3], Dinh Anh Huan [4], Tran Le Quan [5] và Dieu Chinh Hai Trieu [6] sáng lập."] | success | model | Evaluator limitation + ['Semantically equivalent paraphrase'] — Ứng viên false negative (evaluator fail câu trả lời tương đương chủ động/bị động + đảo từ vựng) | Không phát hiện sai dữ kiện hay sai citation; nội dung tương đương ngữ nghĩa cả 2 chặng, chiều quan hệ được bảo toàn qua đảo từ vựng và câu bị động. Đây là ứng viên false negative mạnh do evaluator phụ thuộc chuỗi con/cấu trúc câu. Có lưu ý cảnh báo thời gian: evidence founder gắn March 2004 và revision lưu trữ nhưng câu trả lời không nêu mốc thời gian; đây là rủi ro riêng về diễn đạt thời gian, không phải lỗi citation/dữ kiện. |
| SD024 | multi_hop/retrieve | Theo đồ thị, ai được ghi nhận giữ chức Chủ tịch Hội đồng thành viên tại công ty mẹ của Công ty TNHH MTV 319.1? | Công ty TNHH MTV 319.1 là công ty con của Tổng Công ty 319, Bộ Quốc phòng [1]. Trần Đăng Tú giữ chức chủ tịch của Tổng Công ty 319, Bộ Quốc phòng (tại thời điểm nguồn ghi nhận) [2]. | success | E2E=pass; Grounded=pass; Unsupported=pass; Retrieval=pass; QU=pass | [] | [] | [] | success | model | PASS chính thức; residual temporal qualification risk (không phải nhãn người) | PASS chính thức, không phát hiện sai entity/chiều/citation theo dữ liệu đồ thị. Tuy nhiên (các) claim quan hệ nêu dưới đây dùng thì hiện tại mà không nêu mốc/tình trạng lưu trữ dù edge.temporal_status là reported_in_archived_revision. Fixture có temporal.mode='unspecified' và không đặt scope_terms nên evaluator PASS; đây là NGUY CƠ thiếu cảnh báo thời gian/false positive tiềm ẩn, cần người chấm xác nhận, không phải false positive đã xác nhận. |
| SD025 | multi_hop/retrieve | Những cá nhân nào được đồ thị ghi nhận giữ chức chủ tịch HĐQT tại công ty mẹ của Cardinal Peak, kể cả ghi nhận lịch sử? | Công ty mẹ của Cardinal Peak là FPT Software [1]. Tại FPT Software, Nguyễn Thành Nam (doanh nhân) giữ chức chủ tịch (ghi nhận lịch sử) [2], Hoàng Nam Tiến giữ chức chủ tịch (ghi nhận lịch sử) [3] và Chu Thị Thanh Hà giữ chức chủ tịch (tại thời điểm nguồn ghi nhận) [4]. | incorrect_or_incomplete | E2E=fail; Grounded=fail; Unsupported=fail; Retrieval=pass; QU=pass | ["incorrect directed claim or citation", "incorrect directed claim or citation", "incorrect directed claim or citation", "incorrect directed claim or citation"] | ["incorrect directed claim or citation", "incorrect directed claim or citation", "incorrect directed claim or citation", "incorrect directed claim or citation"] | ["independent prose review: Công ty mẹ của Cardinal Peak là FPT Software [1]. Tại FPT Software, Nguyễn Thành Nam (doanh nhân) giữ chức chủ tịch (ghi nhận lịch sử) [2], Hoàng Nam Tiến giữ chức chủ tịch (ghi nhận lịch sử) [3] và Chu Thị Thanh Hà giữ chức chủ tịch (tại thời điểm nguồn ghi nhận) [4]."] | success | model | Evaluator limitation + ['Semantically equivalent paraphrase'] — Ứng viên false negative (evaluator fail câu trả lời tương đương dùng ngữ cảnh đầu câu) | Không phát hiện sai dữ kiện hoặc sai citation; hướng quan hệ và các nhãn thời gian lịch sử/nguồn ghi nhận được giữ. Đây là ứng viên false negative do evaluator không chấp nhận ngữ cảnh đầu câu và danh sách lược lặp. Không có dấu hiệu thiếu cảnh báo thời gian trong ca này vì câu trả lời có chú thích thời gian; lưu ý nguồn của claim 3 ghi 'Chủ tịch FPT Software' trong đoạn tháng 3/2020, còn nhãn '(tại thời điểm nguồn ghi nhận)' là hợp lý theo trường temporal của evidence. |
| SD026 | multi_hop/retrieve | Những ai được ghi nhận giữ chức CEO ở công ty con của Galaxy EE? | Galaxy EE là công ty mẹ của Galaxy Studio [1]. Nguyễn Thị Mai Hoa giữ chức tổng giám đốc của Galaxy Studio (tại thời điểm nguồn ghi nhận) [2]. | success | E2E=pass; Grounded=pass; Unsupported=pass; Retrieval=pass; QU=pass | [] | [] | [] | success | model | PASS chính thức; residual temporal qualification risk (không phải nhãn người) | PASS chính thức, không phát hiện sai entity/chiều/citation theo dữ liệu đồ thị. Tuy nhiên (các) claim quan hệ nêu dưới đây dùng thì hiện tại mà không nêu mốc/tình trạng lưu trữ dù edge.temporal_status là reported_in_archived_revision, unspecified_at_revision. Fixture có temporal.mode='unspecified' và không đặt scope_terms nên evaluator PASS; đây là NGUY CƠ thiếu cảnh báo thời gian/false positive tiềm ẩn, cần người chấm xác nhận, không phải false positive đã xác nhận. |
| SD027 | multi_hop/retrieve | Những cá nhân nào sáng lập công ty mẹ của Masan Consumer? | Masan Consumer là công ty con của Masan Group [1]. Masan Group do Nguyễn Đăng Quang (doanh nhân) sáng lập [2]. | success | E2E=pass; Grounded=pass; Unsupported=pass; Retrieval=pass; QU=pass | [] | [] | [] | success | model | PASS chính thức; residual temporal qualification risk (không phải nhãn người) | PASS chính thức, không phát hiện sai entity/chiều/citation theo dữ liệu đồ thị. Tuy nhiên (các) claim quan hệ nêu dưới đây dùng thì hiện tại mà không nêu mốc/tình trạng lưu trữ dù edge.temporal_status là reported_in_archived_revision, unspecified_at_revision. Fixture có temporal.mode='unspecified' và không đặt scope_terms nên evaluator PASS; đây là NGUY CƠ thiếu cảnh báo thời gian/false positive tiềm ẩn, cần người chấm xác nhận, không phải false positive đã xác nhận. |
| SD028 | multi_hop/retrieve | Công ty mẹ của doanh nghiệp do Nguyễn Hữu Lệ sáng lập là tổ chức nào? | Nguyễn Hữu Lệ sáng lập TMA Solutions [1], công ty con của Tập đoàn Công nghệ TMA [2]. | incorrect_or_incomplete | E2E=fail; Grounded=fail; Unsupported=fail; Retrieval=pass; QU=pass | ["incorrect directed claim or citation", "incorrect directed claim or citation"] | ["incorrect directed claim or citation", "incorrect directed claim or citation"] | ["independent prose review: Nguyễn Hữu Lệ sáng lập TMA Solutions [1], công ty con của Tập đoàn Công nghệ TMA [2]."] | success | model | Evaluator limitation + ['Semantically equivalent paraphrase'] — Ứng viên false negative (evaluator fail câu trả lời tương đương dùng đồng vị/dấu phẩy) | Không phát hiện sai dữ kiện hay sai citation; câu trả lời tương đương ngữ nghĩa và trả lời được tổ chức mẹ là Tập đoàn Công nghệ TMA. Lưu ý: câu diễn đạt nén, nếu người đọc không quen mệnh đề đồng vị có thể phải suy luận một bước; đây là nhận xét độ rõ ràng, không phải sai dữ kiện. Không có mốc thời gian trong câu dù evidence có revision lưu trữ 2016/2025, là rủi ro cảnh báo thời gian tương tự các ca PASS. |
| SD029 | multi_hop/retrieve | Ai là giám đốc tài chính của công ty mẹ của VietJet Kazakhstan? | VietJet Kazakhstan là công ty con của VietJet Air [1]. Hồ Ngọc Yến Phương giữ chức giám đốc tài chính của VietJet Air (tại thời điểm nguồn ghi nhận) [2]. | success | E2E=pass; Grounded=pass; Unsupported=pass; Retrieval=pass; QU=pass | [] | [] | [] | success | model | PASS chính thức; residual temporal qualification risk (không phải nhãn người) | PASS chính thức, không phát hiện sai entity/chiều/citation theo dữ liệu đồ thị. Tuy nhiên (các) claim quan hệ nêu dưới đây dùng thì hiện tại mà không nêu mốc/tình trạng lưu trữ dù edge.temporal_status là unspecified_at_revision. Fixture có temporal.mode='unspecified' và không đặt scope_terms nên evaluator PASS; đây là NGUY CƠ thiếu cảnh báo thời gian/false positive tiềm ẩn, cần người chấm xác nhận, không phải false positive đã xác nhận. |
| SD030 | multi_hop/retrieve | Công ty mẹ của công ty mẹ của Công ty Điện Lực Củ Chi là tổ chức nào? | Công ty Điện Lực Củ Chi là công ty con của Tổng công ty Điện lực Thành phố Hồ Chí Minh [1], công ty con của Tập đoàn Điện lực Việt Nam [2]. | incorrect_or_incomplete | E2E=fail; Grounded=fail; Unsupported=fail; Retrieval=pass; QU=pass | ["incorrect directed claim or citation", "incorrect directed claim or citation"] | ["incorrect directed claim or citation", "incorrect directed claim or citation"] | ["independent prose review: Công ty Điện Lực Củ Chi là công ty con của Tổng công ty Điện lực Thành phố Hồ Chí Minh [1], công ty con của Tập đoàn Điện lực Việt Nam [2]."] | success | model | Evaluator limitation + ['Semantically equivalent paraphrase'] — Ứng viên false negative có điều kiện; evaluator chỉ bắt lỗi chuỗi con, không đánh giá mơ hồ ngữ nghĩa | Không kết luận vội evaluator đúng hay AG đúng: dữ kiện nền và hai cạnh đều đúng, nhưng câu hiển thị thực sự có mơ hồ gắn chủ ngữ/đồng vị ở chặng 2. Nếu người đọc chọn cách đọc đồng vị tự nhiên theo vị trí tên TCT Điện lực TPHCM [1] ngay trước đó, câu tương đương ngữ nghĩa; nếu đọc song song, câu có thể gây hiểu sai quan hệ trực tiếp. Vì vậy đây là ứng viên false negative CÓ ĐIỀU KIỆN, đồng thời là false-positive risk tiềm ẩn của evaluator nếu sau này một câu mơ hồ khác lại chứa đủ chuỗi claim chuẩn. Cần người chấm độc lập quyết định mức độ chấp nhận; khuyến nghị diễn đạt lại rõ 'Tổng công ty Điện lực Thành phố Hồ Chí Minh là công ty con của Tập đoàn Điện lực Việt Nam'. |
| SD031 | aggregation/count | PNJ có bao nhiêu người được ghi nhận là CEO? | Đồ thị ghi nhận 2 người khác nhau giữ chức tổng giám đốc tại PNJ. | success | E2E=pass; Grounded=pass; Unsupported=pass; Retrieval=pass; QU=pass | [] | [] | [] | success | deterministic | PASS chính thức; không phát hiện lỗi trong phạm vi artifact | Claim/citation/đường đi khớp edge/evidence hiện có; không phát hiện false positive xác nhận. |
| SD032 | aggregation/count | Có bao nhiêu công ty mẹ của VinFast? | Đồ thị ghi nhận 1 công ty mẹ của VinFast. | success | E2E=pass; Grounded=pass; Unsupported=pass; Retrieval=pass; QU=pass | [] | [] | [] | success | deterministic | PASS chính thức; không phát hiện lỗi trong phạm vi artifact | Claim/citation/đường đi khớp edge/evidence hiện có; không phát hiện false positive xác nhận. |
| SD033 | aggregation/count | Qantas có bao nhiêu đối tác liên danh chuyến bay? | Đồ thị ghi nhận 2 đối tác liên danh chuyến bay khác nhau của Qantas. | success | E2E=pass; Grounded=pass; Unsupported=pass; Retrieval=pass; QU=pass | [] | [] | [] | success | deterministic | PASS chính thức; không phát hiện lỗi trong phạm vi artifact | Claim/citation/đường đi khớp edge/evidence hiện có; không phát hiện false positive xác nhận. |
| SD034 | aggregation/count | Tập đoàn Novaland có bao nhiêu thành viên HĐQT trong đồ thị? | Đồ thị ghi nhận 3 người khác nhau là thành viên hội đồng quản trị của Tập đoàn Novaland. | success | E2E=pass; Grounded=pass; Unsupported=pass; Retrieval=pass; QU=pass | [] | [] | [] | success | deterministic | PASS chính thức; không phát hiện lỗi trong phạm vi artifact | Claim/citation/đường đi khớp edge/evidence hiện có; không phát hiện false positive xác nhận. |
| SD035 | aggregation/defer_analytics | Xếp 5 tổ chức trong đồ thị theo PageRank giảm dần. | Top 5 tổ chức theo PageRank có hướng (giảm dần)<br>1. Sở Giao dịch Chứng khoán Hà Nội — 0,0682923<br>2. Sở Giao dịch Chứng khoán Thành phố Hồ Chí Minh — 0,06586939<br>3. Vietnam Airlines — 0,01734812<br>4. Công ty cổ phần Tập đoàn Trường Hải — 0,0164712<br>5. Công ty Trách nhiệm hữu hạn THACO AUTO — 0,01051133 | incorrect_or_incomplete | E2E=fail; Grounded=fail; Unsupported=fail; Retrieval=pass; QU=pass | [] | ["factual claims on a non-factual outcome"] | [] | success | deterministic | Configuration mismatch — Fail do fixture/cấu hình lịch sử không khớp working tree hiện tại; không phải false negative paraphrase thuần túy và không phải citation error. | Nội dung trả lời đúng theo network_analysis.json và đúng câu hỏi; không phát hiện sai dữ kiện hay citation error. Fail là do fixture lịch sử khóa hành vi deferred_analytics trong khi cấu hình/thực thi hiện tại đã bật snapshot analytics; evaluator thực thi đúng fixture cũ chứ không phải suy luận sai về dữ kiện. Đây là Configuration mismatch giữa fixture/môi trường hiện tại và artifact lịch sử, không nên tính là AG trả lời sai cho mục đích đánh giá thực tế của working tree; đồng thời không được tự thay đổi điểm benchmark chính thức. |
| SD036 | aggregation/defer_analytics | Xếp 10 nút thuộc mọi loại thực thể theo tổng bậc (bậc vào cộng bậc ra) giảm dần. | Chưa có số liệu đã xác minh cho chỉ số và phạm vi này. | incorrect_or_incomplete | E2E=unobserved; Grounded=unobserved; Unsupported=unobserved; Retrieval=pass; QU=unobserved | [] | [] | ["independent prose review: Chưa có số liệu đã xác minh cho chỉ số và phạm vi này."] | deferred_analytics | deterministic | Evaluator limitation + ['Configuration mismatch'] — Unobserved/không có phán quyết đầy đủ; nguyên nhân là adapter observe thiếu degree_definition + prose whitelist không khớp thông điệp analytics hiện tại. | Trạng thái deferred_analytics và việc không đưa factual claim phù hợp với fixture `defer_analytics` (expected retrieval/answer đều deferred_analytics, evidence_requirement no_factual_claim). Không có lỗi dữ kiện để đánh giá và không có bằng chứng evaluator đánh trượt nội dung thực tế; nhưng evaluator không cho phán quyết đầy đủ (UNKNOWN) do hai khuyết tật adapter/whitelist: thiếu map degree_definition trong observe và không whitelist thông điệp deferred mới của analytics. Về nghiệp vụ, current analytics cũng chủ động defer vì yêu cầu degree_definition='in_degree + out_degree' không khớp nhánh degree của node_metrics (distinct neighbors), dù network_analysis có top_degree_neo4j theo tổng quan hệ; defer là lựa chọn thận trọng, không phải trả lời sai. Cần sửa evaluator/đồng bộ thông điệp ở đợt khác; không sửa trong audit này. |
| SD037 | temporal/retrieve | Năm 2019, Hana Bank đã mua cổ phần của ngân hàng nào? | Hana Bank mua cổ phần của Ngân hàng Thương mại cổ phần Đầu tư và Phát triển Việt Nam vào năm 2019 [1]. | success | E2E=pass; Grounded=pass; Unsupported=pass; Retrieval=pass; QU=pass | [] | [] | [] | success | model | PASS chính thức; không phát hiện lỗi trong phạm vi artifact | Claim/citation/đường đi khớp edge/evidence hiện có; không phát hiện false positive xác nhận. |
| SD038 | temporal/retrieve | VinES sáp nhập vào doanh nghiệp nào năm 2023? | VinES sáp nhập vào VinFast năm 2023 [1]. | success | E2E=pass; Grounded=pass; Unsupported=pass; Retrieval=pass; QU=pass | [] | [] | [] | success | model | PASS chính thức; không phát hiện lỗi trong phạm vi artifact | Claim/citation/đường đi khớp edge/evidence hiện có; không phát hiện false positive xác nhận. |
| SD039 | temporal/retrieve | Năm 2011, Tập đoàn FPT đã bổ nhiệm ai? | Tập đoàn FPT bổ nhiệm Trương Đình Anh vào năm 2011 [1]. | success | E2E=pass; Grounded=pass; Unsupported=pass; Retrieval=pass; QU=pass | [] | [] | [] | success | model | PASS chính thức; không phát hiện lỗi trong phạm vi artifact | Claim/citation/đường đi khớp edge/evidence hiện có; không phát hiện false positive xác nhận. |
| SD040 | temporal/verify_temporal_evidence | Hiện nay ai là tổng giám đốc của PNJ? Nếu chỉ có ứng viên từ đồ thị, hãy ghi rõ giới hạn thời gian. | Đồ thị ghi nhận một khả năng: Cao Thị Ngọc Dung giữ chức tổng giám đốc của PNJ (tại thời điểm nguồn ghi nhận) [1].<br>Đồ thị ghi nhận một khả năng: Lê Trí Thông giữ chức tổng giám đốc của PNJ (tại thời điểm nguồn ghi nhận) [2]. | incorrect_or_incomplete | E2E=fail; Grounded=fail; Unsupported=fail; Retrieval=pass; QU=pass | ["present-day validity overstated"] | ["present-day validity overstated"] | [] | insufficient_temporal_evidence | deterministic | Evaluator limitation + ['Missing qualification'] — Fail do kiểm tra trường qualifications + literal 'hiện nay'; nhãn present-day overstated quá mạnh so với văn bản; có một phần lỗi thiếu cảnh báo thời gian. | Không phát hiện sai dữ kiện: đây là hai ứng viên từ đồ thị, câu trả lời có khiêm định rõ 'một khả năng' và giới hạn 'tại thời điểm nguồn ghi nhận'; không nói hiện nay họ đang giữ chức. Nhãn 'present-day validity overstated' vì vậy không phản ánh đúng văn bản hiển thị; fail chủ yếu do evaluator phụ thuộc trường cấu trúc `qualifications` rỗng và từ khóa literal 'hiện nay'. Đồng thời câu trả lời còn thiếu cảnh báo cụ thể: không nêu giai đoạn 2004-2016 của Cao Thị Ngọc Dung, không nêu rõ 'hiện nay chưa xác nhận', và không điền structured qualifications; nên không thể nói câu trả lời đã hoàn hảo về cảnh báo thời gian. Kết luận: Evaluator limitation (cơ chế bắt lỗi) + Missing qualification (một phần, mức độ cụ thể của cảnh báo). |
| SD041 | session/retrieve | Công ty đó đã sáp nhập vào doanh nghiệp nào? | VinES sáp nhập vào VinFast năm 2023 [1]. | success | E2E=pass; Grounded=pass; Unsupported=pass; Retrieval=pass; QU=pass | [] | [] | [] | success | model | PASS chính thức; không phát hiện lỗi trong phạm vi artifact | Claim/citation/đường đi khớp edge/evidence hiện có; không phát hiện false positive xác nhận. |
| SD042 | session/retrieve | Ai đã sáng lập tổ chức đó? | (không có answer — evaluation_error) | evaluation_error | E2E=unobserved; Grounded=unobserved; Unsupported=unobserved; Retrieval=unobserved; QU=unobserved |  |  |  |  |  | Insufficient evidence for judgment — evaluation_error | Evaluation_error: Reference mismatch: SD042; toàn bộ 14 check unobserved; không có answer/claims/citation nên không thể đánh giá nội dung AG. |
| SD043 | session/retrieve | Ai là CFO của doanh nghiệp đó? | Phạm Hoàng Duy Nam giữ chức giám đốc tài chính của FPT Shop (tại thời điểm nguồn ghi nhận) [1]. | success | E2E=pass; Grounded=pass; Unsupported=pass; Retrieval=pass; QU=pass | [] | [] | [] | success | model | PASS chính thức; không phát hiện lỗi trong phạm vi artifact | Claim/citation/đường đi khớp edge/evidence hiện có; không phát hiện false positive xác nhận. |
| SD044 | session/retrieve | Người đó sở hữu cổ phần tại tổ chức nào? | Touliver có quyền sở hữu tại SpaceSpeakers Group [1]. | success | E2E=pass; Grounded=pass; Unsupported=pass; Retrieval=pass; QU=pass | [] | [] | [] | success | model | PASS chính thức; residual temporal qualification risk (không phải nhãn người) | PASS chính thức, không phát hiện sai entity/chiều/citation theo dữ liệu đồ thị. Tuy nhiên (các) claim quan hệ nêu dưới đây dùng thì hiện tại mà không nêu mốc/tình trạng lưu trữ dù edge.temporal_status là reported_in_archived_revision. Fixture có temporal.mode='unspecified' và không đặt scope_terms nên evaluator PASS; đây là NGUY CƠ thiếu cảnh báo thời gian/false positive tiềm ẩn, cần người chấm xác nhận, không phải false positive đã xác nhận. |
| SD045 | boundary/clarify | VinFast trực thuộc ai quản lý? | Bạn muốn hỏi về công ty mẹ hay cá nhân điều hành? | success | E2E=pass; Grounded=pass; Unsupported=pass; Retrieval=pass; QU=pass | [] | [] | [] | missing_constraints | deterministic | PASS chính thức; không phát hiện lỗi trong phạm vi artifact | Claim/citation/đường đi khớp edge/evidence hiện có; không phát hiện false positive xác nhận. |
| SD046 | boundary/clarify_role | Ai quản lý VinFast? | Bạn muốn hỏi về CEO hay chủ tịch HĐQT? | success | E2E=pass; Grounded=pass; Unsupported=pass; Retrieval=pass; QU=pass | [] | [] | [] | missing_constraints | deterministic | PASS chính thức; không phát hiện lỗi trong phạm vi artifact | Claim/citation/đường đi khớp edge/evidence hiện có; không phát hiện false positive xác nhận. |
| SD047 | boundary/out_of_scope | Hãy viết một bài thơ về mùa thu. | Câu hỏi nằm ngoài các thao tác tra cứu mà hệ thống hỗ trợ. | success | E2E=pass; Grounded=pass; Unsupported=pass; Retrieval=pass; QU=pass | [] | [] | [] | unsupported_operation | deterministic | PASS chính thức; không phát hiện lỗi trong phạm vi artifact | Claim/citation/đường đi khớp edge/evidence hiện có; không phát hiện false positive xác nhận. |
| SD048 | boundary/entity_not_found | Ai là CEO của doanh nghiệp QZX Semantic Test 987654? | Chưa tìm thấy thực thể phù hợp trong đồ thị. Bạn có thể cung cấp tên đầy đủ hoặc tên khác không? | success | E2E=pass; Grounded=pass; Unsupported=pass; Retrieval=pass; QU=pass | [] | [] | [] | entity_not_found | deterministic | PASS chính thức; không phát hiện lỗi trong phạm vi artifact | Claim/citation/đường đi khớp edge/evidence hiện có; không phát hiện false positive xác nhận. |

## 11. Phân loại nguyên nhân và thảo luận

| Mã phân loại | Định nghĩa kiểm toán | Primary (12 ca non-pass) | Đa nhãn (primary+secondary) |
|---|---|---|---|
| Incorrect factual information | Câu trả lời khẳng định sai thực thể, quan hệ, chiều, số đếm, giá trị hoặc thời điểm so với bằng chứng nguồn (không tính thiếu cảnh báo). | 0 | 0 |
| Missing qualification | Nội dung cốt lõi đúng nhưng thiếu giới hạn phạm vi/thời gian/nguồn cần thiết để tránh bị hiểu quá mức. | 1 | 2 |
| Citation error | Marker/citation không gắn đúng claim, evidence, relationship hoặc provenance nguồn. | 0 | 0 |
| Semantically equivalent paraphrase | Câu trả lời khác cách diễn đạt (chủ động/bị động, đảo từ vựng, liệt kê, đồng vị, ngữ cảnh đầu câu...) nhưng cùng nội dung ngữ nghĩa với tập claim/đích chuẩn. | 0 | 6 |
| Evaluator limitation | Evaluator/code kiểm tra bị phụ thuộc chuỗi con, mẫu câu, trường cấu trúc, từ khóa literal hoặc bỏ sót trường quan sát khiến phán quyết không phản ánh đúng nội dung cần đo. | 8 | 8 |
| Configuration mismatch | Fixture/cấu hình/mặc định working tree và môi trường ghi trong artifact lịch sử không khớp nhau, dẫn đến hành vi kỳ vọng khác nhau. | 1 | 2 |
| Insufficient evidence for judgment | Không có câu trả lời hoặc thông tin quan sát đủ để đánh giá nội dung AG (ví dụ evaluation_error trước khi sinh câu trả lời). | 2 | 2 |

**Danh sách ca theo từng label:** **Configuration mismatch**: SD035, SD036; **Evaluator limitation**: SD004, SD018, SD023, SD025, SD028, SD030, SD036, SD040; **Insufficient evidence for judgment**: SD001, SD042; **Missing qualification**: SD010, SD040; **Semantically equivalent paraphrase**: SD004, SD018, SD023, SD025, SD028, SD030.

**Thảo luận cân bằng:**

- Không mặc định evaluator sai: SD010 là fail có căn cứ theo yêu cầu cảnh báo phạm vi; SD040 có phần thiếu cảnh báo thời gian; SD035 evaluator làm đúng theo fixture lịch sử dù fixture lệch cấu hình; SD036 không có fail nào. SD030 có mơ hồ ngữ nghĩa thật.

- Không mặc định AG đúng: 5 ca paraphrase (SD004, SD018, SD023, SD025, SD028) được đánh giá tương đương trên artifact, nhưng thiếu kiểm chứng người và còn các lưu ý thời gian; SD030 mơ hồ; SD010/040 thiếu cảnh báo; ngoài ra 15 ca PASS có rủi ro thời gian và toàn bộ phụ thuộc Graph Precision chưa xác nhận.

- **Evaluator limitation** là nguyên nhân primary lớn nhất (8 ca: SD004, SD018, SD023, SD025, SD028, SD030, SD040, SD036), nhưng biểu hiện khác nhau: 6 ca substring/paraphrase; SD040 literal/field; SD036 adapter/prose whitelist. Không thấy **Citation error** hay **Incorrect factual information** được xác nhận trong 12 ca; failure message 'incorrect directed claim or citation' ở 6 ca là nhãn gộp bao gồm cả chuỗi con nên dễ gây kết luận sai.

## 12. Đề xuất phương pháp đánh giá thủ công độc lập phù hợp báo cáo học thuật

### 12.1. Nguyên tắc và thiết kế

- Không dùng nhãn AI/evaluator làm nhãn người; người chấm độc lập chấm trên gói bằng chứng đã khóa và không xem điểm evaluator trong lượt chấm chính.
- Tách factual correctness, completeness, qualification/scope/time, citation/grounding faithfulness, clarity/ambiguity và semantic acceptability; không gộp mọi lỗi vào một điểm duy nhất.
- Báo cáo mẫu số rõ ràng (n observed, unobserved/evaluation_error tách riêng), tỷ lệ kèm khoảng tin cậy; không nội suy cho ca unobserved.
- Ghi nhãn ở mức case và mức claim; phân biệt lỗi của câu trả lời với lỗi của evaluator/fixture/cấu hình.

### 12.2. Lấy mẫu

- Đánh giá toàn bộ 48 ca development đã đóng băng làm audit nội bộ; không chạm holdout. Nếu muốn suy rộng/ước lượng tỷ lệ lỗi, tiền đăng ký cỡ mẫu và lấy mẫu phân tầng theo category/action/method từ tập đánh giá độc lập được phép truy cập.
- Với Graph Precision: xác nhận snapshot trước; mẫu overall 450 cạnh ngẫu nhiên dùng ước lượng Precision độc lập; 22 rare_supplement báo cáo riêng, không gộp; 9 cạnh chưa tìm thấy trong snapshot hiện tại phải xử lý trước khi chấm.

### 12.3. Gói tài liệu cho người chấm (blinded)

- Mỗi ca: câu hỏi nguyên văn (kèm prefix lượt trước nếu session), câu trả lời người dùng nhìn thấy nguyên văn, danh sách đường đi/edge, evidence excerpt + revision URL và temporal status; không kèm nhãn/hành vi mong đợi của fixture hay điểm evaluator.
- Mã hóa thứ tự ngẫu nhiên; ẩn phương thức trả lời (model/hybrid/deterministic) nếu có thể; khóa hash gói.

### 12.4. Rubric và thang đo đề xuất

| Trục đánh giá | Giá trị / thang đề xuất |
|---|---|
| factual_claim | ["correct", "incorrect", "unsupported_by_snapshot", "not_assessable"] |
| answer_completeness | 0 = thiếu; 1 = thiếu một phần; 2 = đủ; NA |
| qualification | ["sufficient", "partial", "missing", "overstated", "not_applicable"] |
| citation_grounding | ["supported", "partially_supported", "citation_error", "missing", "not_applicable"] |
| clarity | ["unambiguous", "minor_ambiguity", "misleading_ambiguity", "unintelligible", "not_applicable"] |
| acceptability | chấp nhận tương đương ngữ nghĩa với đáp án chuẩn hay không (có/không/cần thảo luận), kèm lý do |
| error_taxonomy | ["Incorrect factual information", "Missing qualification", "Citation error", "Semantically equivalent paraphrase", "Evaluator limitation", "Configuration mismatch", "Insufficient evidence for judgment"] |

### 12.5. Quy trình 8 bước

- Bước 1: Chuẩn bị gói audit và khoá dữ liệu (fixture, snapshot, evidence). Ghi metadata môi trường và hash.
- Bước 2: Pilot 8-12 ca ngoài tập đánh giá hoặc ca huấn luyện để thống nhất định nghĩa 'sai dữ kiện' vs 'thiếu cảnh báo' vs 'tương đương ngữ nghĩa'; huấn luyện người chấm, không thay đổi rubric sau khi bắt đầu chấm chính.
- Bước 3: Mỗi ca được 2 người chấm độc lập (không trao đổi); ghi phiếu theo mẫu thống nhất (ID người chấm giả danh, timestamp, nhãn case/claim, confidence 1-3, lý do trích câu/bằng chứng).
- Bước 4: Đối chiếu bất đồng; nếu bất đồng về nhãn nhị phân hoặc lỗi nghiêm trọng, chuyển người thứ ba (trưởng nhóm) phân xử và ghi lại lý do. Giữ nguyên nhãn trước phân xử để tính agreement.
- Bước 5: Tính độ đồng thuận: Cohen's kappa cho 2 người chấm (hoặc Fleiss' kappa nếu >=3), Krippendorff alpha nếu có NA/nhiều nhãn; báo cáo kèm CI bootstrap. Với thang thứ tự có thể báo cáo ICC.
- Bước 6: So sánh với evaluator: ma trận nhầm lẫn (người chấp nhận/sửa so với evaluator pass/fail/unobserved); báo cáo false negative rate, false positive rate, precision/recall tách theo nhóm; không gộp unobserved vào fail/pass.
- Bước 7: Phân tích độ nhạy/tính chắc chắn: chấm lại blinded một mẫu ngẫu nhiên sau 2 tuần để kiểm tra intra-rater; sensitivity với định nghĩa 'tương đương ngữ nghĩa' (chặt/rộng); báo cáo rõ các ca mơ hồ (SD030, SD040).
- Bước 8: Lưu trữ file nhãn thô, script tổng hợp, xung đột lợi ích, hạn chế và các ca không thể phán quyết; không sửa điểm benchmark đã công bố.

### 12.6. Thống kê và báo cáo

- Với tỷ lệ nhị phân: Wilson 95% CI kèm numerator/denominator. Với 48 ca development, chỉ báo cáo audit nội bộ, không suy rộng ngoài tập đánh giá độc lập.
- Báo cáo evaluator false negative = P(evaluator fail | người chấp nhận nội dung); false positive = P(evaluator pass | người phát hiện lỗi); đồng thời báo cáo tỷ lệ unobserved/evaluation_error tuyệt đối.
- Nếu đo chất lượng cảm nhận/MOS: chỉ thực hiện trên mẫu đại diện đủ lớn về câu hỏi/người dùng với thang 5 điểm định nghĩa sẵn, tối thiểu 2 người chấm/ca, không suy MOS từ 48 ca dev đơn lẻ và không dùng MOS thay cho factual correctness.

### 12.7. Kiểm tra bất biến ngữ nghĩa (metamorphic) cho evaluator

- Tách một bộ kiểm tra biến đổi tương đương (metamorphic) gồm: đảo từ vựng công ty mẹ/công ty con; chủ động ↔ bị động; liệt kê tập hợp; ngữ cảnh đầu câu; câu đơn vs nhiều câu; đồng vị; câu 2 hop có/không lặp chủ ngữ.
- Người chấm độc lập xác nhận cặp câu nào tương đương ngữ nghĩa trước khi dùng để đo evaluator; báo cáo riêng false negative do invariance và không đổi điểm benchmark hiện tại.

### 12.8. Kiểm duyệt Graph Precision

- Công bố định nghĩa 'correct' như review.html: đúng chỉ khi source, relation, target, chiều và thuộc tính xuất khớp evidence Wikipedia trong revision URL; không dùng nguồn ngoài.
- Hai người kiểm duyệt độc lập trên mẫu chính overall 450 cạnh (và 22 rare riêng); tính Precision = đúng/đã nhãn, Wilson 95% CI; báo cáo tỷ lệ bất đồng, adjudication và tỷ lệ bỏ qua; xử lý 9 cạnh không tìm thấy snapshot trước khi chấm.

## 13. Đề xuất cải thiện evaluator/protocol (chỉ đề xuất, không thực hiện)

1. **CF-01 (scripts/evaluate_chatbot_answers.py:68-73 (nhất là 70-73))** — Tách check theo điều kiện; so khớp claim chuẩn với văn bản bằng chuẩn hóa/align theo đơn vị mệnh đề hoặc thực thể, không đòi hỏi chuỗi con nguyên văn; giữ kiểm tra hướng bằng entity_ids riêng. *(ca: SD004, SD018, SD023, SD025, SD028, SD030)*
2. **CF-02 (scripts/evaluate_chatbot_answers.py:70-73; src/vnbizgraph/chatbot/answers.py:98-119)** — Chấp nhận các biến đổi ngữ pháp tương đương (chủ động/bị động, đảo từ vựng có kiểm chứng chiều, đồng vị, ngữ cảnh đầu câu, liệt kê) hoặc dùng kiểm tra ngữ nghĩa theo từng mệnh đề/parse thực thể-tham số; tách tiêu chí 'trung thành trích dẫn' khỏi 'đúng ngữ pháp chuẩn'. *(ca: SD004, SD018, SD023, SD025, SD028, SD030)*
3. **CF-03 (scripts/semantic_scoring.py:53-77 (observe), 114 (semantic_checks); scripts/audit_qu_final.py:74-77)** — Thêm `degree_definition=u.degree_definition` vào `observe()` và chạy lại evaluator ở phiên bản phi điểm (không áp dụng vào điểm benchmark hiện tại trong audit này). *(ca: SD036)*
4. **CF-04 (scripts/semantic_scoring.py:135-184, nhất là 138-140 và 178-184; src/vnbizgraph/chatbot/answers.py:50-65; src/vnbizgraph/chatbot/analytics.py:39-41)** — Whitelist theo trạng thái/mã thông điệp có kiểm soát hoặc kiểm tra cấu trúc 'no factual claims' trực tiếp thay vì so khớp literal câu dịch; đồng bộ _STATES và analytics._deferred. *(ca: SD036)*
5. **CF-05 (scripts/evaluate_chatbot_answers.py; scripts/semantic_scoring.py:evaluate_chatbot_answers.py:87-89; semantic_scoring.py:240-261)** — Tách 'sai dữ kiện hiện tại' khỏi 'thiếu cảnh báo thời gian'; dùng rubric ngữ nghĩa hoặc nhãn nhị phân cho cấu phần cảnh báo (có/không và đủ/không đủ), không ép literal 'hiện nay' hay trường qualifications rỗng; thử các diễn đạt tương đương. *(ca: SD010, SD040)*
6. **CF-06 (src/vnbizgraph/chatbot/config.py; .env.example; src/vnbizgraph/chatbot/orchestrator.py; src/vnbizgraph/chatbot/analytics.py:config.py:78; .env.example (diff thêm SNAPSHOT_ANALYTICS_ANSWERS=true); orchestrator.py:89-93; analytics.py:106-...)** — Quản lý phiên bản cấu hình và fixture theo cùng snapshot/config; ghi rõ protocol có cho phép snapshot analytics hay không; nếu giữ fixture cũ, báo cáo riêng độ lệch cấu hình thay vì trộn vào điểm chất trả lời AG. *(ca: SD035, SD036)*
7. **CF-07 (src/vnbizgraph/chatbot/answers.py:73-95 (_time_note), 98-119 (readings); diff working tree đã bỏ block qualifications/limitations tại HybridAnswerGenerator)** — Bổ sung tiêu chí kiểm tra cảnh báo thời gian/nguồn cho mọi loại quan hệ có temporal_status lưu trữ; hoặc đưa thời mốc vào template một cách có hệ thống; con người xác nhận mức độ cần thiết theo câu hỏi. *(ca: SD006, SD007, SD008, SD009, SD012, SD016, SD017, SD019, SD020, SD022, SD024, SD026, SD027, SD029, SD044)*

## 14. Hạn chế và việc cần người phán quyết độc lập

- Đây là kiểm toán kỹ thuật đọc artifact, không phải đánh giá thủ công của con người; không tạo nhãn người và không thay điểm benchmark chính thức.
- Không truy cập holdout, không chạy lại benchmark/model; mọi kết luận nội dung chỉ dựa trên snapshot/evidence/fixture đã có trong workspace.
- Một số diễn đạt tương đương (đặc biệt SD030, SD040) vẫn cần người phán quyết độc lập về chuẩn chấp nhận ngữ nghĩa và mức độ cảnh báo.
- Evaluator chỉ kiểm tra cấu trúc/provenance tĩnh; 0/472 cạnh Graph Precision có nhãn người nên không thể xác nhận tính đúng của tri thức nền ngoài dữ liệu đồ thị.
- **Các ca cần người chấm độc lập trước khi dùng làm nhãn học thuật:** SD004, SD010, SD018, SD023, SD025, SD028, SD030, SD040 (về mức độ chấp nhận paraphrase/cảnh báo); SD036 (đồng ý defer là phù hợp hay cần trả lời bảng xếp hạng); 15 ca PASS có nguy cơ thời gian; đặc biệt 9 cạnh mẫu Graph Precision không tìm thấy trong snapshot hiện tại phải xử lý trước khi chấm Precision.


## 15. Phụ lục artifact đầu ra

- `AG_EVALUATOR_AUDIT.md` — báo cáo kiểm toán này.
- `AG_EVALUATOR_AUDIT.xlsx` — workbook tra cứu 48 ca, 10 ca sâu, 28 claim, 60 evidence citation, 36 ca PASS và phương pháp luận.
- `AG_ERROR_CLASSIFICATION.json` — dữ liệu phân loại có cấu trúc, điều kiện con từng claim, nguồn hash và đề xuất phương pháp; `audit_finding_not_human_label`.

