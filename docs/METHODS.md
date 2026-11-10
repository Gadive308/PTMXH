# Quy ước kỹ thuật và giới hạn

## Phạm vi thực thể

Chỉ `Person` và `Organization` có ít nhất một cạnh được luật chấp nhận được tính.
Organization dựa trên Infobox công ty/hãng hàng không hoặc thể loại doanh nghiệp;
ngân hàng trung ương bị loại. Person phải có Infobox người hoặc thể loại doanh nhân.
Một quan hệ phải có ít nhất một đầu thuộc phạm vi Việt Nam, xác định từ thể loại
Wikipedia hoặc trường trụ sở. Từng thể loại được xét riêng, không ghép tên nhiều
thể loại thành một điều kiện quốc gia. Đối tác nước ngoài trực tiếp được giữ ở đầu kia;
không mở rộng mạng toàn cầu của đối tác. Trang địa danh, ngành, sản phẩm, trường
học, trang định hướng và bài danh sách không được thêm để tăng số nút.

Bộ phân loại dựa trên luật có thể bỏ sót bài không có Infobox/thể loại phù hợp.
Kết quả không phải toàn bộ mạng doanh nghiệp Việt Nam. Số trang đã tải bao gồm
trang phụ trợ dùng để loại trừ đích sai loại, khác với số thực thể được tính.

## NLP và định danh

1. API Wikipedia lấy wikitext gốc, mã trang, phiên bản, liên kết ngôn ngữ và thể loại.
2. Loại thẻ ref/comment; không truy cập URL bên trong. Bỏ template ngoài văn xuôi,
   tách câu bằng dấu câu/dòng; giữ nguyên trích đoạn wikitext làm bằng chứng.
3. NER dựa trên liên kết bài và từ điển tên/alias duy nhất. Kiểu người/tổ chức từ
   trang đích; không dùng LLM hoặc kiến thức mô hình để điền tên không có nguồn.
4. Chuẩn hóa Unicode NFC, khoảng trắng và dấu gạch dưới. Chỉ hợp nhất khác ngôn ngữ
   bằng liên kết vi↔en của Wikipedia có cùng kiểu; chỉ nhận chuyển hướng khi tên
   cũng được xác nhận trong Infobox tên hoặc phần tên in đậm trước định nghĩa
   mở đầu. Chuyển hướng từ nhân vật hư cấu/sản phẩm sang diễn viên/công ty không
   mặc nhiên chứng minh đồng nhất thực thể.
   Không bỏ dấu tiếng Việt và không hợp nhất chỉ vì tên giống nhau.
5. Infobox dùng trường rõ nghĩa; văn bản dùng vị trí của hai thực thể và mẫu cú pháp
   quan hệ cục bộ. Chỉ đồng xuất hiện không tạo cạnh. Bảng có vai trò được đưa vào
   hàng chờ vì ngữ cảnh tiêu đề cột/chủ thể bảng chưa đủ chắc chắn để tự chấp nhận.
6. Lưu năm, biểu thức ngày, tỷ lệ và chức vụ trong từng quan sát bằng chứng. Các
   mốc được nhắc đến không tự động được coi là ngày bắt đầu/kết thúc nhiệm kỳ.

Đây là NLP dựa trên luật, không phải mô hình NER/dependency đã huấn luyện. Luật bảo
thủ giảm độ bao phủ: tên không liên kết/chưa phân giải, đại từ, đồng tham chiếu,
câu dài, nhiều mệnh đề, sự kiện thiếu năm và hướng sáp nhập không rõ thường bị bỏ
qua. Các câu không khớp luật không trở thành cạnh ứng viên có nhãn; hàng chờ hiện
tại chỉ bao gồm các đề xuất mà luật đã nhận diện được nhưng chưa đủ điều kiện.
`page_survey.jsonl` lưu số câu có dấu hiệu quan hệ để thấy khoảng trống bao phủ.

## Thời gian, kiểu và cách đếm

Danh mục máy đọc: `data/processed/schema.json`. Bảng định nghĩa và số quan sát thực
tế được sinh trong `results/RELATIONS.md`; không coi kiểu chỉ có mã nguồn là kiểu
đã quan sát. Mỗi loại quy định kiểu hai đầu và chiều. Điều kiện chung: hai đích
được phân giải duy nhất, có bằng chứng trực tiếp, trong phạm vi, không phủ định
hoặc dự kiến. Tất cả cạnh vẫn mang trạng thái `accepted_rule_unreviewed`.

Quan hệ trạng thái/sáng lập gộp theo `(nguồn, loại, đích)`, giữ nhiều bằng chứng
và quan sát thời gian. Sự kiện gộp theo bộ trên cộng năm được nêu rõ; không phân
biệt hai sự kiện trong cùng năm nếu thiếu bằng chứng đủ chính xác, nên có thể
đếm thiếu. Các bằng chứng xung đột về thời gian cùng được giữ; không tự quyết
quan hệ nào còn hiệu lực. `current_as_reported` chỉ có nghĩa nguồn nói hiện tại
tại phiên bản đó. `historical` là nguồn nói quá khứ; phần còn lại là
`unspecified_at_revision`, không tự coi là đang có hiệu lực.

Giữ chức vụ khác sự kiện bổ nhiệm. Chỉ tạo APPOINTED khi có câu nêu tổ chức bổ
nhiệm, người, vai trò và năm. Không suy thêm cạnh giữ chức vụ từ sự kiện này.
ACQUIRED_STAKE_IN chỉ là giao dịch mua cổ phần, không tự sinh OWNS hoặc ACQUIRED.
Không tạo cạnh đảo chiều để tăng số lượng. Thuộc tính tỷ lệ không được gán nếu
không xác định duy nhất; cổ đông thiểu số trong trường parent không được coi là
công ty mẹ. Từ nhiệm không chuyển thành miễn nhiệm. Giám đốc không chuyển thành
tổng giám đốc. Phó chủ tịch/phó tổng giám đốc bị loại khỏi các vai trò chính.
Chức vụ có năm sau năm mất, hoặc chức vụ không có mốc lịch sử rõ của một người
đã mất, được đưa vào hàng chờ để kiểm tra đồng danh/niên đại. Năm mất chỉ được
lấy từ Infobox của bài người, không dùng trí nhớ mô hình.

## Phát triển và đánh giá

100 trang trong `pilot-pages.json` là tập phát triển cố định. Mọi trang có cùng
thực thể chuẩn hóa với trang phát triển, kể cả bài ngôn ngữ kia, cũng thuộc phát
triển. Các trang bị kiểm tra thêm sau khi phát hiện lỗi cấu trúc trên đồ thị được
ghi trong `development-additions.json` và cũng chuyển sang phát triển trước khi
đọc bằng chứng/sửa luật. Cạnh có bất kỳ bằng chứng phát triển nào không được lấy
vào mẫu đánh giá. Đây là holdout còn lại sau phát triển, không phải một benchmark
mù độc lập do bên thứ ba quản lý.
Việc kiểm tra câu và lỗi trong `development_sentences.json` chỉ là kiểm tra
phát triển có chủ đích, không phải mẫu Precision.

Sau khi cố định luật, lấy ngẫu nhiên tối đa 450 cạnh từ phần đánh giá, seed
20261110. Nếu quần thể ít hơn 450, xuất toàn bộ và công khai không đủ mẫu yêu cầu.
Mẫu bổ sung quan hệ hiếm tách `rare_supplement`, không cộng vào Precision chung.
Đúng yêu cầu cả nguồn/loại/đích/chiều và mọi thuộc tính được xuất khớp Wikipedia.
Người kiểm tra cần xem cả ngữ cảnh phiên bản; có ô nhãn sửa và lý do.

Không có nhãn người kiểm tra thì Precision là null. Không lấy điểm tin cậy, số
test pass hoặc kiểm tra tính toàn vẹn thay Precision. Khi nạp nhãn, báo Precision
và khoảng Wilson 95%; mẫu chưa chấm hết phải ghi rõ nguy cơ thiên lệch. Chỉ nhập
tên người chấm không tự chứng minh họ độc lập với nhóm phát triển.

## Phân tích mạng

`analysis.py` đọc ngược từ Neo4j đã nhập. Degree Cypher đếm các cạnh đã chấp nhận;
thành phần, cộng đồng Louvain và đường đi dùng đồ thị vô hướng gộp quan hệ song
song thành một kề. PageRank dùng đồ thị có hướng theo schema, trọng số 1; hướng
khác nhau có ý nghĩa khác nhau nên không diễn giải PageRank thành quyền lực
kinh tế. Toàn bộ là mạng tích lũy lịch sử, không khẳng định đồng thời tồn tại.
Không có cạnh suy diễn nào được ghi ngược hoặc tính vào các chỉ tiêu gốc.

## Tài liệu triển khai chính thức

- https://www.mediawiki.org/wiki/API:Revisions
- https://www.mediawiki.org/wiki/API:Categorymembers
- https://www.mediawiki.org/wiki/API:Langlinks
- https://neo4j.com/docs/operations-manual/current/installation/windows/
- https://neo4j.com/docs/python-manual/current/
- https://networkx.org/documentation/stable/reference/algorithms/community.html

Các website này chỉ cung cấp tài liệu phần mềm, không cung cấp dữ kiện đồ án.
