# Đợt cải thiện độ phủ trong hạn 12 giờ

Hạn bàn giao phần kỹ thuật: **03:02 ngày 11/11/2026, UTC+07**. Không viết báo cáo học thuật.

## So sánh trên cùng corpus

| Mốc | Bài đã lưu | Nút có cạnh | Cạnh sau chuẩn hóa | Loại quan hệ | Cạnh có bằng chứng văn bản |
|---|---:|---:|---:|---:|---:|
| Trước đợt sửa | 3.296 | 136 | 105 | 7 | 6 |
| Chạy lúc 16:55 ngày 10/11 | 3.296 | 1.058 | 966 | 11 | 156 |

Mốc sau có 181 cạnh được hỗ trợ bằng bảng và 208 cạnh được hỗ trợ bằng danh sách có tiêu đề ngữ cảnh. Các nhóm phương pháp có thể giao nhau, không cộng chúng để tính tổng cạnh. Có 724 nút được nêu tên trong nguồn nhưng không cần một bài Wikipedia riêng. Mọi con số trên lấy từ `results/metrics.json` của mốc tương ứng, không phải dự báo.

Đây là các cạnh **được luật chấp nhận và chưa kiểm chứng độc lập**. Số liệu sẽ còn thay đổi khi sửa lỗi, hợp nhất định danh hoặc mở rộng corpus. Số cạnh/ngưỡng không thay thế đánh giá ngữ nghĩa.

## Các nguyên nhân đã tìm được

- Biểu thức xóa chú thích nhận nhầm `<ref .../>` thành thẻ mở và xóa tới `</ref>` tiếp theo. Điều này làm mất câu và tiêu đề, thậm chí gán danh sách giải thưởng vào mục công ty con. Đã ưu tiên nhận thẻ tự đóng, có kiểm thử hồi quy.
- Mẫu Infobox tiếng Việt `Tóm tắt về công ty` và trường `thành viên chủ chốt` chưa được nhận diện. Đã bổ sung cùng biến thể tên trường; phân loại bằng câu giới thiệu cho phép tính từ ngành nghề.
- Bộ cũ chỉ nhận thực thể đã có bài riêng. Bộ mới nhận tên trong ô quan hệ có kiểu rõ ràng, lưu tên nguyên văn, loại thực thể, vị trí và phiên bản nguồn. Tên không được tạo chỉ từ đồng xuất hiện.
- Bảng chưa được căn theo cột. Bộ mới đọc tiêu đề cột, `rowspan`/`colspan`, công ty mẹ của từng dòng và danh sách công ty con trong ô; phân biệt nhóm công ty liên kết và sở hữu gián tiếp.
- Câu văn bị ràng buộc quá chặt vào hai tên liên tiếp. Bộ bổ sung phân tích cụm chức vụ, chủ thể đại từ có tiền ngữ không nhập nhằng, câu thành lập trong lịch sử và sự kiện có mốc năm gắn với vị từ.
- Tên viết tắt công ty ba chữ in hoa như FPT/AVG chưa được khớp khi không có liên kết. Chỉ nhận nếu đó là bí danh có bằng chứng trong bài và không nhập nhằng.

## Định danh và bảo vệ tập đánh giá

Tên người không có bài riêng được giữ kèm ngữ cảnh nguồn. Chỉ hợp nhất khi tên trùng chính xác và có cùng doanh nghiệp liên hệ; các trường hợp cùng tên chưa có căn cứ phân giải được đưa vào hàng chờ. Mốc 16:55 có 7 phép hợp nhất bổ sung và 16 cạnh bị cách ly do định danh chưa rõ. Tên công ty chuẩn hóa cách viết loại hình pháp lý; không bỏ dấu tiếng Việt và không dùng so khớp gần đúng để gộp người.

Các nguồn đọc để sửa luật được ghi vào `data/manifests/development-additions.json`; các cạnh có bằng chứng từ chúng không thuộc tập đánh giá. Bộ kiểm duyệt ở mốc này gồm toàn bộ 425 cạnh còn lại vì tổng thể nhỏ hơn 450. Các nhãn phải do người kiểm tra điền. **Chưa xác nhận Precision độc lập.** Nhãn của một mốc chỉ mô tả mốc đó; không tự áp dụng kết quả cho tổng thể mở rộng sau này.

## Kiểm tra khả thi và bước tiếp theo

Sửa độ phủ đem lại cải thiện rõ rệt trên corpus cố định, nhưng vẫn thiếu 942 nút và 4.034 cạnh so với yêu cầu. Không có căn cứ bảo đảm Wikipedia sẽ cung cấp đủ 5.000 cạnh hợp lệ trong hạn. Không ngoại suy tuyến tính từ số cạnh trung bình trên bài.

Giai đoạn tiếp theo tập trung vào danh sách/cấu trúc tập đoàn và các trang có nội dung lãnh đạo, sở hữu, bổ nhiệm và M&A: mở sâu thể loại, tìm kiếm trực tiếp bằng API Wikipedia vi/en và theo các tên/liên kết còn thiếu. `scripts/target_expand.py` lưu manifest, dùng cache và bỏ qua tiêu đề đã tải hoặc đã thử. Không truy cập liên kết tham khảo, báo chí hay Wikidata.

Bản đầu đã được giữ trong `checkpoints/20261110-1502/`. Các checkpoint sau giữ dữ liệu xử lý, mẫu kiểm duyệt, mã nguồn và số liệu; corpus gốc tiếp tục được lưu theo phiên bản.

## Chấm nhãn của checkpoint cố định

Mở `checkpoints/20261110-1655/data/evaluation/review.html`, nhập người kiểm tra, chấm đúng/sai và tải CSV nhãn. Để chấm đúng mẫu của checkpoint dù dữ liệu hiện hành đã thay đổi:

```powershell
.\.venv\Scripts\python.exe -m vnbizgraph.evaluate --labels path\to\review_labels.csv --sample checkpoints\20261110-1655\data\evaluation\review_sample.csv
```

Kết quả được ghi vào `precision.json` cạnh mẫu cố định; không ghi đè Precision của tập hiện hành. Nhãn sai không được sửa trực tiếp các cột gốc; dùng các cột `corrected_*` để đề xuất sửa.

## Kiểm tra phát triển sau checkpoint

### Đợt thử 160 trang sau bản 1.305 nút

Hai lần chạy cùng 160 nguồn và cùng 8.809 trang phục vụ định danh cho 552 rồi
1.291 nút, 548 rồi 1.326 cạnh. Phần tăng gồm 776 cạnh niêm yết, một cạnh chủ tịch
và một cạnh tổng giám đốc. Khi lọc từ toàn đồ thị cũ theo trang bằng chứng,
chỉ có 544 cạnh của 160 trang, vì bước phân giải đồng danh sử dụng đồ thị đầy đủ.
Mã phiên bản, đầu vào và ví dụ cụ thể nằm trong `results/coverage_trial/`.

Bảng tại phiên bản vi:66053/74368964 ghi mã BBT của Công ty Cổ phần Bông Bạch
Tuyết tại HOSE và BCC của Công ty Cổ phần Xi măng Bỉm Sơn tại HNX. Bộ đọc
kiểm tra doanh nghiệp đứng tên, tiêu đề cột, ký hiệu và bài của sở giao dịch.
Nó loại chứng chỉ quỹ, OTC và UPCoM. Các dòng cùng mã và sở nhưng có tên
pháp nhân chưa thống nhất được giữ ngoài kết quả. Thời điểm niêm yết trong
dòng nguồn chỉ là ghi nhận lịch sử.

Đọc mục công ty thành viên qua danh sách cấp đầu giữ riêng quan hệ thành viên.
Nếu cùng cặp đã có quan hệ công ty con thì bỏ cạnh thành viên yếu hơn.
Danh sách chức vụ lồng nhau dùng nhãn mục cha và ngữ cảnh hội đồng quản trị.
Trên toàn bộ 8.809 trang, các sửa đổi này cùng bộ đọc bảng cho 2.090 nút và
2.064 cạnh, 17 loại. Audit cấu trúc đạt. Tất cả cạnh niêm yết ở mốc này
cùng đến từ một nguồn phát triển, nằm ngoài mẫu holdout dùng để chấm.

Thử tải 80 tên pháp nhân mới theo đúng tiêu đề không thu được bài tiếng Việt.
Năm truy vấn theo quan hệ tìm được 73 bài mới. Ở mốc 8.882 trang, bộ đọc
chức danh kèm tên doanh nghiệp trong cùng ô cho kết quả chung 2.108 nút,
2.086 cạnh. Bảng tài sản chỉ hỗ trợ chức vụ nếu ô chức danh nêu doanh nghiệp.
Việc xuất hiện ở cột nguồn tài sản không tự tạo cạnh sở hữu.

Sau checkpoint, trợ lý kiểm tra 20 cạnh có bằng chứng văn xuôi được chọn ngẫu nhiên trong **tập phát triển** (seed `2026111017`). Có 11 cạnh được đánh dấu đúng sơ bộ và 9 cạnh có ít nhất một lỗi. Đây không phải Precision tổng thể, không phải tập holdout và không phải kiểm chứng độc lập. Chi tiết nằm trong `results/development_text_sample.json` và `results/development_text_sample_review.json`.

Các lỗi gồm tên doanh nghiệp bị kéo dài sang mệnh đề thời gian, bí danh ngắn khớp nhầm đầu tên dài hơn, chủ tịch hội đồng sáng lập bị đồng nhất với chủ tịch HĐQT, thời gian bị lấy từ mệnh đề khác, và thuộc tính của hai người trong một câu ghi đè cùng bản ghi bằng chứng. Các lỗi này đã có sửa mã và kiểm thử hồi quy. Mẫu kiểm duyệt 16:55 vẫn là bản đóng băng trước các sửa này; không dùng nhãn của nó để tuyên bố chất lượng bản mới.

Định danh công ty giữ nguyên sự khác biệt giữa CP và TNHH; chỉ chuẩn hóa cách viết tương đương của cùng loại hình. Việc hợp nhất hai tên khác nhau cần bằng chứng rõ, ví dụ cột tên viết tắt và tên pháp nhân trên cùng dòng bảng.

Các lần chạy mới ghi `data/processed/input_snapshot.json` và giữ đúng từng phiên bản trong `data/raw_revisions`. Vì vậy có thể tiếp tục thu thập mà vẫn kiểm toán và tái chạy được tập đầu vào của một mốc:

```powershell
.\.venv\Scripts\python.exe scripts\finalize_dataset.py --snapshot data\processed\input_snapshot.json
```

`results/extraction_run.json` ghi hash mã nguồn và kiểm tra mã không thay đổi trong quá trình trích xuất.

## Kiểm tra chạy lại sau khi nhận kết quả từ máy khác

Ảnh người dùng cung cấp ghi 4.449 trang, 1.131 nút, 1.048 cạnh, 14 loại;
94 kiểm thử đạt, 2 thất bại và 12 lỗi audit. Đây là số liệu người dùng cung cấp,
không phải kết quả đã đọc trực tiếp từ máy đó. Đầu vào nhỏ hơn snapshot 5.450
trang trên máy phát triển nên không so sánh số cạnh như hai lần tái tạo cùng dữ liệu.

Hai kiểm thử phối hợp chức vụ/danh sách công tác đã được sửa. 12 lỗi tên đều do
`bulleted list` bị bộ làm sạch bỏ mất; kiểm toán bản 7.410 trang sau sửa đạt lúc
23:58 ngày 10/11, gồm kiểm tra 7.410 hash bài gốc. Kiểm toán này chỉ chứng minh
tính toàn vẹn và cấu trúc, không thay thế kiểm tra ngữ nghĩa.

Lỗi API thiếu `pageid` đã được tái hiện bằng kiểm thử và xử lý trong collector.
Rà lại request phát hiện một lô thật bị gián đoạn bởi `Air France{{endash}}KLM`.
Đã khôi phục 18 trang hợp lệ, gồm 17 trang chưa lưu; một tiêu đề không hợp lệ và
một tiêu đề không tồn tại được ghi riêng. Manifest mới phân biệt `processing`
và `complete`, tránh bỏ sót cả lô khi chạy tiếp sau gián đoạn.

Rà soát phát triển 15 cạnh thuộc chức vụ mới có 14 quan sát được trợ lý đánh dấu
đúng sơ bộ, một đích UBND sai phạm vi. Quét cấu trúc tên phát hiện thêm hội đoàn
không thuộc lõi công ty; đã chặn các tên này. VTC và Đoàn cải lương Thanh Nga được
giữ vì chính Wikipedia định kiểu doanh nghiệp; không quyết định chỉ theo tiền tố tên.
Các kết quả sơ bộ đều được lưu riêng và không phải Precision độc lập.

Kiểm tra lại 9 lỗi văn bản cũ dùng đúng các trích đoạn phát triển đã đọc trước,
không đọc mẫu holdout để sửa luật. Một lỗi còn kéo `của:` vào tên ngân hàng đã
được sửa thêm; chức vụ áp dụng cho danh sách công ty sau dấu hai chấm được xử lý
theo từng mục, với kiểm thử chặn cơ quan công quyền và mệnh đề không phải tên.

Kiểm tra định danh tiếp theo phát hiện hai cạnh chức vụ Vietcombank bị nối với
bài nghệ danh Sơn Tùng M-TP qua bí danh Nguyễn Thanh Tùng. Infobox ở phiên bản
vi:52742/75627658 liên kết tới `[[Nguyễn Thanh Tùng]]`. Danh sách lãnh đạo ghi tên
bằng văn bản. Một bí danh trong Infobox của bài nghệ sĩ không đủ để định danh
đích của liên kết đó. Bộ phân giải kiểm tra tiêu đề bài đích theo ngôn ngữ và
giữ tên lãnh đạo theo ngữ cảnh ngân hàng. `identity_cautions` lưu căn cứ tách
hai người. Kiểm tra lại trên phiên bản bài đã lưu thu được hai chức vụ cùng gắn
với tên Nguyễn Thanh Tùng trong ngữ cảnh ngân hàng.

Khảo sát phát triển cũng tìm thấy 9 dòng tên dưới tiêu đề chức vụ rõ (VinFast và
Viettel) chưa được nhận. Bộ đọc danh sách đã hỗ trợ dạng này; tiêu đề “Previous
CEO” giữ trạng thái quá khứ. Tiêu đề chung “Leadership” không tự tạo chức vụ.
