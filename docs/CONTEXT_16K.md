# VN BizGraph v2.0 · Kiểm tra context 16K

## Cấu hình và cách hoàn tác

`Settings.load()` đọc biến môi trường của tiến trình trước, rồi đến `.env` và mặc định trong `config.py`. Máy kiểm tra dùng mặc định, không tạo hoặc ghi đè `.env`. Nếu một máy khác đã đặt 4096 trong `.env`, cần đổi giá trị đó hoặc ghi đè bằng biến môi trường. Launcher truyền `OLLAMA_CONTEXT_LENGTH` khi tự mở Ollama. Từng lệnh sinh đều truyền `options.num_ctx`, kể cả khi dùng Ollama đã chạy sẵn.

Để quay về 4K, trong PowerShell tại thư mục dự án chạy các lệnh sau với dịch vụ do launcher quản lý. Thay 4096 bằng 16384 để bật lại 16K. Khởi động lại backend làm mất lịch sử trong RAM. Với Ollama dùng chung, chỉ khởi động lại backend của dự án. Kiểm tra `ollama ps` sau câu hỏi đầu tiên.

```powershell
.\.venv\Scripts\python.exe scripts/launcher.py stop
$env:MODEL_CONTEXT_LENGTH = '4096'
.\.venv\Scripts\python.exe scripts/launcher.py run --no-browser
```

Thay đổi này khôi phục cửa sổ 4K. Nếu cần dung lượng phiên và ngân sách lịch sử như cũ, đặt thêm `SESSION_HISTORY_TURNS=6` và `MEMORY_BUDGET_TOKENS=256`. Đặt ngân sách lịch sử bằng 0 nếu chỉ muốn dùng bộ giải tham chiếu mà không chuyển lịch sử vào prompt. Biến PowerShell chỉ áp dụng cho tiến trình hiện tại và các tiến trình con.

## Các giới hạn trong đường xử lý

| Thành phần | Trước | Sau | Lý do |
|---|---|---|---|
| Settings và .env.example | 4096 mặc định | MODEL_CONTEXT_LENGTH mặc định 16384, tối đa 16384 | Một nguồn cấu hình cho cả hai bước. Từ chối giá trị ngoài miền và dự trữ không còn chỗ cho input |
| Launcher | Chỉ chấp nhận 4096 | Theo Settings | Giữ kiểm tra loopback, database, model, provider |
| /api/generate, /api/chat và đóng gói câu trả lời | min(cấu hình, 4096) | Theo cấu hình | Bỏ cả ba chặn cũ. token_budget của caller vẫn chỉ có thể giảm ngân sách đóng gói |
| Question Understanding (QU), JSON, văn bản và kiểm tra phạm vi phụ | Không đặt num_predict | UNDERSTANDING_OUTPUT_RESERVE = 1024 | Chừa đầu ra JSON, kiểm tra done, stop, số token và khớp tokenizer khi có. Đầu vào tối đa 15232 kể cả định dạng ở 16K |
| Answer Generation (AG) | 512 đầu ra | ANSWER_OUTPUT_RESERVE = 512 | SLM chọn cách diễn đạt cho một thực thể hoặc một đường hoàn chỉnh, phần còn lại kết xuất có kiểm chứng. Cho phép dự trữ riêng ở lời gọi. Đầu vào mặc định 3456 → 15744 |
| An toàn | 128 | CONTEXT_SAFETY_MARGIN = 128 mỗi bước | Tách riêng ngoài phần hệ thống, JSON, định dạng hội thoại và tiền tố assistant đã tính |
| Lịch sử tùy chọn | 256 theo cận byte, chưa đưa phiên vào prompt | MEMORY_BUDGET_TOKENS = 6144 mỗi bước | Chỉ lấy đoạn gần nhất gồm các lượt nguyên vẹn, tính cả khung khi đếm native. Bị giới hạn tiếp bởi phần còn trống. Chuỗi memory truyền thủ công giữ nguyên hoặc bỏ toàn bộ và chỉ dùng cho AG |
| Phiên | 64 phiên × 6 lượt | 64 × SESSION_HISTORY_TURNS, mặc định và tối đa cấu hình 16 lượt | Có giới hạn RAM. Vẫn chỉ xét 2 lượt gần nhất để xác lập đối tượng hoặc xác nhận gợi ý, không dò đại từ về xa |
| Tiêu điểm phiên | 12 thực thể, 24 ID quan hệ, 256 ký tự mỗi tên/ID, tối đa 4 tên gợi ý | Giữ nguyên | Bảo vệ tài nguyên, thiếu hoặc mơ hồ thì hỏi lại. Không nạp câu trả lời cũ làm chứng cứ |
| API và diễn giải | 2000 ký tự mỗi câu, ID phiên 128, 20 mentions, tối đa 4 bước | Giữ nguyên | Giới hạn dữ liệu đầu vào và hợp đồng ngữ nghĩa. Mở rộng cửa sổ qua lịch sử và chứng cứ |
| Phân tích, sửa và xác thực | Schema động theo câu hiện tại, hints theo từ vựng, JSON strict, ràng buộc hướng, vai trò, thời gian, loại nút | Giữ nguyên | Dùng đúng câu đã giải tham chiếu để kiểm tra. Không sửa JSON bằng vòng lặp sinh. Chỉ nhánh từ chối ngoài phạm vi cũ có thể gọi thêm 1 lần |
| Mô hình | qwen3:4b-instruct qua Ollama, trần 9B, nhiệt độ QU 0,1 và AG 0 | Giữ nguyên | Không thay model, provider, trọng số, seed hay chiến lược suy luận |
| Kết nối | 120 giây mỗi yêu cầu, mặc định 1 lần thử lại lỗi truyền tạm thời, cấu hình 0–3, AG sinh một lần | Giữ nguyên | Đếm cả lần gọi phụ nếu phát sinh. Không tự sinh lại để lấy thêm ngữ cảnh |
| Tìm kiếm và truy vấn | fuzzy 90, khoảng cách 5, 4 hops, 100 dòng, 15 giây | Giữ nguyên | Không thay linking, mẫu Cypher, tính đếm, hướng, trạng thái thời gian hoặc giới hạn truy xuất |
| Chứng cứ | 32 cạnh, 64 tham chiếu/cạnh, 12 mục chọn, 131072 ký tự dữ liệu chứng cứ nhúng | Giữ nguyên | Giới hạn đọc và xếp hạng độc lập với token. Giữ nguyên khử trùng lặp, nguồn, hướng và từng bước của đường đi |
| Tokenizer | 65536 byte mỗi lần đếm, kiểm tra runner cục bộ, 1/3 giây kết nối/đọc và 5 giây tìm tiến trình | Giữ nguyên | Kiểm tra digest, template, blob, cửa sổ và runner. Bổ sung khung một user cho QU. Nếu không xác minh được, tính cận trên theo byte UTF-8 cộng khung và 1 token dự phòng. Có thể đưa vào ít dữ liệu hơn |
| Đóng gói và trả lời | 2 message, tối đa 2 đường minh họa cho bounded_path, chọn một nhóm cho SLM, giữ nguyên enum và dẫn nguồn theo bước | Giữ nguyên | Phải đủ bằng chứng mới nhận đường. Ưu tiên dữ liệu đồ thị trước lịch sử. Nếu phần bắt buộc tràn thì chặn gửi. AG thiếu token, sai số đếm hoặc sai enum thì dùng kết xuất xác định có kiểm chứng |

Lịch sử chỉ có khi bộ giải tham chiếu đã xác lập thực thể. Dừng khi đổi chủ đề, thiếu dữ liệu hoặc gặp mốc cũ không phù hợp. Mỗi lượt giữ câu hỏi, thực thể có liên quan và ràng buộc có giá trị. Không đưa nhãn phân loại trước vào bản nháp mới. QU đặt câu hỏi hiện tại sau khối lịch sử được đánh dấu là dữ liệu. Hợp đồng, chỉ dẫn gốc và bộ kiểm tra ngữ nghĩa không đổi. AG nhận dữ liệu phiên trong trường JSON có escape. Theo dõi số lượt QU qua `history_available` và `understanding_history_used`, AG qua `memory_reduced` hoặc `memory_omitted`. Việc bỏ dữ liệu nguyên khối khi hết chỗ khác với runner tự cắt chuỗi token.

Giá trị 4096 của `scripts/local_relation_probe.py` thuộc thử nghiệm trích xuất riêng bằng llama-server, nằm ngoài GraphRAG/Ollama. Các con số 4K trong kết quả, manifest, tài liệu lịch sử và ca kiểm tra tương thích được giữ nguyên.

## Phương pháp đo

Chạy cùng mã với hai giá trị MODEL_CONTEXT_LENGTH trên cùng máy. Dùng 6 câu development đã đóng băng, lặp lại một câu và thêm một biến thể có lịch sử kiểm soát. Xác thực fixture và hash snapshot bằng manifest v2, kiểm tra câu trả lời với truy vấn tham chiếu Neo4j chỉ đọc và bộ chấm hiện có. Hai phiên bắt đầu bằng câu hỏi thật. Ở biến thể dài, sau lượt mở đầu thật, nạp 16 câu hỏi hồ sơ tổng hợp, khác nhau, dùng cùng thực thể đã liên kết. Đây là phép thử dung lượng, không phải 16 lần hội thoại trực tiếp hay holdout. Không thêm dữ liệu đệm vào prompt sản phẩm.

Mỗi cấu hình làm nóng bằng cùng một câu, sau đó đo từng lần gọi `ChatbotService.ask`. Đối chiếu số token do Ollama báo với số đếm độc lập từ khung yêu cầu thực tế qua tokenizer của runner. Tổng thời gian gồm giải tham chiếu, hiểu, lập kế hoạch, Neo4j, chứng cứ, đóng gói, trả lời và dựng đồ thị. Không tính truy vấn đối chứng, đo lại token sau phản hồi, HTTP trình duyệt hoặc khởi động dịch vụ. AG đo bằng `answer.latency_ms`, thời gian đóng gói tách riêng trong `pack_ms`. Tỷ lệ phân bổ CPU/GPU lấy từ `ollama ps`, khác tỷ lệ số lớp và mức bận GPU. Đỉnh lấy mẫu xấp xỉ 500 ms bằng nvidia-smi và psutil. VRAM và RAM (total − available) tính toàn máy. Tổng working set Ollama và llama-server có thể trùng trang dùng chung.

## Kết quả
