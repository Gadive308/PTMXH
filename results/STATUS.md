# Trạng thái thực nghiệm

Sinh từ dữ liệu lúc `2026-11-10T22:26:34.638425+00:00`. Tất cả cạnh mang trạng thái chấp nhận theo luật, chưa được kiểm chứng độc lập.

| Chỉ tiêu | Thực tế | Trạng thái |
|---|---:|---|
| Ít nhất 2.000 nút lõi duy nhất | 1305 | Chưa đạt |
| Ít nhất 5.000 cạnh sau gộp | 1224 | Chưa đạt |
| Ít nhất 10 loại có dữ liệu thực tế | 15 | Đã đạt về số loại |
| Precision >90% | Không có nhãn độc lập | Chưa được kiểm chứng |
| Mẫu đánh giá 400–500 cạnh | 450 cạnh | Đã chuẩn bị |
| Neo4j và nhập lặp | 1305 nút, 1224 cạnh, 15 loại | Hai lần nhập khớp dữ liệu xuất |

## Phạm vi đã chạy

- 8809 trang đã tải: {'en': 3533, 'vi': 5276}.
- 5573 thực thể định kiểu trước khi lọc cạnh; 318 phép hợp nhất qua liên kết ngôn ngữ.
- Nút được tính: {'Person': 500, 'Organization': 805}; chỉ nút gắn cạnh được chấp nhận.
- 2772 đề xuất quan sát; 1164 quan sát chờ kiểm tra; 2681 bản ghi bằng chứng.
- 290 cạnh có bằng chứng văn xuôi, 180 bằng chứng bảng, 307 bằng chứng danh sách; các nhóm có thể giao nhau.
- 874 nút được nêu tên trong nguồn mà không cần bài riêng; 23 hợp nhất định danh bổ sung, 22 cạnh cách ly do tên chưa rõ.
- Tập phát triển 623 cạnh, phần đánh giá 601 cạnh.

## Khảo sát và mở rộng

Tái chạy 100 trang nguồn khảo sát cố định bằng bộ luật và từ điển đích cuối cùng thu được 199 nút và 186 cạnh (12 loại). Các bài bổ trợ dùng để định danh không được giả thành nguồn quan hệ trong thống kê này. Thống kê lúc khảo sát ban đầu, trước mở rộng và sửa luật, nằm trong pilot_metrics.json; hai mốc không phải so sánh có kiểm soát chỉ thay kích thước mẫu.

- Trong 8809 trang đầu vào, 423 trang trực tiếp cung cấp bằng chứng cho ít nhất một cạnh được giữ sau chuẩn hóa. Các trang còn lại vẫn có thể hỗ trợ khám phá và định danh.
- Audit kiểm tra hàm băm của 8809 phiên bản. Hai lần nhập Neo4j cho cùng số lượng, loại và đầu mút đã đối chiếu với dữ liệu xuất.
- Đã trích xuất lại trên cùng máy với cùng phiên bản Wikipedia và seed băm Python khác. Hai lần chạy khớp nội dung nút, cạnh, bằng chứng, ứng viên và khảo sát từng trang. Xem `replay_verification.json`.
- en: 645 tiêu đề trong manifest; 167 thể loại đã duyệt; độ sâu 5; hàng đợi còn 0.
- vi: 2044 tiêu đề trong manifest; 258 thể loại đã duyệt; độ sâu 5; hàng đợi còn 0.
- 100 trang thô ban đầu có phân bố loại {'Organization': 40, 'None': 31, 'Person': 29}; không coi trang loại None là thực thể. Khảo sát cấu trúc ghi 40 bảng, 568 dấu phân cách dòng bảng; phần lớn dòng không thể coi là quan hệ kinh doanh.
- 94 trang nguồn được ghi nhận kiểm tra phát triển bổ sung sau QA cấu trúc; nguồn và các bài cùng thực thể bị loại khỏi holdout. Mẫu còn lại không phải benchmark mù độc lập.

Kiểm thử kỹ thuật: 114 test, 0 failures, 0 errors. Đây không phải Precision của dữ liệu.

Kết quả chứng minh chiến lược và bộ luật hiện tại chưa đạt quy mô yêu cầu; không chứng minh Wikipedia không thể chứa đủ dữ liệu. Không ngoại suy tuyến tính từ trung bình mỗi bài. Những giới hạn quan sát được: nhiều tên không có liên kết/bài riêng, bài trùng vi/en, thông tin chức vụ không ghi rõ đích, và các sự kiện hiếm thiếu năm hoặc chủ thể. Có thể tiếp tục bằng khám phá danh sách chuyên ngành, giải quyết hàng chờ và mở rộng đồng tham chiếu có kiểm duyệt; không được nới luật chỉ để đạt số lượng.

## Phân tích thực chạy

- Thành phần liên thông: 222; cộng đồng Louvain: 224.
- Đồ thị vô hướng đơn: 1104 cặp kề; đây là phép chiếu phân tích, không tăng số cạnh dữ liệu.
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
