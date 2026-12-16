# Milestone 9.13 · Kế hoạch khắc phục đề xuất

**Chờ phê duyệt.** Tài liệu thuộc [kiểm toán 9.12](MILESTONE_9_12_ARCHITECTURE_AUDIT.md). Chưa triển khai hoặc chạy thử các thay đổi dưới đây. Mã R tra trong [kiểm kê](GRAPH_RAG_RULE_INVENTORY.md), P và SD tra tại [kết quả kiểm toán](../results/architecture_audit_912.json). Module tính từ src/vnbizgraph/chatbot.

## Phạm vi tối thiểu

Chọn phương án A, theo thứ tự C1, C2, C3. C1 và C2 xử lý hai lỗi chức năng đã gặp. C3 xử lý sai khác hợp đồng đích duy nhất làm đổi điểm giữa hai model. Mỗi thay đổi có thể tách và hoàn tác riêng. Không ghép thêm mở rộng ngôn ngữ truy vấn hoặc sinh tự do.

Giữ API và frontend, schema graph, snapshot, metric, benchmark, scorer, prompt nếu không cần đổi, giới hạn truy xuất và cấu hình runtime 16.384/131.072. Model học thuật vẫn phải ≤9B. Không thêm lời gọi model, không dùng Cypher do model viết, không gắn quy tắc với tên, ID, từ khóa riêng của đáp án hay số liệu snapshot. Các kiểm thử đề xuất là kiểm thử chức năng tách khỏi fixture đã khóa. Không dùng chúng làm holdout.

### C1 · Ưu tiên cao nhất · Phân tích nhất quán điều kiện đường đi

- **Vấn đề và bằng chứng.** 9.10 path bị hỏi lại dù intent đúng. P1 và R25 cho thấy từ nối còn thừa làm hai cách diễn đạt tương đương có kết quả khác nhau. 46 ca quan sát không có bounded_path.
- **Module và hành vi.** question_forms.py, understanding.py, query_planning.py. Dùng chung kết quả phân tích hai neo, cụm độ sâu tối đa, kiểu kết nối và phần điều kiện chưa hiểu. Chỉ tiêu thụ từ nối gắn với cụm đã nhận diện. Duy trì kiểm tra độc lập về ID, độ sâu, chiều và giới hạn trước thực thi. Không coi riêng intent hay từ “đường” là đủ.
- **Lợi ích và rủi ro.** Tránh hỏi lại thừa. Có nguy cơ bỏ sót “qua X”, “chỉ qua”, “đúng”, “ngắn nhất”, yêu cầu có hướng hoặc biến câu hỏi quan hệ trực tiếp thành tìm đường.
- **Kiểm thử bắt buộc.** Với Link giả cố định, so các cặp có hoặc không có từ nối, dạng hỏi tường minh, đảo hai tên, đổi tên hợp lệ. Phản ví dụ gồm cùng một ID, thiếu đầu, vượt độ sâu, bắt buộc qua nút thứ ba, chính xác số bước, hướng, đếm đường và kiểm tra quan hệ cụ thể.
- **Nghiệm thu.** Ba biến thể dương P1 cùng bounded_path hai đầu, hai chiều, max_hops 2. Hai ca âm P1 vẫn dừng. Không nới giới hạn, không mất điều kiện bắt buộc, không chuyển sai truy vấn đếm hoặc trực tiếp. Kiểm tra cả plan và tham số biên dịch, không chỉ câu chữ.
- **Hoàn tác.** Khôi phục đồng thời helper và hai nơi gọi nếu có bất kỳ ca âm nào được phép đọc ngoài ý định. Giữ bộ kiểm thử để mô tả giới hạn cũ.

### C2 · Ưu tiên cao nhất · Tách metric khỏi phạm vi liên thông

- **Vấn đề và bằng chứng.** 9.10 average lỗi ở QU. P2 tái hiện maxItems 0, thiếu metric và việc ghi đè một metric thành hai. R05/R07/R15/R29. Chưa biết draft gốc.
- **Module và hành vi.** understanding.py, kiểm tương thích với analytics.py và orchestrator.py. Nhận diện đại lượng và phạm vi trước khi tạo schema động. Cụm thành phần liên thông lớn nhất bổ nghĩa cho đường đi trung bình được coi là phạm vi. Câu riêng hỏi số thành phần vẫn dùng components. Cùng một quyết định phải chi phối schema, tinh chỉnh và nhánh trả snapshot. Không tự chuyển phạm vi toàn mạng, đồ thị có hướng hay tập con tùy ý thành LCC. Giữ hoãn khi không có khả năng trả đúng phạm vi.
- **Lợi ích và rủi ro.** Dùng được nhánh average_shortest_path_lcc đã có. Rủi ro trả sai phạm vi, nuốt câu hỏi nhiều đại lượng hoặc nhầm đường giữa hai tên.
- **Kiểm thử bắt buộc.** Phát JSON cố định qua schema và interpret với biến thể P2, có và không có “đồ thị”. Thử riêng hỏi components, hai đại lượng thật, tên riêng trùng thuật ngữ, lọc năm, phạm vi khác, đường hai đầu, PageRank và degree. Kiểm hai trạng thái cờ snapshot với dữ liệu giả cục bộ, gồm trường hợp thiếu số liệu.
- **Nghiệm thu.** Hai cách hỏi LCC chấp nhận một average_path_length và không thêm components. Khi được phép trả, lấy đúng giá trị có sẵn và nêu rõ phạm vi. Khi tắt cờ vẫn hoãn. Đầu vào trống chỉ được sửa khi nguồn xác định duy nhất metric, còn mơ hồ phải dừng an toàn. Không biến hai metric thực thành một.
- **Hoàn tác.** Khôi phục cùng lúc khâu chọn metric và tạo schema nếu trả sai phạm vi hoặc thay đổi cách xử lý câu nhiều đại lượng. Không đụng tệp số liệu.

### C3 · Ưu tiên tiếp theo · Nhãn đích theo vai trò

- **Vấn đề và bằng chứng.** P3, SD011, SD038 và SD041, R12. Nhãn rộng chưa được đặc tả lại khi có bổ ngữ. Hai kế hoạch hiển thị trùng nhưng bộ lọc expected có thể khác.
- **Module và hành vi.** question_forms.py và understanding.py. Phân biệt nhãn tên neo với kiểu thực thể được hỏi. Hợp nhất cách lấy nhãn từ cụm nghi vấn đã che tên và kiểm vai trò với schema. Chỉ thu hẹp null hoặc nhãn cơ sở khi có đủ căn cứ cho một loại. Bảo toàn nhãn cụ thể đúng. Nếu xung đột chưa giải được, yêu cầu xác nhận. Giữ nghĩa “mọi loại” cho ranking.
- **Lợi ích và rủi ro.** Nhất quán từ QU tới bộ lọc. Nguy cơ ép Organization cho Person, nhầm vai trò, đổi truy vấn tồn tại hai đầu hoặc xếp hạng toàn mạng.
- **Kiểm thử bắt buộc.** Phát lại hai draft của từng ca P3 sau giải phiên. Đổi tên, vị trí bổ ngữ và vai trò đích. Có trường hợp hỏi người, hỏi chung, nhãn cụ thể đúng, xung đột, hai đầu xác định, SD036 và chuỗi nhiều bước P9.
- **Nghiệm thu.** Sáu lượt P3 đều cho đích Organization, giữ đúng neo và thời gian. Với SD011, kiểm cả MERGED_INTO outgoing và tham số expected. Không thay quan hệ, hướng, phạm vi hoặc ép nhãn ở các ca âm. Không sửa chuẩn chấm để đạt điểm.
- **Hoàn tác.** Khôi phục chính sách nhãn cũ nếu mất một diễn giải cụ thể hợp lệ hoặc làm sai bộ lọc. Chấp nhận giới hạn SD011 đã biết trong thời gian điều tra.

## Tùy chọn ngoài phạm vi tối thiểu

### O1 · Truy vết nguồn thay đổi và lỗi

- **Vấn đề và bằng chứng.** Q10 và average thiếu trường lỗi. Bản ghi plan rút gọn che khuất nhãn lọc SD011.
- **Module và hành vi.** understanding.py, orchestrator.py, query_planning.py và công cụ chẩn đoán độc lập. Khi bật chẩn đoán, ghi tên tầng, loại lỗi, đường dẫn trường, tên quy tắc, thay đổi loại ngữ nghĩa, giới hạn và vai trò đã chuẩn hóa. Không ghi prompt, nội dung riêng tư, credentials hoặc giá trị đầu vào lỗi.
- **Lợi ích và rủi ro.** Phân biệt lỗi draft, sửa, liên kết và plan. Rủi ro lộ dữ liệu hoặc làm tăng chi phí log.
- **Kiểm thử và nghiệm thu.** Tiêm lỗi giả ở từng tầng, kiểm dữ liệu nhạy cảm giả không đi vào log. Phân biệt được hai lỗi P2 và hai target P3. Bật hoặc tắt phải cho cùng kết quả, schema API, số request. Không sửa scorer.
- **Hoàn tác.** Tắt chẩn đoán và rút bộ thu sự kiện riêng.

### O2 · Thử nghiệm model đề xuất trước có ràng buộc

- **Vấn đề và bằng chứng.** P4 cho thấy từ đồng nghĩa có thể bị cấm trước draft. Qwen cần nhiều sửa nên bỏ toàn bộ cơ chế phục hồi có rủi ro.
- **Module và hành vi.** Thử riêng ở understanding.py, question_forms.py. Dùng gợi ý ngôn ngữ để ưu tiên thay vì loại cứng một số quan hệ có trong schema. Kiểm predicate, vai trò và nguồn trước khi cho qua, giữ nhánh sửa đã có căn cứ.
- **Lợi ích và rủi ro.** Có thể giảm phụ thuộc từ vựng. Tăng token và nguy cơ chọn cạnh có thật trong schema nhưng sai câu hỏi.
- **Kiểm thử và nghiệm thu.** Stub cho P4, tên chứa vai trò, đảo chủ thể P6, quan hệ không tồn tại và P9. Chấp nhận đề xuất có căn cứ cho từ đồng nghĩa, loại quan hệ ngoài schema, không thêm cạnh từ tên, giữ chuỗi cũ và ngân sách. Chỉ đánh giá năng lực model nhỏ trong thí nghiệm được duyệt riêng.
- **Hoàn tác.** Rút thử nghiệm và giữ schema động đã hiệu chỉnh ở C2.

### O3 · Biểu diễn chuỗi có thứ tự nếu cần mở rộng

- **Vấn đề và bằng chứng.** P5, P7, P9 và R24. Tập hints không chứa số lần lặp hay thời gian riêng từng bước.
- **Module và hành vi.** Thử bộ chuyển đổi giới hạn ở understanding.py và query_planning.py, kiểm tương thích cypher.py. Biểu diễn bước, biến đầu cuối và điều kiện gắn theo vai trò. Chỉ hạ xuống template hiện có khi không mất nghĩa, dừng với biểu thức chưa hỗ trợ.
- **Lợi ích và rủi ro.** Giữ thứ tự và phát hiện điều kiện bỏ sót. Tăng độ phức tạp schema, ảnh hưởng model nhỏ và khả năng tương thích.
- **Kiểm thử và nghiệm thu.** P5, P7, P9, bước lặp, đảo chiều, chuỗi không có nghiệm và nhiều nghiệm. Giữ từng bước của P9. Không hạ chuỗi hai bước thành một, không áp hai năm thành một năm, không cho phép template mới ngoài danh sách.
- **Hoàn tác.** Rút bộ chuyển đổi, giữ hợp đồng Interpretation hiện tại và từ chối tổ hợp chưa hỗ trợ.

### O4 · Giải thích trên claim đã xác minh

- **Vấn đề và bằng chứng.** R34–R37, 42/46 văn bản giống nhau và enum giới hạn cách diễn giải. Chưa có bằng chứng người dùng cần thêm lời giải thích ở mọi lượt.
- **Module và hành vi.** answers.py, kiểm hợp đồng contracts.py và graph_view.py. Thử thêm cách trình bày theo vai trò từng bước và liên kết giữa các claim có chung ID. Không thay dữ kiện, không đưa văn bản tự do vào kết quả.
- **Lợi ích và rủi ro.** Có thể dễ theo dõi hơn. Nguy cơ ghép sai đường, lặp nguồn và bỏ cảnh báo.
- **Kiểm thử và nghiệm thu.** Hai đường có tiền tố chung, hai hướng khác nhau, nguồn mâu thuẫn, thiếu thời gian, tiếp lời, cắt do ngân sách. Bảo toàn thứ tự từng đường, claim, nguồn, marker, giới hạn và cảnh báo. Thiếu căn cứ thì quay về mẫu cũ. Chỉ kết luận dễ đọc hơn nếu có đánh giá độc lập.
- **Hoàn tác.** Tắt biến thể trình bày và dùng nguyên bộ dựng câu cũ.

## Điều kiện dừng sau một triển khai được duyệt sau này

Chỉ nghiệm thu C1–C3 khi các ca dương và âm tương ứng đạt, không mất bảo vệ truy vấn, không tăng lời gọi, không đổi hợp đồng ra và không làm sai các ca tương thích đã liệt kê. Kiểm trực tiếp dữ liệu có nghĩa cùng điều kiện dừng, không lấy việc trùng bốn trường plan làm tiêu chí duy nhất. Không tự động chạy benchmark, đánh giá holdout hay thực hiện O1–O4. Mọi thay đổi phép đo SD036 cần được xử lý riêng có phiên bản, giữ nguyên kết quả lịch sử.
