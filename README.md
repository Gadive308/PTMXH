# VN BizGraph

Ứng dụng Windows tra cứu mạng doanh nhân và doanh nghiệp liên quan đến Việt Nam. Bạn có thể hỏi bằng tiếng Việt, lần theo từng bước suy luận đến bản sửa đổi Wikipedia, khám phá các nút lân cận và xem số liệu mạng. Giao diện React và API FastAPI dùng chung địa chỉ **http://127.0.0.1:8000**.

## Dữ liệu của bản bàn giao 8.2.1

| Đại lượng | Giá trị |
|---|---:|
| Thực thể | 2.640 (834 cá nhân, 1.806 tổ chức) |
| Quan hệ có hướng | 2.731 thuộc 20 loại |
| Bản ghi chứng cứ | 12.530 |
| Thành phần liên thông trong phép chiếu vô hướng | 229 |
| Nút trong thành phần lớn nhất | 1.562 |
| Cộng đồng Louvain | 260 |

Các bài viết và bản sửa đổi từ Wikipedia tiếng Việt và tiếng Anh cung cấp tên, bí danh, trường infobox và đoạn văn làm căn cứ. Trong 12.530 bản ghi, 12.504 là bản ghi nguồn ban đầu và 26 bản ghi gắn lại cùng đoạn nguồn với một cạnh khác. Khi kiểm tra mức độ độc lập của nguồn, dùng `source_evidence_id` nếu có và đối chiếu bài cùng mã phiên bản. Một số quan sát được lưu để truy vết dù quan hệ đã bị loại. Mã snapshot trong báo cáo Neo4j và các tệp analytics là `e9f449833b83ec83148811f1703c2ec4f0799719d5c87b1099e8f2bd1b38eeb3`.

## Cài đặt lần đầu trên Windows

Giải nén toàn bộ bản bàn giao vào một thư mục có quyền ghi. Bản bàn giao gồm mã ứng dụng, giao diện đã build, dữ liệu và tệp khóa phụ thuộc. Runtime, thư viện đã cài, cơ sở dữ liệu đang chạy và trọng số mô hình cần được chuẩn bị trên máy đích.

1. Cài **Python 3.14 x64** và **Node.js 24.x từ 24.15 trở lên** kèm npm. Mở PowerShell mới, kiểm tra `python --version`, `node --version` và `npm.cmd --version`.
2. Giải nén **Neo4j Community 5.26.33** từ kho tải Community của Neo4j và **Java 21 x64** (ví dụ bản Temurin của Eclipse Adoptium). Đặt `NEO4J_HOME` và `JAVA_HOME` trỏ tới hai thư mục đã giải nén, lần lượt chứa `lib` và `bin\java.exe`. Cũng có thể đặt chúng ngay dưới `.runtime\neo4j-community-5.26.33` và `.runtime\jdk-21...` trong thư mục ứng dụng. Dùng một bản Neo4j dành riêng cho ứng dụng.
3. Cài **Ollama for Windows**, chạy Ollama và kiểm tra `ollama list`. Nếu thiếu mô hình, chạy `ollama pull qwen3:4b-instruct`. Lần đầu cần kết nối mạng để lấy các gói còn thiếu và mô hình. Các lần hỏi sau chạy qua Ollama trên máy.
4. Từ PowerShell tại thư mục vừa giải nén, chạy lệnh dưới đây. Có thể thêm `-Python 'đường-dẫn-đến-python.exe'` để chọn đúng trình thông dịch.

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\Setup.ps1
```

Setup tạo `.venv`, cài phiên bản Python từ `requirements.lock.txt`, cài frontend từ `frontend/package-lock.json` và build lại giao diện. Sau đó Setup kiểm tra dữ liệu, model và schema. Với database `neo4j` trống, Setup nhập ba tệp JSONL từ `data/processed`. Với database có dữ liệu, Setup kiểm tra mã snapshot và số lượng trước khi tiếp tục. Dữ liệu khởi tạo bằng bộ thư viện Neo4j bên ngoài được lưu ở `.launcher/neo4j-data`; bản Neo4j đặt dưới `.runtime` dùng thư mục `data` của chính bản đó.

## Khởi động, cấu hình và dừng

Nhấp đúp **Start.bat** để mở Chat. Khi cần chạy mà không mở trình duyệt, dùng lệnh thứ nhất. Sau khi sử dụng, dùng lệnh thứ hai. Stop đối chiếu danh tính tiến trình do launcher khởi chạy. Dịch vụ Ollama đã mở từ trước tiếp tục phục vụ ứng dụng khác.

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\Run.ps1 -NoBrowser
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\Stop.ps1
```

| Dịch vụ | Địa chỉ mặc định |
|---|---|
| Ứng dụng và API | http://127.0.0.1:8000/chat |
| Trạng thái | http://127.0.0.1:8000/api/health |
| Tài liệu API | http://127.0.0.1:8000/docs |
| Neo4j Bolt / Browser | bolt://127.0.0.1:17687 / http://127.0.0.1:17474 |
| Ollama | http://127.0.0.1:11434 |

Cấu hình mẫu ở `.env.example`. Dùng `Copy-Item .env.example .env` khi chưa có `.env` và cần điều chỉnh thông số như timeout hoặc giới hạn kết quả. Biến môi trường ưu tiên hơn giá trị trong tệp. Launcher dùng các địa chỉ loopback trong bảng, model `qwen3:4b-instruct`, context 4.096 token và database `neo4j`. Neo4j của launcher tắt xác thực và chỉ lắng nghe trên máy cục bộ. Giao diện production dùng các đường dẫn API cùng origin.

## Tra cứu và đọc kết quả

- **Chat** — Thử “Ai là nhà sáng lập Emotiv?”, “Những ai là nhà sáng lập của BHD?” hoặc “Những ai đã sáng lập công ty mẹ của Bách Hóa Xanh?”. Mở dẫn nguồn cho từng bước để xem đoạn trích, loại quan hệ, hướng, bài và phiên bản. Bạn có thể tiếp tục hỏi trong cùng cuộc hội thoại hoặc tạo phiên mới.
- **Graph Explorer** — Tìm thực thể theo tên hoặc bí danh, chọn kết quả, mở rộng các nút lân cận và lọc quan hệ. Chọn cạnh để đọc hướng liên kết, thông tin thời gian và chứng cứ gắn với cạnh đó.
- **Analytics** — Xem phân bố quan hệ, thành phần liên thông, cộng đồng, độ dài đường đi và bảng xếp hạng nút theo bậc hoặc PageRank. Các số liệu đọc từ snapshot đã phân tích trong `results/`.

FastAPI nhận câu hỏi và ngữ cảnh phiên. Mô hình nhỏ qua Ollama diễn giải thành cấu trúc có kiểm tra. Bộ liên kết thực thể và bộ lập kế hoạch chọn truy vấn Cypher đọc có tham số, theo đúng hướng cạnh trong Neo4j. Bộ chọn chứng cứ kiểm tra liên kết, đánh giá điều kiện thời gian và đóng gói các đường phù hợp với ngân sách ngữ cảnh. Câu trả lời chỉ sử dụng các phát biểu có thể gắn lại với đường và dẫn nguồn; hệ thống có thể yêu cầu làm rõ hoặc báo chưa đủ chứng cứ.

## Giới hạn và xử lý sự cố

Đây là đồ thị trích xuất từ một tập bài và phiên bản hữu hạn. Kết quả trống có thể do thiếu dữ liệu, cách gọi thực thể hoặc cách hệ thống diễn giải câu hỏi. Vai trò điều hành và tỷ lệ sở hữu trong bản lưu trữ có thể đã thay đổi. Khi hỏi “hiện nay”, kiểm tra thời điểm của nguồn và thông báo về hiệu lực. Chất lượng tổng quát của chatbot và độ chính xác trích xuất độc lập trên snapshot này chưa được xác lập. Điểm benchmark cũ thuộc phiên bản được ghi trong từng phép đo.

| Triệu chứng | Cách kiểm tra |
|---|---|
| Không tìm thấy Python, npm, Java hoặc Neo4j | Kiểm tra phiên bản, biến môi trường và cấu trúc thư mục ở bước cài đặt. Mở PowerShell mới sau khi đổi PATH. |
| Thiếu frontend hoặc gói | Chạy lại Setup và đọc bước đầu tiên trả lỗi. Kiểm tra kết nối với kho gói Python và npm. |
| Thiếu model hoặc trạng thái chưa sẵn sàng | Kiểm tra `ollama list`, Ollama ở cổng 11434, sau đó xem `/api/health`. |
| Cổng đang dùng | Chạy `Get-NetTCPConnection -State Listen -LocalPort 8000,17474,17687,11434` và tra PID qua `Get-Process -Id <PID>`. Dừng dịch vụ gây xung đột bằng công cụ quản lý của dịch vụ đó nếu bạn sở hữu nó. |
| Database khác snapshot | Chọn một cài đặt Neo4j dành riêng với database trống, giữ nguyên dữ liệu hiện có và chạy Setup. Nhật ký tiến trình do launcher mở nằm trong `.launcher/`. |

## Giấy phép và ghi công

Mã dự án dùng giấy phép MIT. Văn bản, tiêu đề và đoạn trích Wikipedia giữ điều kiện sử dụng của từng bài. Khi phân phối lại, giữ URL bản sửa đổi và thông tin giúp tìm lịch sử tác giả. Thông báo giấy phép của các thành phần frontend đã đóng gói nằm cùng bản build. Neo4j, Java, Ollama và mô hình tải riêng theo điều khoản của nhà cung cấp. [Giấy phép mã](LICENSE) · [Nguồn và quyền sử dụng dữ liệu](DATA_LICENSE.md) · [Thông báo frontend](frontend/dist/THIRD_PARTY_LICENSES.md)
