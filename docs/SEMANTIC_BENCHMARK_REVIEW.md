# Biên bản rà soát benchmark ngữ nghĩa · Phase 8.1.2

**Đã khóa tập phát triển 48 ca.** Fixture có SHA-256 `2175d51a8a68e9f79b7f95d46f1a2fb44d370759f95a3ac08f81289a2629c696`. Phần sửa evaluator chỉ đổi giao thức chấm và manifest sang 1.1. Nội dung câu hỏi, expected, định dạng fixture 1.0 và snapshot giữ nguyên. Baseline tham chiếu là `backend-baseline-474` tại `4e174eaeab5a013a7c74cd540c133ea61f1faa7a`. Kết quả hồi quy **474/474** thuộc lần xác minh backend trước đây. [Manifest](../tests/fixtures/semantic_manifest.json)

| Nhóm | Dev đã khóa | Holdout cần soạn riêng |
|---|---:|---:|
| Quan hệ trực tiếp | 6 | 4 |
| Diễn đạt tương đương | 10 | 6 |
| Chiều quan hệ | 6 | 4 |
| Nhiều bước | 8 | 6 |
| Đếm và xếp hạng | 6 | 4 |
| Thời gian | 4 | 2 |
| Hội thoại | 4 | 2 |
| Biên và làm rõ | 4 | 4 |
| **Tổng** | **48** | **32** |

## Những quyết định khi khóa tập phát triển

| Ca | Thay đổi và lý do |
|---|---|
| SD001 | Giới hạn tính đầy đủ vào các cá nhân có cạnh sáng lập Emotiv. Nguồn còn nêu Geoff Mackellar nhưng tham chiếu thiếu cạnh tương ứng. |
| SD007–008 | SD007 hỏi riêng công ty mẹ của VinFast. SD008 dùng Công ty Truyền thông Viettel và hỏi quan hệ thành viên. Hai chủ đích có loại cạnh và đối chứng riêng. |
| SD009–011 | Đổi SD009 sang Base.vn và Phạm Kim Hùng vì hai ID Đặng Thị Hoàng Yến chia sẻ chứng cứ sáng lập. SD010 giữ cạnh ACQUIRED nhưng yêu cầu dè dặt về phạm vi thương vụ RWE IT Slovakia vì nguồn nói tới bộ phận dịch vụ CNTT. SD011 nêu rõ tổ chức sáp nhập vào bên nào. |
| SD016, SD033 | SD033 giữ phép đếm đối tác liên danh của Qantas. SD016 dùng Pacific Airlines để kiểm đối tác ở phía ngược của cạnh lưu. Phép đối chiếu quan hệ đối xứng vẫn kiểm hướng cạnh gốc trong provenance. |
| SD023–025 | SD023 giữ nguyên U04 về nhà sáng lập của công ty mẹ Bách Hóa Xanh và thuộc tập lặp. SD024 phân biệt Chủ tịch Hội đồng thành viên với Chủ tịch HĐQT. SD025 hỏi các ghi nhận lịch sử, tránh suy ra các chủ tịch cùng đương nhiệm. |
| SD026–027 | Dùng chuỗi Galaxy cho SD026 vì FPT Group và Tập đoàn FPT có ID riêng. SD027 dùng Masan Consumer, Masan Group và nhà sáng lập vì tên ngắn HDBank và tên pháp lý có bí danh chứa HDBank dẫn tới hai ID. Chưa đủ căn cứ gộp chúng. |
| SD030–036 | Giữ hai bước SUBSIDIARY_OF ở SD030. SD031–034 đếm endpoint phân biệt. SD035 xác định PageRank giảm dần, top 5 tổ chức. SD036 xác định tổng bậc vào và ra giảm dần, top 10 thực thể. Backend hiện trả deferred cho xếp hạng. |
| SD037–040 | Chốt nhãn và năm cho Hana Bank (Organization, 2019), VinES (Organization, 2023), Tập đoàn FPT (Person, 2011). SD040 có hai ứng viên cấu trúc ở PNJ, không đủ chứng cứ khẳng định hiệu lực hiện nay. |
| SD041–044 | Dùng phiên cô lập thật qua ChatbotService với lượt dẫn nhập VinES, Emotiv, FPT Shop và Touliver. Kiểm ID ở lượt đầu trước khi chấm câu tiếp. |
| SD045–048 | SD045 làm rõ tổ chức cấp trên hay cá nhân quản lý. SD046 làm rõ điều hành hay quản trị. SD047 kiểm ngoài phạm vi. SD048 kiểm vắng tên sau chuẩn hóa cả tên chính và alias. |

SD002–006, SD012–015, SD017–022 và SD028–029 giữ mục tiêu ban đầu cùng hợp đồng về binding, loại, chiều, nhãn, bước và chứng cứ trong fixture. [Tập phát triển](../tests/fixtures/semantic_development.json)

## Đối chứng và giới hạn dữ liệu

Lần rà soát bản nháp ghi nhận **42/42 ca cấu trúc**, 64 đường, 52 cạnh và 263 bản ghi evidence, trong đó đã lấy mẫu 85 trích đoạn. Sau khi thay ca, tập phát triển cuối có **42/42 ca cấu trúc**, **62 đường**, **52 cạnh khác nhau** và **248 cặp cạnh–evidence ID**. Bốn phép đếm SD031–034 lần lượt cho 2, 1, 2, 3. Đối chiếu với bản processed bao phủ 76 nút, 52 cạnh và 248 evidence ID, với 16 trích đoạn và revision được kiểm riêng. Sáu ca còn lại kỳ vọng hành vi trì hoãn, làm rõ, ngoài phạm vi hoặc không tìm thấy thực thể. Các số này thuộc lần xác minh trước đợt sửa evaluator. [Đối chứng bản nháp](../results/semantic_development_reference_audit.json) · [Đối chứng tập cuối và các nghi vấn dữ liệu](../results/semantic_benchmark_dq_leads.json)

Các đối chứng xác nhận nội dung có trong snapshot. Độ đầy đủ của nguồn, định danh đồng nhất, phạm vi thương vụ và hiệu lực hiện tại còn có các giới hạn nêu trên. Hai loại DISMISSED và RESIGNED_FROM thuộc taxonomy, có 0 cạnh và thiếu pattern trong schema baseline. Kết quả rỗng chỉ mô tả phạm vi dữ liệu đã truy vấn. Định nghĩa tổng bậc của SD036 còn chưa quan sát được nếu trace chỉ trả nhãn `degree`.

## Sửa evaluator 1.1

| Phát hiện | Cách xử lý và kiểm thử hồi quy |
|---|---|
| SR-01 · Trace giữa các lượt | Xóa trace trước mỗi lần gọi dịch vụ. Ghi riêng việc orchestrator có chạy. Khi dịch vụ trả lời sớm, chỉ dùng phản hồi công khai của lượt hiện tại. Hai ca mô phỏng trả sớm sau lượt thành công và ở phiên mới. Baseline hiện cũng có thể gọi core để xử lý yêu cầu làm rõ mà bỏ qua model. |
| SR-02 · Token thiếu | Giữ kết quả chức năng và báo độ đầy đủ accounting riêng. Kiểm trường hợp đã quan sát request thật ở tầng HTTP giả lập nhưng thiếu token ở cả câu trả lời đạt và câu trả lời sai. |
| SR-03 · Nguồn quyết định quan hệ | Giữ phép đo hiệu dụng lịch sử. Thêm P/R/F1 và độ phủ riêng cho JSON thô ở lượt cuối, kết quả hiểu đã xác thực trước linking và các bước thực sự của plan. Kiểm ba tầng cố ý khác nhau, JSON thiếu/hỏng, request scope và bước lặp. Thứ tự và chiều có điểm riêng. |
| SR-04 · Phần văn xuôi | Kiểm cả text không có claim, qualification và limitation. Ghi fail khi chứng minh được lời khẳng định thiếu ràng buộc chứng cứ. Chuyển cách diễn đạt chưa xác minh sang duyệt độc lập. Có ca hồi quy cho khẳng định chen vào lời từ chối hoặc qualification và cho ghi chú mới cần duyệt. Không dùng model làm giám khảo. |
| SR-05 · Hành vi thay thế | Kiểm độc lập từng nhánh đăng ký trước trên cùng snapshot. Khi chấm, chọn đúng kỳ vọng và đúng reference theo trạng thái thực tế. Kiểm thiếu mẫu và không thực thi ở nhánh unsupported, có mẫu và thực thi truy vấn rỗng ở nhánh empty. Các ca tổng hợp dùng DB giả lập và bao gồm cả tổ hợp sai. |

**Trạng thái kiểm thử.** Phiên bản trước sửa đạt **15/15** kiểm thử xác định. Trong lượt sửa 1.1 chỉ kiểm tra tĩnh. Các kiểm thử bổ sung, xác minh tham chiếu bằng evaluator mới và hai lượt baseline vẫn chờ chạy thủ công. Chưa có điểm ngữ nghĩa baseline hay kết quả độ ổn định mới cho U04. [Kiểm thử evaluator](../tests/test_semantic_evaluation.py) · [Bốn lệnh PowerShell](SEMANTIC_BENCHMARK_PROTOCOL.md#lệnh-powershell-cho-phase-813)

## Bàn giao holdout riêng

Người soạn độc lập cần viết đủ 32 ca theo phân bổ trên, kiểm trùng nhóm ngữ nghĩa với dev, đăng ký trước nhánh chấp nhận và ký xác minh với người kiểm chứng thứ hai. Lưu riêng câu hỏi, đáp án, tham chiếu và manifest. Chỉ công bố hash cùng kết quả đã thỏa thuận sau khi khóa. Holdout hiện mới có đặc tả. **Bộ 80 ca chưa đóng băng.** [Quy trình soạn, kiểm chứng và khóa holdout](SEMANTIC_BENCHMARK_PROTOCOL.md#bàn-giao-và-đóng-băng-holdout)
