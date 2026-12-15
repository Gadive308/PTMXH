# VN BizGraph v2.0 · Nghiệm thu kỹ thuật 9.8

**15/12/2026 · integration/v2 · Chưa commit**

## Kết luận theo phạm vi

| Phạm vi | Kết luận và giới hạn |
|---|---|
| Question Understanding | Đạt bảo toàn trên hồi quy và development. Q10 ngoài bộ 48 ca vẫn dừng ở xác thực QU. |
| Đa provider | Đạt trong phạm vi Ollama local và mock. Giữ cấu hình 4K, 16K, ngân sách từng bước, chính sách ≤9B và chế độ thử nghiệm. |
| Answer Generation | Đạt có điều kiện về kỹ thuật. Sáu demo và đối chiếu nguồn đạt. Rubric teammate không đạt toàn bộ. Không kết luận tăng độ chính xác. |
| Analytics | Đạt có điều kiện với dữ liệu lưu sẵn, phải bật tường minh. Mặc định giữ `deferred_analytics` theo hợp đồng QU. |
| Frontend | Đạt kiểm thử thành phần, typecheck và build. Chưa kiểm tra trực quan trên trình duyệt. |
| Remote thật | Chưa kiểm chứng endpoint, model, token và context 131072. Chỉ dùng mock. |
| Khái quát hóa | Chưa có holdout độc lập. Các ca dưới đây là kiểm thử kỹ thuật và tập phát triển. |

## Git và quyết định tích hợp

Cây sạch trước khi ghép. HEAD và tag `multi-provider-v2-verified` cùng trỏ tới `16d67a35a08d50928c13fa80a28f7a00f7594dc2`. Tag `qu-v2-verified` vẫn ở `5ca892f`, `v1.0.0` vẫn ở `e655976`. Merge base `43184442c129894a4134834c6720d9fbe6dc2e27`. Đã chạy `git merge --no-commit --no-ff 3f3cbaf` sau khi rà soát 26 tệp. MERGE_HEAD là `3f3cbaf79788a6154aebaaa50cb359898128a62d`. Git báo **All conflicts fixed but you are still merging**. Không còn entry unmerged. Không commit, push, chạm tag hay ghép nhánh khác.

| Commit | Nội dung và quyết định |
|---|---|
| 80cc94a | Giữ diễn đạt tiếng Việt, hiển thị giới hạn, User-Agent và header phiên tùy chọn. Chỉ gửi mã phiên khai báo hợp lệ tới đúng hostname OpenCode. Không tự tạo mã hay hạ kiểm tra profile. |
| 8e4f3d1 | Giữ bí danh, năm, giải thích đường, rubric và phần analytics tương thích. Loại suy đoán trùng người và truy vấn UNION lấy thêm quan hệ lúc hỏi định danh. |
| 3f3cbaf | Giữ nhãn hiển thị, kiểm tra snapshot và đánh số nguồn theo thứ tự dùng. Dùng kết quả probe hiện có cho trạng thái xác minh số tham số. Không gọi health lần hai. |

Xung đột trong `api.py`, `config.py`, `models.py`, `context_budget.py`, `query_planning.py`, `test_chatbot_context.py` được xử lý trên nền 9.6. Giữ nguyên compiler, planner, context manager, tokenizer, QU, evaluator thời gian, launcher và scorer gốc. Planner đã có quy tắc chiều MERGED_INTO. Không tăng số bước, số dòng hoặc phạm vi câu hỏi định danh. Không đổi dữ liệu và đầu ra phân tích mạng.

Các kỳ vọng teammate được điều chỉnh theo hợp đồng đã khóa. Giữ 16384 mặc định thay cho 32768, mock Session có profile và metadata thay cho GET không kiểm tra. Giữ nguyên test cũ về cảnh báo, hạn mức và nguyên văn từng câu dẫn nguồn. Thay kỳ vọng ẩn cảnh báo, gộp tên, đếm người theo số dòng và rút gọn mất chủ thể bằng kiểm tra trên ID, dấu nguồn, thời gian và số đường minh họa. Giữ nguyên [rubric](../scripts/evaluate_answer_quality.py), [fixture](../tests/fixtures/answer_quality_v2.json) và [kết quả lịch sử của teammate](../results/answer_quality_v2.json).

## Kiến trúc và lỗi đã xử lý

- **Sinh câu.** Giữ quy trình hybrid. SLM chỉ chọn biến thể trong JSON Schema theo từng bước của đường đã đóng gói. Kiểm tra enum, khóa, token và kết thúc trước khi nhận. Mã xác định dựng phần còn lại hoặc thay thế khi phản hồi lỗi. Cải tiến thuộc lớp diễn đạt và kiểm tra điều kiện, chưa có bằng chứng tăng năng lực suy luận của SLM.
- **Định danh.** Chỉ lấy tên, nhãn và tối đa ba bí danh khác tên của ID đã liên kết. Không thêm quan hệ tiểu sử. Tách ID nút, cạnh, chứng cứ và thời gian khi khử lặp. Chỉ dùng lại câu cho cùng dữ kiện. Với typed_path, nếu tất cả các đường có cùng tiền tố theo thứ tự ID, nguồn và thời gian, trình bày phần này một lần rồi thụt đầu dòng từng nhánh. Các đường bounded_path vẫn ghi đủ từng bước trong mỗi ví dụ.
- **Thời gian.** Giữ năm, ngày hợp lệ khi có, khoảng nhiệm kỳ và mốc mở đến thời điểm nguồn ghi nhận. Nêu rõ ghi nhận lịch sử, bản lưu và thiếu thời điểm. Câu hiện hành phải qua temporal_evidence. Cạnh CEO_OF không xác nhận đương nhiệm.
- **Có/không.** Cần trạng thái thành công, existence được hỗ trợ, hai đầu đúng ID, đúng loại và chiều, chứng cứ đủ và chủ thể rõ. Không suy ra phủ định từ kết quả rỗng. Câu mơ hồ, ngoài phạm vi, không đủ nguồn hoặc thời gian giữ trạng thái riêng.
- **Dẫn nguồn.** Chỉ cấp số liên tục sau khi kiểm tra cả đường. Dùng lại marker theo evidence ID. Không thay số bằng regex trên toàn câu sau khi ghép. Tên có số trong ngoặc vuông được tách khỏi ký hiệu trích dẫn. Kiểm thử sai ID, chiều, số, JSON thừa, thiếu bước và cắt cụt đều yêu cầu fallback hoặc từ chối.
- **Độ phủ.** Giữ giới hạn hai đường minh họa cho bounded_path. Tìm trung gian chung trên chính các đường hiển thị. Coverage phân biệt truy xuất, được hỗ trợ, vào prompt và được trả lời. Đường trùng hoàn toàn có thể chung một phần trình bày, các index gốc vẫn được ghi. Cảnh báo khi thiếu nguồn, thiếu ngữ cảnh hoặc chạm giới hạn. Không dùng số dòng làm tổng số người, láng giềng hay quan hệ.
- **API và UI.** Văn bản trả lời gồm cả qualifications và limitations. Chat, sao chép và inspect chỉ bổ sung phần thiếu. Giữ chi tiết nguồn trong inspect. Schema OpenAPI và TypeScript được đồng bộ với HealthResponse. Nhãn hiển thị không thay model ID hoặc trạng thái chính sách.
- **Analytics.** `SNAPSHOT_ANALYTICS_ANSWERS=true` chỉ bật lớp trả lời xác định sau trạng thái deferred của compiler. Không có Cypher mới. Dùng hai tệp network_analysis và node_metrics, kiểm tra schema, ID và số lượng với neo4j_verification. Ghi rõ nguồn snapshot lịch sử. PageRank theo hướng lưu, degree chỉ là láng giềng phân biệt, k-core trên đồ thị vô hướng đơn. Đường trung bình và so sánh thế giới nhỏ chỉ trên thành phần lớn nhất. Không kết luận thế giới nhỏ từ riêng độ dài đường. Hỗ trợ phân cụm, thành phần, cộng đồng, lõi, xếp hạng có chiều và limit. Trì hoãn yêu cầu theo cá nhân, thời gian, nhiều chỉ số, tổng bậc, thiếu metric hoặc snapshot lệch. Tệp xác minh không thay thế kiểm tra drift trực tiếp khi triển khai.

## Đối chiếu dữ liệu và demo

Snapshot `e9f449833b83ec83148811f1703c2ec4f0799719d5c87b1099e8f2bd1b38eeb3` có 2.640 nút, 2.731 quan hệ. Kiểm tra bằng truy vấn đọc theo snapshot. [Chi tiết các câu, claim, ID, nguồn và độ phủ](../results/ag98_final_quality.json).

| Câu hỏi | Kết quả đối chiếu |
|---|---|
| FPT Software đã mua lại công ty nào? | RWE IT Slovakia năm 2014. Có cảnh báo chưa rõ phạm vi thương vụ. |
| VinFast có phải là công ty con của Tập đoàn Vingroup không? | Có theo quan hệ SUBSIDIARY_OF từ VinFast đến Tập đoàn Vingroup. |
| Ai là tổng giám đốc của VinFast? | Sáu ghi nhận theo nguồn cho Kevin Yardley, Lê Thanh Hải, Phạm Nhật Vượng, Lê Thị Thu Thủy, Phạm Nhật Quân Anh và James DeLuca. Ghi chú thời gian riêng. Không xác nhận sáu CEO đương nhiệm. |
| Hiện nay ai là tổng giám đốc của Vingroup? | `insufficient_temporal_evidence`. Bốn ứng viên từ bản lưu hoặc lịch sử, chưa đủ chứng cứ xác nhận người đương nhiệm. |
| VinFast là tổ chức nào? | Nút Organization `wp:en:58580928` và các bí danh của chính nút đó. Không dựng trích dẫn cạnh cho metadata nút. |
| Ai sáng lập Elite Model Management? | John Casablancas và Alain Kittler. Hai quan hệ và hai nguồn riêng. |
| Alain Kittler và The Society Management | Kittler → FOUNDED → Elite Model Management ← SUBSIDIARY_OF ← The Society Management. Hai cạnh đúng thứ tự và chiều lưu. |

Đối chiếu độc lập các mẫu đường trực tiếp bằng `reference` và `validate_paths`, kiểm tra provenance trên bản ghi nhúng. Câu định danh kiểm tra ID/nhãn riêng. Đây là độ khớp với snapshot. Bằng chứng Wikipedia và từng chức danh chưa được kiểm chứng độc lập ngoài đồ thị.

**Đầu mối chất lượng dữ liệu.** James Benjamin DeLuca và Jim DeLuca đều nằm trong aliases của James DeLuca (`mention:0d4758ff8fb63b917cc6d52f`). Nguyễn Việt Quang chỉ có một ID tìm thấy (`mention:87ba4e8b70c421987b588eac`). Không tái hiện nút có hậu tố dấu câu. So sánh tên Person sau khi bỏ dấu chấm, dấu phẩy và khoảng trắng ngoài chưa phát hiện nhóm trùng. Đây là kiểm tra hẹp. Không suy ra các tên chồng lấn khác là cùng người. Không sửa graph.

## Nghiệm thu

| Cổng | Kết quả |
|---|---|
| [Tập trung cuối](../results/ag98_final_focus.xml) | 298 đạt. 8 ca live không bật trong lượt này, được chạy trong bộ đầy đủ. |
| [Backend cuối](../results/ag98_final_backend.xml) | **691/691**, không bỏ qua. Đối chiếu JUnit giữ đủ 668 ID của 9.6, gồm 599 gốc và 74 live. Một cảnh báo deprecation của Starlette TestClient với httpx. |
| [Lịch sử](../results/ag98_history.xml) | 29/29. Đủ ID cũ. Năm blob từ 4e174ea đúng SHA-256 của manifest, dùng thư mục tạm. Không chạy model trên snapshot cũ. |
| [Frontend](../results/ag98_frontend.json) | 28/28 trong 6 tệp, gồm kiểm tra hiển thị và clipboard. Typecheck và production build thành công. OpenAPI khớp app.openapi(). |
| [Phát triển](../results/ag98_final_development.json) · [trace](../results/ag98_final_trace.json) · [so sánh](../results/ag98_final_comparison.json) | Qwen3 4B, 16384, cùng cấu hình. Đủ 48 ID, 46 quan sát được, 49 lượt kể cả tiền cảnh. Mã thoát 2 do SD001 và SD042 lệch snapshot Emotiv. Không tính hai ca này là đạt. |

| Chỉ số | 9.6 | Lượt đầu 9.8 | Mã cuối |
|---|---:|---:|---:|
| Khớp ngữ nghĩa | 45/48 | 45/48 | 45/48 |
| Truy xuất hoặc dừng đúng | 46/48 | 46/48 | 46/48 |
| Đầu cuối | 42/48 | 40/48 | 42/48 |
| Chiều và kế hoạch có thứ tự, mỗi chỉ số | 40/40 | 40/40 | 40/40 |
| Thời gian | 41/41 | 41/41 | 41/41 |
| Liên kết và tổng hợp, mỗi chỉ số | 43/43 | 43/43 | 43/43 |
| Kế hoạch sai được biên dịch | 0/43 | 0/43 | 0/43 |

[Lượt đầu](../results/ag98_comparison.json) có hai ca chuyển sang chờ duyệt vì trình bày trùng câu đã dẫn nguồn ở mỗi nhánh. SD023 lặp quan hệ công ty mẹ bốn lần ngoài lần đầu và SD025 lặp hai lần. Lỗi thuộc lớp diễn đạt. Sau khi tách phần chung theo ID, cả hai đạt. Không đổi fixture, scorer hay dữ liệu. Trace ghi 49 request QU và 38 request AG. Hash mã đo trùng cây làm việc. Mã cuối khớp checkpoint ở các trường hiểu câu đã xác thực, kế hoạch, observed, truy xuất, đường, aggregation và phán quyết. SD036 còn thiếu quan sát định nghĩa bậc trong bộ chấm. SD010, SD037, SD039 còn chờ duyệt diễn đạt. Tên thô trong draft khớp 32/43 so với 33/43, sau tinh chỉnh vẫn khớp 43/43. Bộ chấm không phát hiện phát biểu thiếu căn cứ trong 43 ca có đánh giá, 5 ca chưa quan sát. Không coi các ca chưa được chấm là đạt.

### Đánh giá Answer Generation

- [Đối chứng 9.6](../results/ag98_quality_baseline.json) nạp bộ sinh câu từ `git show 16d67a3:src/vnbizgraph/chatbot/answers.py` trong tiến trình riêng với QU và truy xuất giữ nguyên. [Mã cuối](../results/ag98_final_quality.json) dùng cùng 12 câu và cùng hàm check_answer. Rubric gốc **4/12 → 4/12**. Kết quả teammate 12/12 thuộc model và context khác. Không dùng làm bằng chứng cho tích hợp.
- Sáu câu Q02, Q03, Q06–Q09 bị trừ vì có cảnh báo trong văn bản. Q08 đã có khẳng định đúng điều kiện, vẫn bị trừ vì cảnh báo. Q01 đòi dẫn nguồn cạnh mặc dù chỉ hỏi metadata. Q10 “Tra cứu doanh nghiệp Lưu Ly QXTR.” trả stage_error trên cả hai bản. Trace tích hợp ghi InterpretationError do ValidationError ở bước hiểu câu, trước liên kết. Không sửa QU hoặc chuyển lỗi thành kết luận không có thực thể.
- Rubric đo trạng thái, chuỗi, dấu nguồn, số tối thiểu và sự có mặt của cảnh báo. Không đo chính xác sự thật, ngữ nghĩa, mức tự nhiên do người chấm, đầy đủ từng bước, độ đúng thời gian, trùng lặp hoặc tỷ lệ khẳng định vô căn cứ. [Kiểm tra bổ sung](../scripts/verify_ag98.py) đạt **14/15** trên các điều kiện áp dụng, ngoại lệ Q10. Đây là kiểm tra cấu trúc có đối chứng một phần, không phải điểm chính xác đầu cuối.
- [Đối chiếu sau chạy](../results/ag98_source_check.json) khớp 26/26 phát biểu về cạnh với đầu nguồn, đích, loại, ID cạnh, ID chứng cứ, trích đoạn có nội dung, URL bản sửa đổi và marker. Phép đếm Q04 có 1 công ty mẹ phân biệt của VinFast, Q05 có 496 nút công ty con phân biệt. Q06 giữ 5 đường với 1 bước chung. Q07 lấy 17 đường, đủ căn cứ và đóng gói 17, chỉ minh họa 2 cùng qua Tập đoàn Thế Giới Di Động. Số liệu không chứng minh tỷ lệ lỗi thực tế bằng 0.
- Lượt đối chứng gặp tải GPU cao, một request vượt 120 giây và được thử lại theo policy local. Không suy luận về tốc độ từ lần đo này. Không gọi model ngoài, không đọc tệp credential hay .env thật. Dừng ở nghiệm thu kỹ thuật.

## Danh mục tệp so với HEAD

Đã stage 25 tệp mã, schema, test và bằng chứng gốc của teammate. Bản sửa xung đột trùng hoàn toàn HEAD không có trong diff.

~~~text
docs/openapi.json
frontend/src/api/schema.d.ts
frontend/src/app/SidebarFooter.tsx
frontend/src/features/chat/AnswerPanel.tsx
frontend/src/features/chat/ChatPage.tsx
frontend/src/features/chat/MessageList.test.tsx
frontend/src/features/chat/MessageList.tsx
frontend/src/test/fixtures.ts
results/answer_quality_v2.json
scripts/evaluate_answer_quality.py
scripts/verify_ag98.py
src/vnbizgraph/api.py
src/vnbizgraph/api_models.py
src/vnbizgraph/chatbot/analytics.py
src/vnbizgraph/chatbot/answers.py
src/vnbizgraph/chatbot/config.py
src/vnbizgraph/chatbot/models.py
src/vnbizgraph/chatbot/orchestrator.py
tests/fixtures/answer_quality_v2.json
tests/test_answer_quality.py
tests/test_chatbot_adapters.py
tests/test_chatbot_analytics.py
tests/test_chatbot_answers.py
tests/test_chatbot_context.py
tests/test_chatbot_planning.py
~~~

Ngoài index có hai tài liệu và 16 tệp bằng chứng. Tiền tố ag98_final chỉ lần đo sau sửa. ag98_backend, ag98_focus, ag98_quality, ag98_development, ag98_trace và ag98_comparison giữ kết quả trung gian.

~~~text
docs/MILESTONE_9_8_ACCEPTANCE.md
docs/PROGRESS.md
results/ag98_backend.xml
results/ag98_comparison.json
results/ag98_development.json
results/ag98_final_backend.xml
results/ag98_final_comparison.json
results/ag98_final_development.json
results/ag98_final_focus.xml
results/ag98_final_quality.json
results/ag98_final_trace.json
results/ag98_focus.xml
results/ag98_frontend.json
results/ag98_history.xml
results/ag98_quality.json
results/ag98_quality_baseline.json
results/ag98_source_check.json
results/ag98_trace.json
~~~

## Lệnh kiểm tra lại

Chạy tại gốc dự án với Neo4j và Ollama local. Dùng tên mới để giữ nguyên các bằng chứng. Trên máy nghiệm thu, sandbox chặn ghi Git và truy cập dịch vụ local nên các bước đó chạy ngoài sandbox. Lệnh launcher run đã hết thời gian chờ web có sẵn. Đã kiểm tra trực tiếp Neo4j và Ollama, không lấy launcher làm bằng chứng nghiệm thu mới.

~~~powershell
$env:PYTHONUTF8 = '1'
$env:VNBIZGRAPH_IGNORE_DOTENV = '1'
$env:VNBIZGRAPH_CONFIG_FILE = $null
$env:PYTHONPATH = 'src;.'
$py = '.\.venv\Scripts\python.exe'
$id = Get-Date -Format yyyyMMdd-HHmmss
& $py -m scripts.run_qu_acceptance historical --output "results/history-$id.xml"
$env:CHATBOT_LIVE_TESTS = '1'
& $py -m pytest -q tests --ignore=tests/test_semantic_evaluation.py --tb=short -ra "--basetemp=.pytest_cache/ag-$id" "--junitxml=results/backend-$id.xml"
& $py -m scripts.run_qu_acceptance development --output "results/ag-$id-development.json"
& $py -m scripts.verify_ag98 --output "results/ag-$id-quality.json"
npm.cmd --prefix frontend run typecheck
npm.cmd --prefix frontend test -- --maxWorkers=1
npm.cmd --prefix frontend run build
git status --short --branch
git rev-parse HEAD MERGE_HEAD
git ls-files -u
git diff --cached --check
~~~
