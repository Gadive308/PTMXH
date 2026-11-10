# Kiểm tra sơ bộ trong phát triển

Đây là ghi chú tự kiểm tra có chủ đích trên tập 100 bài phát triển, **không phải**
đánh giá độc lập và không dùng để công bố Precision.

Các lỗi phát hiện và sửa trước khi xuất mẫu đánh giá:

1. Trường `parent` của Vietnam Airlines liệt kê nhiều cổ đông, gồm tỷ lệ thiểu số.
   Luật ban đầu có thể hiểu sai thành nhiều công ty mẹ. Đã đưa parent có nhiều
   mục/tỷ lệ ≤50% vào hàng chờ, không tính cạnh công ty con.
2. Trường người chủ chốt có thể nêu CEO của một công ty khác (ví dụ chức danh
   TNI King Coffee trong bài Trung Nguyên). Đã yêu cầu ngữ cảnh chức danh được
   phân giải; phần tên doanh nghiệp dư trong ô được đưa vào hàng chờ.
3. Sở hữu qua trung gian (`via`) không cho phép gán cùng một tỷ lệ cho cả công ty
   mẹ và công ty trung gian. Đã chuyển sang hàng chờ.
4. Template danh sách không được biến bằng chứng hiển thị thành chuỗi rỗng;
   đã giải các template danh sách phổ biến trước khi làm sạch.
5. Ngân hàng trung ương không được đếm như doanh nghiệp thương mại.
6. Tên người không liên kết bị chặn nếu trong tập trang có cùng tên gốc với
   nhiều định danh; liên kết Wikipedia tường minh vẫn xác định đúng trang.
7. `Hàng không` không phải phủ định tiếng Việt. Luật phủ định đã có kiểm thử
   riêng để không loại chỉ vì tên ngành/tổ chức này.
8. Mua cổ phần, mua tài sản/bộ phận, mua lại công ty, sáp nhập, bổ nhiệm và từ
   nhiệm có mẫu tách riêng. Không suy quan hệ trạng thái từ sự kiện giao dịch.
9. Một người được nói là anh/em của một lãnh đạo không được nhận chức danh của
   người thân khi tên người thân chưa được NER phân giải. Mệnh đề chức danh có
   phần tên/ngữ cảnh dư được chuyển sang hàng chờ; áp dụng cả trường known_for
   trong Infobox người, không chỉ key_people của doanh nghiệp.
10. Năm trong mệnh đề ngày thành lập hoặc năm sinh của đích không tự trở thành
    năm giao dịch. Ngày sự kiện phải gắn với tiền tố thời gian của câu hoặc phần
    thời gian ngay sau đích. Vai trò của một người thứ ba cũng không được gán
    cho người được bổ nhiệm chỉ vì nằm ở cuối câu.
11. Kiểm tra đường đi sau nhập phát hiện các bài khái niệm Công ty/Công ty con/
    Công ty cổ phần bị nhận nhầm là cá thể doanh nghiệp, và Victor Larue chuyển
    hướng sang bài diễn viên Wayne Péré. Đã loại khái niệm/cơ quan chính phủ,
    siết phân loại và yêu cầu tên chuyển hướng được xác nhận trong phần định danh
    của bài đích. Các trang nguồn bị kiểm tra đã được lưu và loại khỏi holdout
    trong `data/manifests/development-additions.json` trước khi sửa luật.
12. Điều kiện quốc gia được xét theo từng thể loại để không nối nhầm chữ company
    ở một thể loại với Vietnam ở thể loại khác. Vai trò trái với năm mất trong
    Infobox người được đưa vào hàng chờ kiểm tra đồng danh.

Câu được xem trong phát triển nằm ở `results/development_sentences.json`.
Các fixture trong `tests/` là giả lập cho kiểm thử kỹ thuật; không nhập vào dữ
liệu nghiên cứu. Kết quả kiểm thử cuối được ghi trong `results/tests.xml`.
