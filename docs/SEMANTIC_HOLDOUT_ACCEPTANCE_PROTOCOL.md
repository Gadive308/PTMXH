# Giao thức kiểm định độc lập Question Understanding

**Trạng thái ngày 15/12/2026** · Đề xuất cho bên giữ dữ liệu. Chưa có đề riêng được bàn giao, chưa khóa và chưa chạy holdout. Tài liệu này chỉ chứa thiết kế, không chứa câu hỏi, đáp án, tên thực thể hoặc đường đối chứng.

## 1. Phạm vi và phân công

Dùng [giao thức 1.1](SEMANTIC_BENCHMARK_PROTOCOL.md) và định dạng fixture 1.0. Đánh giá 32 ca riêng, tách hẳn 48 ca phát triển và các phép thử đã công khai. Đơn vị chấm là phiên trả lời câu cuối, bao gồm điều kiện thành công của toàn bộ lượt dẫn nhập.

- Người soạn độc lập có quyền đọc snapshot và tập đã công bố để chống trùng. Không sử dụng đầu ra ứng viên để chọn câu, viết expected hoặc thay câu khó. Không nhờ người đã tinh chỉnh hệ thống soạn, chọn hay duyệt đề.
- Người kiểm chứng thứ hai tự diễn giải từng câu, truy vấn đồ thị chỉ đọc và đối chiếu đoạn nguồn, revision, thời gian, nhãn và hai đầu cạnh. Hai người giải quyết bất đồng trước khi mở kết quả, ký hash của bộ đề và biên bản. Không đủ người hoặc không đủ ca hợp lệ thì giữ trạng thái chưa khóa.
- Bên giữ đề lưu fixture, danh sách loại trừ, truy vấn, đáp án, bản ghi và khóa so sánh ngoài workspace phát triển. Bên triển khai chỉ giao bản mã đóng băng và nhận số liệu tổng hợp. Khi so sánh hai hệ thống, che danh tính A/B với người duyệt. Không chia sẻ prompt riêng, câu mới hoặc log thô với bên tinh chỉnh.

## 2. Ma trận đăng ký trước

Giữ quota và đặc tả vị trí của giao thức 1.1. Chọn chủ thể, phát biểu, nguồn và tổ hợp ràng buộc mới hoàn toàn.

| Nhóm | Số phiên | Nội dung |
|---|---:|---|
| Quan hệ trực tiếp | 4 | Phân biệt chức danh chính, cấp phó và các vị trí có tên gần nhau. |
| Diễn đạt tiếng Việt | 6 | Cách gọi khác của vai trò, mua lại, mua cổ phần, sở hữu, quan hệ cấp công ty và niêm yết. |
| Chiều | 4 | Người tới tổ chức, chiều ngược, hai tổ chức cùng nhãn, quan hệ đối xứng cần duyệt cạnh lưu ngược. |
| Nhiều bước | 6 | Đảo thứ tự loại, lặp loại, chuỗi ba bước, vai trò qua cấp trên và cấp dưới. Ghi đầy đủ bước từ neo. |
| Tổng hợp và xếp hạng | 4 | Đối lập liệt kê với đếm, endpoint phân biệt, hai yêu cầu xếp hạng có scope và metric xác định. |
| Thời gian | 2 | Năm không khớp sự kiện và hiện tại chỉ có dữ kiện quá khứ. Đối chứng có và không có bộ lọc. |
| Hội thoại | 2 | Một tham chiếu duy nhất và một tiền cảnh có nhiều ứng viên. Ghi nguyên văn các lượt và tập binding chấp nhận. |
| Biên | 4 | Hai loại trong taxonomy chưa có pattern, một mơ hồ về vai trò và một ngoài phạm vi. |
| **Tổng** | **32** | Phân tổ chỉ tính một lần mỗi phiên. |

Gắn nhãn phụ chéo nhóm trước khi đo. Đề xuất tối thiểu 4 câu thiếu dấu, 4 câu viết tắt và 4 câu khẩu ngữ, có câu bị động và cách đặt thành phần chỉ thời gian ở vị trí khác nhau. Nhãn có thể giao nhau. Người kiểm chứng phải xác nhận câu đủ rõ hoặc đăng ký rõ hành vi làm rõ. Chỉ dùng cách diễn đạt mới từ ý định độc lập, không viết lại câu phát triển bằng cách đổi tên.

## 3. Chống trùng và đóng băng

1. Chốt snapshot trước khi soạn. Nếu dùng snapshot hiện hành, mã là `e9f449833b83ec83148811f1703c2ec4f0799719d5c87b1099e8f2bd1b38eeb3`. Xác minh hash các tệp processed, schema, số lượng và mã snapshot trong Neo4j. Không dùng lại hash snapshot cũ khi dữ liệu đã đổi. Nếu đổi snapshot sau khóa, dừng và lập phiên bản mới.
2. Loại mọi câu, tiền cảnh và cách diễn đạt tương đương với ca phát triển, nháp, kiểm thử công khai, chẩn đoán đã lộ và ví dụ trong prompt. So cả dạng chuẩn hóa Unicode, không dấu, alias, ID gần trùng, nhóm ý nghĩa, neo + loại quan hệ, đường có thứ tự và đường đảo, thực thể đích, bộ metric/scope/sort/limit. Ưu tiên neo chưa dùng. Các cặp đối lập nội bộ chia sẻ nội dung phải đăng ký cùng nhóm để không coi là các quan sát độc lập khi ước lượng bất định.
3. Dùng kiểm tra `isolation_keys` của evaluator và rà tay bổ sung. Kiểm tra máy không đủ phát hiện cùng ý nghĩa, trùng alias, ca ranking hay hội thoại tương đương. Nếu thiếu ca khả thi do dữ liệu thưa, công bố giới hạn trước khi khóa, không thay bằng bản sao ca phát triển.
4. Ghi riêng từng bước, hướng duyệt, chiều lưu, nhãn đích, thời gian, đơn vị đếm, giới hạn, ID đường, evidence và revision. Count dùng endpoint phân biệt, phân biệt rỗng, thiếu bằng chứng, không hỗ trợ và hỏi lại. Với tổng bậc, ghi rõ có tính cạnh song song, self-loop và phạm vi. Không suy định nghĩa từ nhãn degree. Với hai loại không có pattern, xác minh số cạnh và đăng ký trước các nhánh tương đương theo giao thức 1.1. Không phát sinh một nhánh từ kết quả đã thấy.
5. Lập manifest riêng gồm split holdout, các nhóm, quota, phiên bản, SHA-256 theo byte, nguồn dữ liệu, baseline, tập lặp và số vòng. Đặt holdout_frozen=false khi kiểm tra. Chạy verify bằng evaluator nguyên bản với đường dẫn riêng, đối chiếu cả điều kiện từng ca phi cấu trúc. Hai người duyệt đủ 32/32 trước khi ký, đặt holdout_frozen=true, khóa quyền ghi và công bố hash của fixture, manifest cuối và biên bản. Không đưa tệp riêng vào Git hoặc thư mục chung.

## 4. Đo và phân xử

- Chốt hash từng tệp nguồn, prompt, schema, evaluator và ứng viên trước khi giao cho bên giữ đề. Ghi Git revision, trạng thái thay đổi cục bộ, model digest, server, context, nhiệt độ, retry, giới hạn truy xuất, bộ nhớ, phần cứng và cách làm ấm. Không chỉ dựa vào HEAD. Dùng cùng snapshot, cấu hình và điều kiện tải cho baseline và ứng viên. Đăng ký thứ tự chạy trước, dùng phiên mới cho từng ca và mỗi lần lặp, không giải đại từ thủ công.
- Chạy `python -m scripts.evaluate_semantic_understanding` bằng trình thông dịch `.\.venv\Scripts\python.exe` ở môi trường giữ đề. Truyền rõ `--fixture`, `--manifest`, `--mode verify|once|stability` và `--output` riêng cho từng lượt. Không dùng fixture mặc định. Chỉ chạy once và stability sau khi khóa. Đề xuất chọn trước 7 ca riêng trải đều các năng lực trọng tâm và lặp 3 vòng. Không cộng 21 lượt vào 32. Không chọn kết quả tốt nhất.
- Dùng scorer 1.1 nguyên vẹn và cùng quy tắc khớp đủ tám trường như [báo cáo phát triển](SEMANTIC_V2_MILESTONE.md). Báo đạt, sai, không áp dụng và chưa quan sát theo từng trường, toàn bộ 32 ca và từng nhóm. So cả giao theo ID của các ca quan sát được ở hai bản. Báo riêng mất/được điểm, độ phủ, retrieval, grounded answer, claims, clarification, invalid_plan, JSON, retry, token và độ trễ theo giai đoạn nếu có. Với ít ca, ghi tử số và mẫu số, tránh suy rộng tỷ lệ.
- Đánh dấu lỗi cơ sở dữ liệu, lỗi hạ tầng và lệch oracle riêng. Không xóa ca, đổi expected, giảm tiêu chuẩn hoặc bù điểm. Hai người duyệt mù các câu chưa chấm được, so mệnh đề, hướng và revision. Lưu phán quyết ngoài kết quả máy, kèm lý do, hash và bất đồng. Không tự nâng điểm từ trạng thái chưa quan sát.
- Đăng ký trước tiêu chí quyết định với chủ dự án, gồm cải thiện trên giao, không mất điều kiện thời gian hoặc phạm vi, không thêm khẳng định thiếu căn cứ, không có hồi quy quan trọng chưa giải thích, và chi phí hợp lý. Phân biệt hoàn tất đánh giá với đạt nghiệm thu. Không dùng kết quả để tinh chỉnh. Nếu lộ đề hoặc thay đổi mã dựa trên kết quả, bộ đó không còn độc lập cho phiên bản tiếp theo.
