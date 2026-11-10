# Trạng thái thực nghiệm

Sinh từ dữ liệu lúc `2026-11-10T09:55:16.715340+00:00`. Tất cả cạnh mang trạng thái chấp nhận theo luật, chưa được kiểm chứng độc lập.

| Chỉ tiêu | Thực tế | Trạng thái |
|---|---:|---|
| Ít nhất 2.000 nút lõi duy nhất | 1058 | Chưa đạt |
| Ít nhất 5.000 cạnh sau gộp | 966 | Chưa đạt |
| Ít nhất 10 loại có dữ liệu thực tế | 11 | Đã đạt về số loại |
| Precision >90% | Không có nhãn độc lập | Chưa được kiểm chứng |
| Mẫu đánh giá 400–500 cạnh | 425 cạnh | Đã chuẩn bị |
| Neo4j và nhập lặp | {'nodes': 1058, 'edges': 966, 'types': {'FOUNDED': 162, 'CHAIRPERSON_OF': 145, 'CEO_OF': 152, 'OWNS': 67, 'SUBSIDIARY_OF': 418, 'DIVESTED': 1, 'ACQUIRED_STAKE_IN': 2, 'BOARD_MEMBER_OF': 12, 'ACQUIRED': 1, 'MERGED_INTO': 1, 'PRESIDENT_OF': 5}} | Đã chạy, khớp và không tăng trùng |

## Phạm vi đã chạy

- 3296 trang đã tải: {'en': 1256, 'vi': 2040}.
- 1834 thực thể định kiểu trước khi lọc cạnh; 194 phép hợp nhất qua liên kết ngôn ngữ.
- Nút được tính: {'Person': 347, 'Organization': 711}; chỉ nút gắn cạnh được chấp nhận.
- 1393 đề xuất quan sát; 116 quan sát chờ kiểm tra; 1255 bản ghi bằng chứng.
- 156 cạnh có bằng chứng văn xuôi, 181 bằng chứng bảng, 208 bằng chứng danh sách; các nhóm có thể giao nhau.
- 724 nút được nêu tên trong nguồn mà không cần bài riêng; 7 hợp nhất định danh bổ sung, 16 cạnh cách ly do tên chưa rõ.
- Tập phát triển 541 cạnh, phần đánh giá 425 cạnh.

## Khảo sát và mở rộng

Tái chạy 100 trang nguồn khảo sát cố định bằng bộ luật và từ điển đích cuối cùng thu được 185 nút và 172 cạnh (10 loại). Các bài bổ trợ dùng để định danh không được giả thành nguồn quan hệ trong thống kê này. Thống kê lúc khảo sát ban đầu, trước mở rộng và sửa luật, nằm trong pilot_metrics.json; hai mốc không phải so sánh có kiểm soát chỉ thay kích thước mẫu.

- en: 444 tiêu đề trong manifest; 138 thể loại đã duyệt; độ sâu 3; hàng đợi còn 0.
- vi: 911 tiêu đề trong manifest; 138 thể loại đã duyệt; độ sâu 3; hàng đợi còn 0.
- 100 trang thô ban đầu có phân bố loại {'Organization': 40, 'None': 31, 'Person': 29}; không coi trang loại None là thực thể. Khảo sát cấu trúc ghi 40 bảng, 568 dấu phân cách dòng bảng; phần lớn dòng không thể coi là quan hệ kinh doanh.
- 69 trang nguồn được ghi nhận kiểm tra phát triển bổ sung sau QA cấu trúc; nguồn và các bài cùng thực thể bị loại khỏi holdout. Mẫu còn lại không phải benchmark mù độc lập.

Kiểm thử kỹ thuật: 76 test, 0 failures, 0 errors. Đây không phải Precision của dữ liệu.

Kết quả chứng minh chiến lược và bộ luật hiện tại chưa đạt quy mô yêu cầu; không chứng minh Wikipedia không thể chứa đủ dữ liệu. Không ngoại suy tuyến tính từ trung bình mỗi bài. Những giới hạn quan sát được: nhiều tên không có liên kết/bài riêng, bài trùng vi/en, thông tin chức vụ không ghi rõ đích, và các sự kiện hiếm thiếu năm hoặc chủ thể. Có thể tiếp tục bằng khám phá danh sách chuyên ngành, giải quyết hàng chờ và mở rộng đồng tham chiếu có kiểm duyệt; không được nới luật chỉ để đạt số lượng.

## Phân tích thực chạy

- Thành phần liên thông: 187; cộng đồng Louvain: 188.
- Đồ thị vô hướng đơn: 889 cặp kề; đây là phép chiếu phân tích, không tăng số cạnh dữ liệu.
- Degree và đường đi: Cypher; thành phần, Louvain, PageRank: NetworkX sau khi đọc ngược Neo4j.
- Toàn bộ là mạng tích lũy lịch sử; không coi là ảnh chụp hiện tại. Chi tiết cách chiếu và hướng cạnh trong `network_analysis.json`.

## Đối chiếu bàn giao

| Yêu cầu | Trạng thái / bằng chứng |
|---|---|
| Chỉ Wikipedia vi/en, giữ nguồn gốc | Đã thực hiện; raw/cache, revision URL và SHA256; audit kiểm hostname |
| Cache, retry, rate limit, chạy tiếp | Đã chạy; cache API và chờ HTTP 429 |
| Làm sạch, tách câu, NER, chuẩn hóa, quan hệ | Đã chạy bằng luật; chưa có đồng tham chiếu tổng quát |
| Infobox + văn bản + bảng | Đã trích cả ba; bảng đọc tiêu đề cột và ô gộp, trường hợp chưa rõ vào hàng chờ |
| Hợp nhất vi/en, tên cũ, viết tắt, đồng danh | Có liên kết ngôn ngữ/chuyển hướng/alias duy nhất; chưa kiểm chứng hết lỗi hợp nhất |
| Phủ định, dự kiến, cổ phần, sáp nhập, từ nhiệm, vai trò | Có luật bảo thủ và kiểm thử hồi quy; không khẳng định bao phủ mọi cách viết |
| Tách ứng viên và cạnh chấp nhận | Hai đầu ra riêng, cạnh chấp nhận có trạng thái chưa chấm |
| Định nghĩa ít nhất 10 kiểu từ dữ liệu | Xem RELATIONS.md: kiểu có schema khác kiểu có quan sát; chỉ đạt khi có ≥10 kiểu quan sát |
| Kiểm duyệt, Precision và CI | HTML/CSV + Wilson đã có; chưa có nhãn người kiểm tra |
| Neo4j, truy vấn, kết quả và hình | Xem neo4j_verification.json, network_analysis.json và figures/ |
| Cài đặt, cấu hình mẫu, mã sẵn sàng GitHub | README, .env.example, requirements.lock.txt, script đóng gói; chưa push từ xa |
| Không viết báo cáo học thuật | Chỉ tài liệu kỹ thuật và kết quả thực nghiệm |

Không tuyên bố hoàn thành đồ án khi các chỉ tiêu quy mô và Precision còn thiếu.
