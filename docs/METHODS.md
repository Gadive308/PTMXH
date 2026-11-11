# Quy ước kỹ thuật và giới hạn

## Phạm vi thực thể

Chỉ `Person` và `Organization` có ít nhất một cạnh được luật chấp nhận được tính.
Organization dựa trên Infobox công ty/hãng hàng không hoặc thể loại doanh nghiệp;
ngân hàng trung ương bị loại. Người có bài riêng được định kiểu từ Infobox/thể loại.
Tên chưa có bài riêng chỉ được tạo trong một vị trí quan hệ có kiểu rõ: người
giữ chức vụ, người sáng lập hoặc tên công ty con/đối tác được nêu trực tiếp.
Các nút này giữ `mentions`, vị trí trường/câu, phiên bản nguồn và cơ sở định kiểu;
không được tạo chỉ từ việc viết hoa hoặc đồng xuất hiện.
Một quan hệ phải có ít nhất một đầu thuộc phạm vi Việt Nam, xác định từ thể loại
Wikipedia hoặc trường trụ sở. Từng thể loại được xét riêng, không ghép tên nhiều
thể loại thành một điều kiện quốc gia. Trường quốc tịch của người hoặc câu định
nghĩa đầu bài ghi rõ người/doanh nghiệp Việt Nam cũng được dùng; việc chỉ nhắc
một đối tác Việt Nam ở câu sau không biến công ty nước ngoài thành công ty Việt Nam.
Người có quốc tịch Việt Nam vẫn phải có quan hệ doanh nghiệp hợp lệ mới được tính
vào mạng; chức vụ chính quyền, hội đoàn, địa phương và đơn vị quân sự không đủ.
Đối tác nước ngoài trực tiếp được giữ ở đầu kia;
không mở rộng mạng toàn cầu của đối tác. Trang địa danh, ngành, sản phẩm, trường
học, trang định hướng và bài danh sách không được thêm để tăng số nút.

Bộ phân loại dựa trên luật có thể bỏ sót bài không có Infobox/thể loại phù hợp.
Kết quả không phải toàn bộ mạng doanh nghiệp Việt Nam. Số trang đã tải bao gồm
trang phụ trợ dùng để loại trừ đích sai loại, khác với số thực thể được tính.

## NLP và định danh

1. API Wikipedia lấy wikitext gốc, mã trang, phiên bản, liên kết ngôn ngữ và thể loại.
2. Loại thẻ ref/comment; không truy cập URL bên trong. Bỏ template ngoài văn xuôi,
   tách câu bằng dấu câu/dòng; giữ nguyên trích đoạn wikitext làm bằng chứng.
3. NER dựa trên liên kết bài, từ điển alias duy nhất và tên trong vị trí quan hệ
   có kiểu. Không dùng LLM hoặc kiến thức mô hình để điền tên không có nguồn.
4. Chuẩn hóa Unicode NFC, khoảng trắng và dấu gạch dưới. Chỉ hợp nhất khác ngôn ngữ
   bằng liên kết vi↔en của Wikipedia có cùng kiểu; chỉ nhận chuyển hướng khi tên
   cũng được xác nhận trong Infobox tên hoặc phần tên in đậm trước định nghĩa
   mở đầu. Chuyển hướng từ nhân vật hư cấu/sản phẩm sang diễn viên/công ty không
   mặc nhiên chứng minh đồng nhất thực thể.
   Tên pháp nhân chuẩn hóa cách viết tắt hình thức pháp lý, nhưng giữ khác biệt
   cổ phần/TNHH. Hai bài riêng không gộp chỉ vì tên gần giống. Người không có bài
   riêng được định danh theo ngữ cảnh; tên trùng chỉ gộp khi có cùng doanh nghiệp
   làm bằng chứng bổ sung. Một tên ASCII không dấu chỉ gộp với một tên có dấu
   duy nhất khi có cùng doanh nghiệp; không gộp hai tên tiếng Việt khác dấu.
   Đồng danh chưa đủ căn cứ bị cách ly khỏi tập tính số lượng. Tên cũ chỉ được
   nhận khi có bằng chứng alias rõ, gồm trường `former_names`/`tên cũ` và
   `alias_evidence` lưu phiên bản chứng minh; không suy đổi tên từ quan hệ tiền thân.
   Liên kết đến người được phân giải theo tiêu đề đích đã thu thập trong đúng
   ngôn ngữ, kể cả khi văn bản hiển thị là một bí danh. Nếu đích chỉ trùng bí
   danh phụ của bài khác (ví dụ tên thật của một nghệ sĩ), ô chức vụ giữ tên
   theo ngữ cảnh nguồn và ghi `identity_cautions` khi phát hiện đồng danh.
5. Infobox dùng trường rõ nghĩa; văn bản dùng vị trí của hai thực thể và mẫu cú pháp
   quan hệ cục bộ. Chỉ đồng xuất hiện không tạo cạnh. Bảng được đọc theo tiêu đề
   cột, dòng, ô gộp và mục chứa bảng; công ty con trong ô thuộc công ty của dòng.
   Nhãn “thành viên/liên kết” không tự chứng minh quyền kiểm soát công ty con.
   Công ty được nêu rõ là thành viên của tập đoàn Việt Nam có thể xác lập phạm vi
   mạng cho các quan hệ thực được nêu ở cùng dòng; không tạo cạnh công ty con chỉ
   để xác lập phạm vi này.
   Danh sách lãnh đạo chỉ dùng mục/chức danh rõ. Các bảng thiếu ngữ cảnh đủ chắc
   vẫn bị bỏ qua hoặc đưa vào hàng chờ.
6. Lưu năm, biểu thức ngày, tỷ lệ và chức vụ trong từng quan sát bằng chứng. Các
   mốc được nhắc đến không tự động được coi là ngày bắt đầu/kết thúc nhiệm kỳ.

Đây là NLP dựa trên luật, không phải mô hình NER/dependency đã huấn luyện. Luật bảo
thủ giảm độ bao phủ: tên chưa phân giải, đại từ và đồng tham chiếu phức tạp,
câu dài, nhiều mệnh đề, sự kiện thiếu năm và hướng sáp nhập không rõ thường bị bỏ
qua. Các câu không khớp luật không trở thành cạnh ứng viên có nhãn; hàng chờ hiện
tại chỉ bao gồm các đề xuất mà luật đã nhận diện được nhưng chưa đủ điều kiện.
`page_survey.jsonl` lưu số câu có dấu hiệu quan hệ để thấy khoảng trống bao phủ.
Đồng tham chiếu hiện chỉ dùng đại từ đầu câu với tiền ngữ duy nhất cùng kiểu,
chủ thể bài trong danh sách công tác có ngày, hoặc công ty của bài trong mục
lãnh đạo rõ. Câu phối hợp có thể giữ cùng người qua hai chức vụ nếu phần nối
không chứa người mới. Đây không phải bộ phân giải đồng tham chiếu tổng quát.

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
nhiệm, người, vai trò và năm. Câu bị động “được bổ nhiệm làm ... của công ty” có
thể cung cấp chức vụ, nhưng không chứng minh công ty đó là bên ra quyết định.
Cùng một phát biểu bổ nhiệm đã được nhận thành sự kiện không đồng thời được
đếm thêm thành trạng thái giữ chức; trạng thái chỉ còn được tính khi có phát biểu
độc lập hỗ trợ. Những quan sát trùng ý này được giữ trong hàng chờ với lý do rõ.
ACQUIRED_STAKE_IN chỉ là giao dịch mua cổ phần, không tự sinh OWNS hoặc ACQUIRED.
Không tạo cạnh đảo chiều để tăng số lượng. Thuộc tính tỷ lệ không được gán nếu
không xác định duy nhất; cổ đông thiểu số trong trường parent không được coi là
công ty mẹ. Từ nhiệm không chuyển thành miễn nhiệm. Giám đốc không chuyển thành
tổng giám đốc. Phó chủ tịch/phó tổng giám đốc có loại riêng; CFO/COO cũng giữ
chức danh riêng khi nguồn nêu rõ. Không suy thành viên HĐQT từ chức chủ tịch.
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

## Chạy lại cùng đầu vào

`data/processed/input_snapshot.json` ghi từng page ID, revision ID và SHA256.
`data/raw_revisions/` giữ đúng bản gốc đó. `finalize_dataset.py --snapshot ...`
đọc tập cố định này thay vì toàn bộ bài mới tải. `results/extraction_run.json`
ghi hash mã nguồn và kiểm tra mã không đổi trong lúc chạy. Hai máy phải dùng
cùng gói mã, manifest phát triển và snapshot để so sánh khả năng tái tạo; chạy
collector mới với giới hạn khác không bảo đảm cùng số trang hoặc số cạnh.

## Phân tích mạng

Các bảng đối chiếu tách mạng sáng lập, lãnh đạo, sở hữu, công ty con và giao
dịch khỏi thành viên tập đoàn và niêm yết. Số nút trong các nhóm có thể giao
nhau. Mỗi lần nhắc cùng một quan hệ chỉ thêm bằng chứng.

Phiên bản cũ của một bài doanh nghiệp dùng cùng mã trang trong bộ định danh.
Manifest giữ riêng danh sách phiên bản quan sát và phiên bản dùng để định
danh. Mỗi bằng chứng lưu `revision_id` cùng `as_of_revision_timestamp` đối
với quan sát lưu trữ. Chức vụ ghi ở bản cũ là chức vụ được bài ghi nhận vào
thời điểm đó. Ngày của phiên bản không tự trở thành ngày bổ nhiệm hoặc miễn
nhiệm. Audit đối chiếu cả mã trang và mã phiên bản cho tên và quan hệ.

Phép thử mô hình Qwen chạy cục bộ dùng 24 câu trong tập phát triển, lưu cấu
hình, prompt, đầu ra thô và đoạn nguồn tại `results/coverage_trial/local_model_probe.json`.
Trợ lý rà soát 20 đề xuất khớp tên và đoạn trích, thấy 2 bộ ba được câu nguồn
hỗ trợ. Toàn bộ đề xuất của phép thử nằm ngoài dữ liệu chấp nhận.

`analysis.py` đọc ngược từ Neo4j đã nhập. Degree Cypher đếm các cạnh đã chấp nhận;
thành phần, cộng đồng Louvain và đường đi dùng đồ thị vô hướng gộp quan hệ song
song thành một kề. PageRank dùng đồ thị đơn có hướng theo schema: các quan hệ
song song cùng chiều cũng gộp thành một kề, mỗi kề có trọng số 1. Các hướng quan hệ
khác nhau có ý nghĩa khác nhau nên không diễn giải PageRank thành quyền lực
kinh tế. Toàn bộ là mạng tích lũy lịch sử, không khẳng định đồng thời tồn tại.
Không có cạnh suy diễn nào được ghi ngược hoặc tính vào các chỉ tiêu gốc.

Bản hình bàn giao dùng seed NetworkX `20261110`. Lệnh xuất hình đã đặt
`$env:PYTHONHASHSEED = '214'` trong PowerShell trước khi chạy
`python -m vnbizgraph.analysis` để cố định thứ tự nút khi bố trí nhãn. Các tọa
độ trong hình chỉ phục vụ hiển thị.

## Tài liệu triển khai chính thức

- https://www.mediawiki.org/wiki/API:Revisions
- https://www.mediawiki.org/wiki/API:Categorymembers
- https://www.mediawiki.org/wiki/API:Langlinks
- https://neo4j.com/docs/operations-manual/current/installation/windows/
- https://neo4j.com/docs/python-manual/current/
- https://networkx.org/documentation/stable/reference/algorithms/community.html

Các website này chỉ cung cấp tài liệu phần mềm, không cung cấp dữ kiện đồ án.
