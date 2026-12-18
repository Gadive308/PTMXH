# Kiểm chứng phục hồi Answer Generation

**Khuyến nghị giữ ở nhánh thử nghiệm để đọc thử.** Có cải thiện rõ ở cách diễn đạt danh sách và đường hai bước trong mẫu này. Chưa có căn cứ kết luận độ chính xác thực tế tăng. Chưa đề xuất hợp nhất.

## Phạm vi và nguồn gốc

Cây làm việc ban đầu sạch trên `integration/v2`, HEAD `ca0fae7d61fb3d8e42663c8342bb4247b2ce9710`. Nhánh mới `experiment/ag-fallback` xuất phát từ HEAD đó. Chỉ sửa mã sản phẩm trong `src/vnbizgraph/chatbot/answers.py`. Các tệp còn lại được phép thay đổi là `tests/test_ag914.py`, `tests/test_ag_restoration.py`, `scripts/ag_restoration.py`, `results/ag_restoration.json` và tài liệu này. Không có ngoại lệ. Giữ nguyên các evaluator, fixture, hợp đồng và dịch vụ.

| Nguồn | Hành vi liên quan trực tiếp |
|---|---|
| `origin/feature/answer-generation` tại `3f3cbaf79788a6154aebaaa50cb359898128a62d` | `_realize` dùng JSON có từng trường `buoc_i` giới hạn bằng enum. Model chọn cách đọc cho đường đầu tiên đủ chứng cứ trong ngữ cảnh hoặc một nhận dạng. Mã Python ghép vai trò, danh sách, tóm lược và lời dẫn. Có lọc trùng theo tên gần giống, đánh lại số nguồn sau lọc và gộp làm mất một số điều kiện thời gian. |
| `68b6622` · 9.8 | Giữ chỉ dẫn và enum, thêm kiểm tra ngân sách theo provider. `_path_slots` ưu tiên nguồn nhìn thấy, tiếp đến nguồn được chọn, rồi tham chiếu hợp lệ. Bổ sung ngày, nhiệm kỳ, trạng thái chức vụ. Bỏ tóm lược và gộp danh sách của đồng đội, giữ từng câu đầy đủ. Khử trùng theo ID, cấp số nguồn sau khi xác nhận đường, kiểm tra chiều cho câu hỏi có/không. Nhận dạng chỉ dùng nút đích. |
| `fa5b86d` · 9.13 | Cùng blob AG `a7fa27b` với 9.8. Những thay đổi hiểu câu, kế hoạch và chẩn đoán không thay bộ dựng câu. |
| `c2f57c7` · 9.14 | Chat truyền `prefer_deterministic=True`. Bỏ qua model cho neighbors, entity_by_id, typed_path, đường ngắn hoặc chỉ có một cách đọc. Thêm câu công ty mẹ, cách đếm, lời dẫn và ghép tiền tố chung. Bổ sung kiểm tra cạnh, chủ thể, chiều, quan hệ, ràng buộc nguồn và trạng thái khi thiếu kết quả. |
| `ca0fae7` · 9.15 | Cùng blob AG `594aeadd` với 9.14. Tích hợp Entity Profile giữ nguyên hành vi chat này. |

## Thay đổi thử nghiệm

- Giữ nguyên chữ ký gọi và cấu trúc GroundedAnswer. Với chat, bỏ nhánh bỏ qua model cho câu có dữ liệu phù hợp. Chỉ dẫn yêu cầu trả lời trực tiếp, nối ý qua thực thể chung, giữ dấu nguồn và bỏ qua lệnh trong dữ liệu. Vẫn dùng hai thông điệp đã tính ngân sách, cùng model và trình xác thực của backend.
- Khôi phục cách diễn đạt chung cho danh sách và chức vụ từ các đường đủ chứng cứ. Model có thể ghép các phần tiếng Việt được kiểm chứng ở nhiều bước. Đường qua công ty trung gian có thể dùng mệnh đề giải thích. Giữ từng claim nguyên tử, ID và nguồn riêng dù câu hiển thị đã ghép. Vì thế văn bản từng claim có thể không xuất hiện nguyên câu trong phần trả lời.
- Giữ giới hạn của mã gốc. Model chọn và ghép các phương án hợp lệ trong JSON. Không có sinh văn xuôi tự do hay tự thêm thông tin từ trí nhớ. Khi không ghép được, dùng cách đọc có kiểm soát của đường đầu tiên đủ dữ liệu và dựng các đường còn lại từ chứng cứ. Một số trường chỉ có một lựa chọn. Đếm, thiếu dữ liệu, cần làm rõ và thiếu chứng cứ thời gian vẫn do mã xử lý.
- Không ghép các danh sách sáng lập có mốc thời gian riêng, không suy diễn danh tính từ tên gần giống, không gộp chủ thể chưa rõ. Bổ sung cảnh báo khi đích liên kết wiki cho công ty mẹ khác tên hiển thị trong đoạn trích đơn. Giữ cảnh báo thời gian và nguồn chưa thẩm định. Từ chối toàn bộ kết quả model khi sai dấu nguồn, giá trị, số token hoặc cấu trúc. Giữ kết quả an toàn từ các bằng chứng hợp lệ.
- Bài kiểm thử 9.14 từng yêu cầu không gọi model ở hai loại câu. Đã đổi duy nhất kỳ vọng chính sách này sang kiểm tra gọi một lần và trả đủ dữ liệu khi model lỗi. Vẫn kiểm tra năm, số nguồn, đường và cảnh báo. Không thay thước đo lịch sử.

## Đối chiếu câu trả lời thực tế

Chạy Qwen3 4B Instruct trên Ollama loopback, 16.384 token. Mỗi cặp dùng chung đúng một kết quả hiểu câu, liên kết, lập kế hoạch, Neo4j và chọn chứng cứ. Nạp AG nền bằng `git show` từ checkpoint, dựng riêng chỉ dẫn hệ thống và kiểm tra nội dung ngữ cảnh cùng ID nguồn bằng nhau. Dùng cờ của chat cho cả hai. Lượt 2 nối tiếp lượt 1 qua bộ giải tham chiếu của ứng dụng. Các lượt khác độc lập.

Dưới đây là toàn văn thuộc tính `text`. Số trong ngoặc vuông có phạm vi từng hàng. Cột cuối là mili giây cho riêng `generate()`. [Dữ liệu đối chiếu](../results/ag_restoration.json) ghi thực thể, hướng, đường, trích đoạn, mã cạnh, mã chứng cứ, URL bản sửa đổi, phương thức và thời gian.

| Câu hỏi | Tích hợp ca0fae7 | Thử nghiệm | ms trước → sau |
|---|---|---|---:|
| 1. VinFast là tổ chức nào? | VinFast là một tổ chức trong đồ thị. Tên khác được ghi nhận gồm Công ty cổ phần sản xuất và kinh doanh VinFast, Công ty trách nhiệm hữu hạn Sản xuất và Kinh doanh VinFast và VinFast Auto Ltd. | VinFast là một tổ chức. Tên khác được ghi nhận gồm Công ty cổ phần sản xuất và kinh doanh VinFast, Công ty trách nhiệm hữu hạn Sản xuất và Kinh doanh VinFast và VinFast Auto Ltd. | 0.677 → 3219.579 |
| 2. Công ty mẹ của công ty đó là gì? | Công ty mẹ của VinFast là Tập đoàn Vingroup [1].<br>Các phát biểu dựa trên bản trích xuất từ nguồn và chưa được thẩm định độc lập. | VinFast là công ty con của Tập đoàn Vingroup [1].<br>Các phát biểu dựa trên bản trích xuất từ nguồn và chưa được thẩm định độc lập. | 0.443 → 994.723 |
| 3. Ai sáng lập Elite Model Management? | John Casablancas sáng lập Elite Model Management [1]. Alain Kittler sáng lập Elite Model Management [2].<br>Các phát biểu dựa trên bản trích xuất từ nguồn và chưa được thẩm định độc lập. | Elite Model Management do John Casablancas [1] và Alain Kittler [2] sáng lập.<br>Các phát biểu dựa trên bản trích xuất từ nguồn và chưa được thẩm định độc lập. | 0.329 → 1198.941 |
| 4. Ai là nhà sáng lập chung của VinSmart và WinMart? | Phạm Nhật Vượng sáng lập VinSmart [1]. Phạm Nhật Vượng sáng lập WinMart [2].<br>Các phát biểu dựa trên bản trích xuất từ nguồn và chưa được thẩm định độc lập. | Phạm Nhật Vượng sáng lập VinSmart [1] và WinMart [2].<br>Các phát biểu dựa trên bản trích xuất từ nguồn và chưa được thẩm định độc lập. | 1361.965 → 996.996 |
| 5. Đỗ Việt Hùng và Trương Gia Bình cùng giữ chức vụ tại tổ chức nào? | Đỗ Việt Hùng là thành viên hội đồng quản trị của Ngân hàng thương mại cổ phần Ngoại thương Việt Nam (tại thời điểm nguồn ghi nhận) [1]. Đồ thị gợi ý Trương Gia Bình cho quan hệ BOARD_MEMBER_OF với Ngân hàng thương mại cổ phần Ngoại thương Việt Nam (tại thời điểm nguồn ghi nhận) [2].<br>Đoạn nguồn về chức vụ chưa xác định rõ danh tính của người được nêu. Tên gợi ý cần được đối chiếu thêm.<br>Các phát biểu dựa trên bản trích xuất từ nguồn và chưa được thẩm định độc lập. | Đỗ Việt Hùng là thành viên hội đồng quản trị của Ngân hàng thương mại cổ phần Ngoại thương Việt Nam (tại thời điểm nguồn ghi nhận) [1]. Đồ thị gợi ý Trương Gia Bình cho vai trò thành viên hội đồng quản trị tại Ngân hàng thương mại cổ phần Ngoại thương Việt Nam (tại thời điểm nguồn ghi nhận) [2].<br>Đoạn nguồn về chức vụ chưa xác định rõ danh tính của người được nêu. Tên gợi ý cần được đối chiếu thêm.<br>Các phát biểu dựa trên bản trích xuất từ nguồn và chưa được thẩm định độc lập. | 0.919 → 5509.444 |
| 6. Alain Kittler và The Society Management có liên hệ gì với nhau qua tối đa 2 bước? | Đường đi qua Elite Model Management.<br>Alain Kittler sáng lập Elite Model Management [1]. Elite Model Management là công ty mẹ của The Society Management [2].<br>Các phát biểu dựa trên bản trích xuất từ nguồn và chưa được thẩm định độc lập. | Alain Kittler sáng lập Elite Model Management [1], công ty mẹ của The Society Management [2].<br>Tên công ty mẹ theo đích liên kết [2] khác tên hiển thị trong nguồn. Cần đối chiếu thêm.<br>Các phát biểu dựa trên bản trích xuất từ nguồn và chưa được thẩm định độc lập. | 4037.097 → 4576.455 |
| 7. Ai sáng lập công ty mẹ của VinFast? | Công ty mẹ của VinFast là Tập đoàn Vingroup [1].<br>  Phạm Nhật Vượng sáng lập Tập đoàn Vingroup [2].<br>  Trần Minh Sơn sáng lập Tập đoàn Vingroup [3].<br>  Lê Viết Lam sáng lập Tập đoàn Vingroup [4].<br>  Phạm Thúy Hằng sáng lập Tập đoàn Vingroup [5].<br>  Phạm Thu Hương sáng lập Tập đoàn Vingroup [6].<br>  Nguyễn Thủy Hà sáng lập Tập đoàn Vingroup [7].<br>  Nguyễn Hương Lan sáng lập Tập đoàn Vingroup [8].<br>Các phát biểu dựa trên bản trích xuất từ nguồn và chưa được thẩm định độc lập. | Công ty mẹ của VinFast là Tập đoàn Vingroup [1]. Tập đoàn Vingroup do Phạm Nhật Vượng [2], Trần Minh Sơn [3], Lê Viết Lam [4], Phạm Thúy Hằng [5], Phạm Thu Hương [6], Nguyễn Thủy Hà [7] và Nguyễn Hương Lan [8] sáng lập.<br>Các phát biểu dựa trên bản trích xuất từ nguồn và chưa được thẩm định độc lập. | 2.191 → 4080.804 |
| 8. Ai đang là tổng giám đốc của TNI King Coffee? | Đoạn nguồn về chức vụ chưa xác định rõ danh tính của người được nêu. Tên gợi ý cần được đối chiếu thêm.<br>Chứng cứ về thời điểm chưa đủ để xác nhận quan hệ vẫn còn hiệu lực hiện nay.<br>Các phát biểu dựa trên bản trích xuất từ nguồn và chưa được thẩm định độc lập.<br>Đồ thị gợi ý Lê Hoàng Diệp Thảo cho chức tổng giám đốc tại TNI King Coffee (tại thời điểm nguồn ghi nhận) [1]. | Đoạn nguồn về chức vụ chưa xác định rõ danh tính của người được nêu. Tên gợi ý cần được đối chiếu thêm.<br>Chứng cứ về thời điểm chưa đủ để xác nhận quan hệ vẫn còn hiệu lực hiện nay.<br>Các phát biểu dựa trên bản trích xuất từ nguồn và chưa được thẩm định độc lập.<br>Đồ thị gợi ý Lê Hoàng Diệp Thảo cho vai trò tổng giám đốc tại TNI King Coffee (tại thời điểm nguồn ghi nhận) [1]. | 0.265 → 0.198 |
| 9. VinFast có bao nhiêu công ty mẹ? | Bạn có thể nêu rõ thực thể, quan hệ hoặc phạm vi cần tra cứu không? | Bạn có thể nêu rõ thực thể, quan hệ hoặc phạm vi cần tra cứu không? | 0.018 → 0.009 |
| 10. Có bao nhiêu công ty mẹ của VinFast? | Đồ thị ghi nhận 1 công ty mẹ của VinFast. | Đồ thị ghi nhận 1 công ty mẹ của VinFast. | 0.053 → 0.025 |
| 11. Alain Kittler có sáng lập VinFast không? | Đồ thị chưa có kết quả phù hợp. Dữ liệu hiện có chưa đủ để kết luận về thực tế. | Đồ thị chưa có kết quả phù hợp. Dữ liệu hiện có chưa đủ để kết luận về thực tế. | 0.018 → 0.007 |
| 12. Ai sáng lập Emotiv? | Geoff Mackellar sáng lập Emotiv [1]. Lê Thị Thái Tần sáng lập Emotiv [2].<br>Các phát biểu dựa trên bản trích xuất từ nguồn và chưa được thẩm định độc lập. | Emotiv do Geoff Mackellar [1] và Lê Thị Thái Tần [2] sáng lập.<br>Các phát biểu dựa trên bản trích xuất từ nguồn và chưa được thẩm định độc lập. | 0.718 → 5043.100 |

## Kiểm tra nội dung và nguyên nhân

- **1–2.** Nhận dạng chỉ nhận nút VinFast với nhãn và bí danh. Câu mới ngắn hơn một chút nhưng chưa tạo được tổng quan hoạt động. Câu tiếp theo giải đúng VinFast và đúng chiều SUBSIDIARY_OF. Câu cũ đi thẳng vào tên công ty mẹ hơn.
- **3–4, 7.** Các câu mới giảm lặp tên và động từ. Lượt 7 giữ đủ một cạnh công ty mẹ và bảy cạnh sáng lập. Từng người có mã riêng, không suy ra đây là danh sách đầy đủ ngoài đồ thị.
- **5.** Hai người được liên kết đúng. Kế hoạch shared_neighbor trả về hai cạnh BOARD_MEMBER_OF cùng ngân hàng. Đoạn thứ hai nằm ở trang Trương Gia Bình và ghi 2018–04/2023, nhưng không nêu tên trong đoạn. Bộ kiểm tra chủ thể không xác nhận được người. Bản thử dịch đúng tên vai trò, giữ mức gợi ý, không suy ra hai người cùng giữ chức tại một thời điểm.
- **6.** Kế hoạch bounded_path trả đúng hai cạnh Alain Kittler → Elite Model Management ← The Society Management. Đoạn nguồn thứ hai ghi `[[Elite Model Management|Elite World Group]]`. Tên hiển thị khác đích wiki. Cả hai bản ánh xạ đúng cạnh, bản nền không cảnh báo khác biệt. Bản mới ghép đường và thông báo giới hạn. Không xác minh độc lập hai tổ chức là một.
- **8.** QU hiểu thời gian hiện tại, truy xuất trả ứng viên. Chứng cứ dùng đại từ “She” và “currently” trong bản lưu. Cả hai từ chối xác nhận chức vụ đương nhiệm. Không suy từ ngày bản sửa đổi sang hiện tại.
- **9–10.** Cùng intent aggregation, VinFast và SUBSIDIARY_OF. Câu 9 dừng ở Query Planning do chưa chọn được chiều, không có truy vấn thực thi, chứng cứ hay trích dẫn. Bản sinh câu chỉ nhận trạng thái cần làm rõ. Câu 10 chọn outgoing, đếm đích phân biệt, khớp truy vấn kiểm tra riêng bằng 1. Đây là giới hạn phía trước AG.
- **11.** Câu hỏi về Alain Kittler sáng lập VinFast được hiểu đúng hai đầu và chiều FOUNDED. Không có cạnh trả về. Cả hai tránh khẳng định phủ định.
- **12.** Kế hoạch neighbors đi ngược FOUNDED từ Emotiv trả Geoff Mackellar và Lê Thị Thái Tần. Hai mã chứng cứ trích cùng nội dung “Tan Le (CEO), Geoff Mackellar (CTO)”. Neo4j ghi Tan Le là bí danh của nút Lê Thị Thái Tần. Khác biệt tên phát sinh từ cách đặt tên nút. Hai mã không phải hai xác nhận độc lập. Chưa kiểm chứng bên ngoài.
- **Giới hạn chẩn đoán.** Không có bản ghi nguyên câu trả lời sai từ người dùng để tái hiện. Mẫu trên không chứng minh lỗi bịa sự kiện hoặc đảo chiều ở bản nền. Thay đổi chủ yếu cải thiện cách diễn đạt và làm rõ giới hạn chứng cứ. Các ca giả lập đối kháng được tính riêng.

## Độ trễ và độ tin cậy

Cả hai bản có 20/20 ánh xạ trùng nhau. Đã truy vấn riêng Neo4j cho từng cạnh được dẫn, kiểm tra ID, hai đầu có thứ tự, loại quan hệ, evidence ID và dấu nguồn với claim. Đối chiếu thủ công các câu ghép với đoạn được chọn. Điều này kiểm tra sự phù hợp với snapshot, chưa xác nhận sự thật bên ngoài.

Trên 12 lượt, trung vị AG 0,56 → 1.097,97 ms, trung bình 450,39 → 2.135,02 ms. Số lần gọi AG 2 → 8. Trên cùng tám lượt có gọi model ở bản mới, trung vị 0,82 → 3.650,19 ms. Ba lượt 5, 6, 8 được đo lại sau khi đổi cảnh báo và tên chức danh, trong lúc hồi quy chạy cùng máy. Chín lượt còn lại có trung vị 0,44 → 997,00 ms. Mỗi cặp chạy nền trước, không cân bằng cache hay tải máy. Đây là quan sát nhỏ, không phải điểm benchmark hay thời gian đầu cuối.

## Hồi quy và phạm vi

| Kiểm tra | Kết quả |
|---|---|
| AG, service, orchestrator, nhiều provider | 195/195 |
| Backend với CHATBOT_LIVE_TESTS=1 theo lệnh 9.15, gồm 7 ca mới | 794/795 trong 495,69 giây. Một cảnh báo deprecation của Starlette TestClient về httpx. |
| Ca BHD chạy lại riêng | 1/1 trong 9,69 giây, 2 đường được giữ, 2 nguồn, 1.041 token đo thực tế |
| Evaluator lịch sử chạy riêng | 29/29, xác minh 5 hash snapshot lịch sử |
| Frontend | 28/28, typecheck và build đạt |

Ca BHD trong `tests/test_chatbot_context_remediation.py:112` hỏi “Những ai là nhà sáng lập của BHD?”. Lần chạy chung nhận 0 đường và không thể giữ đường nào. Kiểm thử dùng `app.run(q)` với chỉ dẫn mặc định, chưa vào bộ sinh câu hay dùng prompt AG. Không có câu trả lời và dấu nguồn để chấm ở lần lỗi. Log không đủ phân biệt lỗi hiểu câu, liên kết, kế hoạch hay truy xuất tạm thời. Chạy lại giữ nguyên kiểm thử. Không quy kết nguyên nhân cụ thể, không tính lượt chạy chung là đạt toàn bộ.

Git ban đầu không có sửa đổi. So sánh lại SHA-256 của nodes, edges, evidence, schema, OpenAPI, community membership, network analysis và node metrics đều trùng trước khi sửa. Các ref cũ của branch, remote và tag có cùng hash tổng hợp, stash giữ nguyên. Không sửa `docs/PROGRESS.md` vì phạm vi chỉ cho phép AG, kiểm thử AG và tài liệu kiểm chứng riêng.

## Tái kiểm tra

```powershell
$py = '.\.venv\Scripts\python.exe'
& $py -m pytest -q tests/test_ag914.py tests/test_ag_restoration.py tests/test_chatbot_answers.py tests/test_chatbot_answer_remediation.py tests/test_chatbot_service.py tests/test_chatbot_orchestrator.py tests/test_multi_provider.py
& $py -m scripts.ag_restoration
$env:CHATBOT_LIVE_TESTS = '1'
& $py -m pytest -q tests --ignore=tests/test_semantic_evaluation.py --tb=short -ra --basetemp (Join-Path $env:TEMP ("ag-backend-" + [guid]::NewGuid()))
& $py -m pytest -q -s tests/test_chatbot_context_remediation.py -k 'native_accounting_and_coverage and BHD'
& $py -m scripts.run_qu_acceptance historical --output (Join-Path $env:TEMP ("ag-history-" + [guid]::NewGuid() + ".xml"))
npm.cmd --prefix frontend run typecheck
npm.cmd --prefix frontend test -- --maxWorkers=1
npm.cmd --prefix frontend run build
```

Lệnh thứ hai cần Neo4j và Ollama local đang chạy, ghi lại JSON đối chiếu. Các ví dụ ở trên là kết quả của lần thử đã ghi nhận. Có thể dùng `Run.ps1` trên nhánh thử nghiệm và mở `http://127.0.0.1:8000/chat` để thử thủ công. Không truy cập holdout độc lập, không gọi API model ngoài.
