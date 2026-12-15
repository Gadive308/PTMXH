# VN BizGraph v2.0 · Nghiệm thu Milestone 9.6

Ngày 15/12/2026 · Nhánh `integration/v2` · Chưa commit

| Phạm vi | Kết luận | Căn cứ |
|---|---|---|
| Hồi quy Ollama local | **PASS** | Đủ 599 test gốc, gồm 74 live. Các chỉ số chính và từng kết quả QU đã xác thực giữ nguyên. |
| Kỹ thuật đa provider | **PASS trong phạm vi local và mock** | 668/668 backend. Đã kiểm thử hợp đồng HTTP giả lập, policy, ngân sách, kiểm tra phản hồi, health và launcher. |
| Tương thích endpoint remote thật | **PENDING** | Chưa gọi API ngoài. Chưa xác minh model, số tham số, schema, tokenizer, usage hay khả năng 128K của deployment. |
| Khái quát độc lập | **PENDING** | 48 ca development không thay thế holdout độc lập. |

## Tính toàn vẹn và nguồn kết quả

Đã dùng lại artifact hoàn chỉnh. Không chạy lại inference, suite hay benchmark khi tiếp tục nghiệm thu. Đã đối chiếu số testcase trong XML, tên module và ID từng test với checkpoint. Cả 26 hash mã nguồn trong trace đều khớp workspace, bao gồm adapter, QU, AG, launcher và script nghiệm thu. Trace ghi mã nguồn không thay đổi trong lúc đo, Qwen3 4B và runtime 16384 token. Trường revision ghi HEAD trước commit. Hash nguồn trong trace phân biệt mã tích hợp với checkpoint.

| Bằng chứng | Kết quả |
|---|---|
| [Kiểm thử tập trung](../results/mp96_focus.xml) | 278 đạt, 1 live chưa bật. Ca hội thoại đổi chủ đề và thời gian đã đạt trong lượt đầy đủ. |
| [Backend](../results/mp96_backend.xml) | 668 đạt, 0 lỗi, 0 thất bại, 0 bỏ qua trong 495,237 giây. Gồm 599/599 ID cũ, 4 test adapter teammate và 65 test đa provider mới. Cảnh báo Starlette TestClient về httpx. |
| [Evaluator lịch sử](../results/mp96_history.xml) | 29/29 trong 0,345 giây, đúng bộ ID lịch sử. Năm tệp khớp manifest từ commit `4e174eaeab5a013a7c74cd540c133ea61f1faa7a`. Đánh giá riêng với snapshot hiện hành. |
| [Development](../results/mp96_development.json) và [trace](../results/mp96_trace.json) | Đủ 48 ID đúng thứ tự, 46 ca quan sát được và 49 lượt có trace khớp câu đã giải tham chiếu, gồm lượt tiền cảnh. Mã thoát 2 do hai đối chứng sai khác snapshot đã biết. |
| [So sánh theo ca](../results/mp96_comparison.json) | Dùng các hàm inspect và common trong script audit hiện có. Đã kiểm tra lại aggregate, hash fixture, ba hash harness, cấu hình và source trace. Các trường baseline tính lại khớp [metrics đã khóa](../results/qu_verified_metrics.json). |

## So sánh với 5ca892f

| Chỉ số | Checkpoint | Tích hợp |
|---|---:|---:|
| Khớp đầy đủ ngữ nghĩa | 45/48 | 45/48 |
| Truy xuất hoặc dừng đúng | 46/48 | 46/48 |
| Đầu cuối | 42/48 | 42/48 |
| Chiều quan hệ | 40/40 | 40/40 |
| Thứ tự kế hoạch | 40/40 | 40/40 |
| Thời gian | 41/41 | 41/41 |
| Mention sau xử lý, liên kết thực thể và aggregation, mỗi chỉ số | 43/43 | 43/43 |
| Kế hoạch sai đã biên dịch | 0/43 | 0/43 |
| Request QU / AG | 49 / 38 | 49 / 38 |
| Trung vị thời gian trên 46 ca | 6,768 giây | 7,058 giây |

Các mẫu số theo trường chỉ tính trường hợp áp dụng và quan sát được. Không tính các ca chưa quan sát thành đạt. Trung vị tăng khoảng 0,29 giây trong một lần đo. Chưa đủ phép lặp để quy nguyên nhân cho thay đổi code.

Hai lỗi đối chứng Emotiv `SD001` và `SD042` trùng baseline. `SD036` còn thiếu quan sát về định nghĩa bậc ở bộ chấm. `SD010`, `SD037`, `SD039` còn chờ phân xử diễn đạt. Không sửa fixture, manifest, scorer hay nhãn để thay đổi kết quả.

Chỉ chỉ số tên thô thay đổi theo ca, từ 31/43 lên 33/43. `SD004` có thêm HĐQT bị gán nhầm là Person ở draft. Bước tinh chỉnh đã bỏ mục này. `SD021`, `SD028` và `SD037` không còn các danh từ chung thừa trong draft. Không thay đổi thực thể cuối, kế hoạch hoặc kết quả. Chưa có căn cứ quy thay đổi draft cho tích hợp.

## Bảo toàn hợp đồng Question Understanding

Đối chiếu [hợp đồng QU](QU_INTEGRATION_CONTRACT.md), kiểm thử và các bản ghi cuối của cả 46 ca có dữ liệu. Toàn bộ Interpretation, plan, observed, aggregation, đường chắc chắn và chưa chắc chắn, trạng thái truy xuất, tiền cảnh và checks trùng checkpoint. Đối tượng câu trả lời chỉ khác thời gian và số token đầu ra ở hai ca SD007, SD008. Không khác nội dung, trích dẫn hay phán quyết.

- Giữ draft strict, trích tên từ câu nguồn, intent, alias, ràng buộc ID và xử lý mơ hồ. Không thay đổi quy tắc ngữ nghĩa trong QU.
- Giữ chiều lưu, bước có thứ tự, loại cạnh lặp, đơn vị đếm, tổng bậc và láng giềng phân biệt, ranking, limit, điều kiện thời gian và kiểm tra lại câu nguồn.
- Giữ hai lượt giải tham chiếu, 16 lượt lưu, làm rõ, đổi chủ đề, từ chối ngoài phạm vi và nhánh phụ chỉ được từ chối. Giữ kiểm tra kế hoạch và Cypher đọc có tham số.
- Bộ hồi quy có 66 ca nghiệm thu QU, 35 ca refinement, 29 ca hiểu câu ngoại tuyến cùng 10 live, 16 ca planner, 22 ca Cypher và 29 ca service. Các bộ này bổ sung cho những trường có ít quan sát trong development, nhất là ranking.
- AG chỉ thay đổi chỗ truyền ngân sách, kiểm tra số token và lọc lỗi. Không tích hợp phiên bản AG mới.

## Xử lý phát hiện của 9.5

| ID | Trạng thái và biện pháp |
|---|---|
| P0-01 | Đã sửa. Bắt buộc model và root remote tường minh khớp profile. Không lấy URL Ollama làm dự phòng. |
| P0-02 | Đã sửa. Dùng chung policy tổng tham số. Khi bật, thiếu metadata đáng tin cậy bị chặn. |
| P0-03 | Đã sửa. QU, AG và lời gọi phụ đều có trần output và ánh xạ tham số theo profile. |
| P0-04, P0-05 | Đã sửa. Kiểm tra lý do kết thúc. Thiếu finish reason không được coi là stop. |
| P1-01 | Đã sửa. Local tối đa 16384. Remote tối đa 131072 khi hồ sơ xác minh cho phép. |
| P1-02, P1-03 | Đã sửa ở adapter. Tokenizer native cho Ollama, cận ước lượng riêng cho remote. Đo cả envelope, kiểm tra usage thực trước khi nhận. |
| P1-04, P1-05 | Đã sửa. Profile chọn JSON Schema strict hoặc JSON object tường minh. Giữ strict Pydantic, enum, grounding và validation ngữ nghĩa. |
| P1-06, P1-07 | Đã sửa. Launcher tách nhánh, giữ Neo4j local và ownership. Health tách availability, policy, compliance và readiness. Kiểm thử launcher bằng mock. |
| P1-08, P1-09 | Đã sửa. Chuẩn hóa alias theo nguồn. Chỉ retry GET remote tạm thời, không tự gửi lại POST sinh. |
| P1-10 | Đã có số đo ở adapter theo stage, phân biệt logical calls và HTTP attempts. Harness đã khóa vẫn dành cho Ollama. Đo chi phí và đối chiếu usage đa provider thực còn chờ milestone sau. |
| P1-11 | Đã xử lý trong phạm vi mock. Kiểm tra URL, chặn redirect, tách môi trường tiến trình local, lọc lỗi và kiểm tra khóa giả trong log, exception, phản hồi và diagnostics. Không truy cập credential thật. |
| P1-12 | Đã sửa. Áp trần request cả khi không có lịch sử, cho QU, AG và lời gọi phụ. |

## Hợp đồng vận hành và phạm vi tệp

[Hướng dẫn cấu hình và smoke test](MULTI_PROVIDER.md) có đủ tên biến, mẫu experimental chưa kích hoạt, quy tắc profile, policy, token và cách kiểm chứng trước khi bật 128K. Mặc định local là `qwen3:4b-instruct`, 16384, QU / AG / phụ 1024 / 512 / 1024, biên 128, memory 6144 và 16 lượt. Health local đã báo 4.022.468.096 tham số. Chế độ thử nghiệm có thể tắt enforcement, chuẩn học thuật vẫn xét độc lập theo tổng 9 tỷ. Không xác nhận thông số của model remote.

Chỉ `config.py` có xung đột văn bản. Giữ thiết lập checkpoint và bổ sung profile. Đã rà soát các phần tự ghép trong `models.py`, `api.py`, `test_chatbot_adapters.py`. Cập nhật test teammate để yêu cầu profile, metadata tin cậy cho ca đạt và từ chối thiếu URL. Test kích thước, danh sách model và alias giữ mục tiêu ban đầu. Mock HTTP dùng Session và mã trạng thái tường minh.

Các tệp đã stage từ phần triển khai gồm `.env.example`, `docs/MULTI_PROVIDER.md`, `scripts/launcher.py`, `scripts/run_qu_acceptance.py`, `src/vnbizgraph/api.py`, `src/vnbizgraph/api_models.py`, bảy tệp trong `src/vnbizgraph/chatbot/` gồm `answers.py`, `config.py`, `context_budget.py`, `models.py`, `orchestrator.py`, `runner_tokens.py`, `understanding.py`, cùng `tests/test_chatbot_adapters.py` và `tests/test_multi_provider.py`.

Git đang ở trạng thái merge đã giải quyết xung đột. HEAD là `5ca892f034e7875cbc717063365353fb2aeb2c70`. MERGE_HEAD là `43184442c129894a4134834c6720d9fbe6dc2e27`. Không có entry unmerged. Lượt hoàn tất nghiệm thu giữ nguyên index. Báo cáo này, cập nhật tiến độ và sáu artifact `results/mp96_*` nằm ngoài index để chủ dự án duyệt.

Kiểm tra trạng thái bằng `git status --short --branch`, `git rev-parse HEAD MERGE_HEAD`, `git ls-files -u` và `git diff --cached --check`. Không commit, push hay tích hợp thêm commit khác.
