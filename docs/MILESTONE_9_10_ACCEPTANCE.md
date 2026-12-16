# Milestone 9.10 · Tích hợp remote và kiểm tra context

Ngày 16/12/2026, nhánh `integration/v2`, nền `68b6622`. **Hoàn tất kiểm chứng, đạt có điều kiện.** Smoke test 131.072 với Neo4j thật đạt 8/10 lượt. Hai lỗi được giữ nguyên. [Số đo đã lọc](../results/milestone_9_10.json) tách lượt remote, dữ liệu tổng hợp và đối chứng Neo4j cục bộ.

| Hạng mục | Kết luận |
|---|---|
| Remote API | Đạt với Bearer, mã phiên, Chat Completions, JSON Schema strict và usage. |
| Question Understanding | Đạt có điều kiện. 9/10 lượt qua xác thực, một lượt trong số đó dừng vì yêu cầu làm rõ. |
| Answer Generation | 5/5 POST AG hợp lệ với dữ liệu thật. Bốn lượt dùng model, một lượt hybrid. Có giới hạn định danh ở nguồn của đường hai bước. |
| Context 128K | Cấu hình 131.072 hoạt động và nằm trong giới hạn endpoint công bố. QU đạt 17.518 và AG đạt 17.667 token vào. Chưa đo sát 131.072. |
| Học thuật ≤9B | Chưa đủ bằng chứng. Chế độ bắt buộc chặn model này. Chỉ dùng cho thử nghiệm. |
| Runtime | Đạt trong phạm vi thử. Launcher riêng, Neo4j, API và web hiển thị đúng model, câu trả lời và hai trích dẫn thật. |

## Endpoint và bảo mật

Tệp có thật là `F:\Project\ramdom bs go.txt`, khác một chữ so với tên được cung cấp. Tệp dạng dotenv. Đọc UTF-8, tắt nội suy, kiểm tra model và root, bỏ qua trường Ollama. Khóa chỉ đi qua bộ nhớ và môi trường tiến trình cần thiết. Không ghi vào profile, dòng lệnh, báo cáo hay Git. Không sửa `.env`.

- [OpenCode Go](https://opencode.ai/docs/console/go/) là cổng truy cập. [Danh mục OpenCode](https://opencode.ai/docs/console/models) và [tài liệu GPT-6 Luna của OpenAI](https://developers.openai.com/api/docs/models/gpt-6-luna) xác nhận nguồn gốc model và ID. OpenAI công bố context 1.050.000 và output tối đa 128.000. [GET /models](https://opencode.ai/inference/go/openai/v1/models) có xác thực trả HTTP 200, một mục khớp trong 38 mục. ID `gpt-6-luna`, canonical ID `openai/gpt-6-luna`, `owned_by=opencode`. 15 phản hồi sinh trong mẫu đo đều báo đúng ID. Không có tổng tham số trong metadata hay tài liệu model đã kiểm tra. Chưa xác minh độc lập trọng số, phiên bản triển khai cụ thể hoặc bên vận hành hạ tầng suy luận.
- Root `https://opencode.ai/inference/go/openai/v1`. Metadata khuyến nghị Responses. Thử `POST /responses` với temperature bị HTTP 400, bỏ temperature trả JSON hợp lệ. `POST /chat/completions` thiếu phiên bị HTTP 400. Adapter sẵn có dùng `x-opencode-session` ngẫu nhiên, `max_tokens`, `stream=false`, không gửi temperature, không đổi model hay giao thức khi lỗi.
- Phép thử strict qua adapter nhận đúng JSON, 43 token vào, 12 ra, `stop`. Giới hạn 16 token tạo `length`, adapter từ chối. Usage có reasoning riêng, đã tính trong completion. Không lưu nội dung suy luận. Kiểm thử mô phỏng xác nhận từ chối final rỗng, thiếu usage, sai model, sai schema và reasoning không hợp lệ. Timeout và HTTP 429 chỉ mô phỏng. GET tạm lỗi có thể thử lại một lần, POST chỉ gửi một lần. Health API dùng timeout 4 giây, không retry.
- `ENFORCE_PARAMETER_LIMIT=false` chỉ trong cấu hình riêng. `MAX_MODEL_PARAMETERS=9000000000` giữ nguyên. Health thử nghiệm trả `parameter_count_verified=false`, `academic_compliant=null`. Thử bật enforcement trả `unverified_parameters`.
- Chủ dự án đã cho phép gửi dữ liệu thử công khai tới đúng endpoint trên. Chỉ gửi câu hỏi thử và phần ngữ cảnh cần thiết cho QU, AG theo hợp đồng JSON. Không gửi khóa trong prompt, nội dung tệp cấu hình, mã nguồn hay toàn đồ thị. Metadata có `zdr=false`. Không ghi nội dung suy luận hoặc phản hồi HTTP thô.

## Ngân sách và dung lượng

Endpoint công bố `limit.context=1050000`, `limit.input=922000`, `limit.output=128000`. Trần output là metadata, chưa sinh tới mức này. Hai profile dùng `require_model_limits=true` để kiểm tra ba trường tại mỗi lần tra model. Nếu thiếu, sai kiểu hoặc thấp hơn mức yêu cầu, ứng dụng dừng. `verified_context` trong hai profile là trần triển khai đã đối chiếu với giới hạn đang công bố qua API. Giá trị health này không đo số token đã chạy. Phép thử độc lập trước khi mở rộng nhận 16.750 token vào, 12 ra.

| Cấu hình | QU vào | AG vào | Phụ vào | Dự trữ QU / AG / phụ | Biên |
|---|---:|---:|---:|---:|---:|
| Local và remote 16.384 | 15.232 | 15.744 | 15.232 | 1.024 / 512 / 1.024 | 128 |
| Remote 131.072 | 129.920 | 130.432 | 129.920 | 1.024 / 512 / 1.024 | 128 |

Local giữ mặc định 16.384. Không đặt trần input riêng. Memory 6.144, 16 lượt. Ước lượng remote tính 1 token mỗi byte JSON đã escape và 256 token khung. Đây là dự phòng thực nghiệm, các mẫu hợp lệ không vượt ước lượng. Chưa chứng minh cận cho mọi mẫu. Không đổi QU, AG, prompt sản phẩm, schema, số hop, giới hạn truy xuất hoặc số nguồn.

| Phép đo tổng hợp | Vào / ra | Trong đó reasoning | ms | Kết quả |
|---|---:|---:|---:|---|
| QU 16K | 905 / 136 | 56 | 1.614 | Nhận đúng chiều sáng lập |
| AG 16K | 599 / 102 | 71 | 1.563 | Model, một nguồn |
| QU 128K có khối số thử | 17.518 / 189 | 109 | 2.438 | Đúng thực thể và quan hệ |
| AG 128K thêm số sau khi đóng gói | 17.212 / 83 | 52 | 1.650 | `token_mismatch`, renderer cục bộ |
| AG 128K tính số trước khi đóng gói | 17.667 / 134 | 58 | 1.886 | Model, hai nguồn đã qua kiểm tra |

Mỗi dòng là một POST trả `stop`. Lần AG đầu ở 128K cho thấy bộ kiểm tra phát hiện chênh lệch với ngân sách đã tính. Đo lại bằng fixture hai bước và đưa khối số vào trước khi ước lượng. Các đầu vào khác nhau nên không dùng để so sánh tốc độ hay độ chính xác. Chưa chạy gần 128K, benchmark đầy đủ hoặc kiểm tra khái quát hóa.

## Smoke test remote 131.072 với Neo4j thật

Chạy 10 lượt qua `ChatbotService.ask` với profile 131.072, đủ QU, liên kết thực thể, kiểm tra ngữ nghĩa, lập kế hoạch, Cypher tham số hóa và AG theo nhánh ứng dụng. Bật `SNAPSHOT_ANALYTICS_ANSWERS=true`. Mỗi ca có phiên riêng, trừ hai lượt FPT dùng chung phiên. Không đệm prompt. Giữ cả hai cách hỏi đường đi, không thay thế lượt lỗi. Mẫu chọn có chủ đích, không dùng để ước lượng độ chính xác tổng quát.

**8/10 lượt đúng và đầy đủ theo snapshot**, gồm một lượt từ chối xác nhận đương nhiệm đúng điều kiện thời gian. Hai lượt còn lại không trả lời được. QU tạo được diễn giải qua kiểm tra ở 9/10 lượt. Một trong chín lượt dừng ở yêu cầu làm rõ. Đây là kiểm tra hành vi từng ca, không chấm exact match bằng evaluator 48 câu.

### Thời gian và token

Một GET danh mục model mất 765,86 ms trước phép đo. 15/15 POST trả đúng trường `model=gpt-6-luna`, `finish_reason=stop`, usage hợp lệ và không retry. Không phát sinh lượt phụ. Trung vị đầu cuối **3.180,26 ms** trên cả mười lượt. 5/5 lần gửi AG được xác thực thành công, gồm 4 câu dùng model và 1 câu ghép với renderer. Năm lượt còn lại dùng kết xuất xác định. Không có fallback sang model khác.

| Giai đoạn | POST | Token vào | Token ra | Trong đó reasoning | Trung vị HTTP (ms) | Trung vị giai đoạn có POST (ms) |
|---|---:|---:|---:|---:|---:|---:|
| QU | 10 | 8.675 | 1.716 | 924 | 2.086,30 | 2.092,61 |
| AG | 5 | 4.489 | 660 | 477 | 1.987,06 | 1.990,17 |
| Tổng | 15 | 13.164 | 2.376 | 1.401 | — | — |

Thời gian QU gồm diễn giải và kiểm tra tại bước hiểu câu. AG tính từ khi kết thúc chuẩn bị ngữ cảnh đến khi có câu trả lời, gồm cả kiểm tra và kết xuất. Mỗi cặp token là một POST, dấu gạch ngang là 0 POST. Các bước khác xử lý cục bộ. Thời gian chi tiết và kết quả từng câu nằm ở `live_131072.cases` trong [JSON nghiệm thu](../results/milestone_9_10.json).

| Ca | QU ms | Vào / ra | AG ms | Vào / ra | Tổng ms | Kết quả |
|---|---:|---:|---:|---:|---:|---|
| 1. Nhà sáng lập | 1.745,35 | 905 / 138 | 2.056,62 | 1.066 / 132 | 3.816,87 | Đạt, hybrid |
| 2. Chiều công ty con | 2.243,34 | 887 / 203 | 1.823,87 | 1.118 / 116 | 4.080,79 | Đạt |
| 3. Liên hệ qua hai bước | 2.539,27 | 853 / 224 | 0,04 | — | 2.543,65 | Chưa đạt, hỏi lại |
| 4. Tìm đường đi hai bước | 1.914,61 | 851 / 146 | 1.990,17 | 1.085 / 109 | 3.922,08 | Đạt theo đồ thị, lưu ý tên nguồn |
| 5. CEO hiện tại | 2.033,58 | 879 / 140 | 2,55 | — | 2.047,71 | Đạt, thiếu chứng cứ thời gian |
| 6. Đếm công ty mẹ | 2.327,73 | 886 / 193 | 0,03 | — | 2.338,24 | Đạt |
| 7. Top 3 PageRank | 2.001,51 | 852 / 116 | 109,54 | — | 2.111,79 | Đạt |
| 8. Đường đi trung bình | 2.151,63 | 848 / 154 | 0,08 | — | 2.152,61 | Chưa đạt, QU lỗi xác thực |
| 9. Hồ sơ FPT Software | 1.882,64 | 839 / 149 | 2.558,56 | 429 / 186 | 4.459,01 | Đạt |
| 10. Hỏi tiếp về mua lại | 2.724,85 | 875 / 253 | 1.762,03 | 791 / 117 | 4.506,23 | Đạt |

### Đối chiếu từng câu

1. **Ai sáng lập Elite Model Management?** Hai cạnh FOUNDED chiều vào trả đủ John Casablancas và Alain Kittler. Đối chiếu hai trường infobox ở hai phiên bản Wikipedia riêng. Mỗi người có một trích dẫn.
2. **VinFast có phải là công ty con của Tập đoàn Vingroup không?** Có. Đúng chiều VinFast → SUBSIDIARY_OF → Tập đoàn Vingroup và trường công ty mẹ, một nguồn.
3. **Alain Kittler và The Society Management có liên hệ gì với nhau qua tối đa 2 bước?** QU nhận `path_search`, hệ thống trả `missing_constraints` và không chạy truy vấn. Đối chứng tìm thấy một đường. Câu trả lời thiếu dù không tạo thông tin sai.
4. **Tìm đường đi giữa Alain Kittler và The Society Management trong tối đa 2 bước?** Neo4j có đúng một đường, Alain Kittler → FOUNDED → Elite Model Management ← SUBSIDIARY_OF ← The Society Management. Khớp cả hai ID cạnh, chiều và hai nguồn. [Bản lưu The Society Management](https://en.wikipedia.org/w/index.php?oldid=1383366703) có trường parent với mã wiki `[[Elite Model Management|Elite World Group]]`. Tên trong câu trả lời là đích liên kết, còn tên hiển thị là Elite World Group. Cạnh ở trạng thái `accepted_rule_unreviewed`, chưa có căn cứ độc lập xác nhận hai pháp nhân đồng nhất. Chỉ chấm đạt theo snapshot.
5. **Hiện nay ai là tổng giám đốc của Vingroup?** Có đủ bốn ghi nhận CEO_OF gắn với Phạm Nhật Vượng, Nguyễn Việt Quang, Lê Thị Thu Thủy và Dương Thị Mai Hoa. Cả bốn trích dẫn đều không đủ chứng minh hiện tại. Hệ thống trả `insufficient_temporal_evidence`, gắn cảnh báo cho các ghi nhận lịch sử.
6. **Có bao nhiêu tổ chức là công ty mẹ của doanh nghiệp khác?** Đúng 124 khi đếm đích phân biệt của SUBSIDIARY_OF giữa hai tổ chức khác nhau. Kết quả là tổng hợp Cypher.
7. **Top 3 nút có PageRank cao nhất là những nút nào?** Khớp tên, thứ tự và điểm làm tròn của Sở Giao dịch Chứng khoán Hà Nội (0,0682923), Sở Giao dịch Chứng khoán Thành phố Hồ Chí Minh (0,06586939) và Vietnam Airlines (0,01734812). Ứng dụng đọc bảng analytics sau `deferred_analytics`, dẫn đúng snapshot. Phép đối chứng tính lại trên đồ thị đơn có hướng lấy từ Neo4j, không trọng số, alpha 0,85.
8. **Đường đi trung bình trong thành phần liên thông lớn nhất là bao nhiêu?** QU trả `InterpretationError` do `ValidationError`, không tạo đáp án. Tính lại cục bộ trên đồ thị đơn vô hướng bỏ tự nối cho 4,7039956822 bước giữa các nút trong thành phần lớn nhất gồm 1.562 nút. Không đưa số đối chứng vào đáp án chatbot.
9. **FPT Software là tổ chức nào?** Khớp nhãn Organization và bí danh FPT Software Company Limited của nút. Không cần nguồn cạnh cho thuộc tính nút.
10. **Công ty này đã mua lại công ty nào?** Cùng phiên, hệ thống giải thành “FPT Software đã mua lại công ty nào?”. Đúng một cạnh ACQUIRED đến RWE IT Slovakia năm 2014, một nguồn. Câu trả lời giữ giới hạn về phạm vi thương vụ.

**Kiểm tra dẫn nguồn và thông tin ngoài chứng cứ.** 10/10 lượt trích dẫn, tương ứng 9 ID chứng cứ riêng, khớp marker trong lời đáp, claim, ID và hướng cạnh, `evidence_ids`, tiêu đề, URL phiên bản và vị trí trong `evidence_json` của Neo4j. Đã xem nội dung gắn với từng phát biểu, gồm mã liên kết gốc ở ca 4. Không phát hiện phát biểu tự thêm so với snapshot trong 8 câu có đáp án. Hai câu không trả lời được vẫn tính là không đạt. Việc này không xác nhận độ chính xác ngoài thực tế của mọi cạnh.

**Kiểm tra web riêng.** Từ phiên mới trên giao diện 5174 gọi API 18010, câu 1 nhận HTTP 200 và hiển thị `gpt-6-luna - hybrid`, đủ hai nhà sáng lập và ký hiệu [1], [2]. Đây là lượt xác minh UI riêng, không cộng vào mẫu 10 ca. UI không cung cấp đầy đủ thời gian và token từng bước cho lần lặp này.

## Đối chứng trước đó ở 16K

Hai câu đếm dùng QU thật, template aggregate, Cypher tham số hóa và Neo4j thật. Chặn gửi kết quả cho model trong phép thử này. Cả hai kết xuất xác định, 0 POST AG.

| Câu hỏi | QU ms | Token vào / ra | Đối chứng độc lập | Kết quả |
|---|---:|---:|---|---|
| Có bao nhiêu tổ chức là công ty mẹ của doanh nghiệp khác? | 2.259 | 886 / 179 | Đếm đích phân biệt của SUBSIDIARY_OF giữa các tổ chức khác nhau | 124 / 124 |
| Có bao nhiêu tổ chức trong đồ thị? | 1.784 | 841 / 123 | Đếm VNBusinessEntity có nhãn Organization | 1.806 / 1.806 |

Các ca sau dùng API thật với thực thể, cạnh và trích dẫn **tổng hợp**, mock thay Neo4j. Từng ô QU hoặc AG ghi ms và token vào / ra. Mỗi ô có token tương ứng một POST hoàn tất bằng `stop`. Dấu gạch ngang là không gọi model. GET health tách riêng.

| Ca | QU | AG | Ngữ nghĩa và đáp án |
|---|---|---|---|
| Ai sáng lập ZetaDemo? | 1.614 · 905 / 136 | 1.563 · 599 / 102 | Đúng FOUNDED chiều vào, E0 |
| NovaDemo là công ty con của ZetaDemo? | 1.803 · 885 / 171 | 1.274 · 593 / 73 | Đúng SUBSIDIARY_OF chiều ra, E1 |
| Có liên hệ gì với nhau qua tối đa hai bước? | 2.287 · 854 / 233 | — | Không đạt, yêu cầu làm rõ |
| Tìm đường đi giữa hai tên trong tối đa hai bước | 2.065 · 852 / 188 | 2.281 · 868 / 120 | Chẩn đoán riêng đạt, FOUNDED và SUBSIDIARY_OF, E0 và E1 |
| CEO hiện nay | 1.703 · 880 / 149 | — | Đúng current, từ chối xác nhận đương nhiệm, E2 lịch sử |
| Hồ sơ ZetaDemo | 1.812 · 839 / 143 | 1.538 · 342 / 98 | Đúng Organization, không dựng nguồn cạnh |
| Ai sáng lập công ty đó? | 2.298 · 905 / 211 | 2.303 · 599 / 150 | Cùng phiên, giải được ZetaDemo, đúng E0 |

Chẩn đoán QU analytics riêng. PageRank top 3 nhận đúng thứ tự giảm dần, 1.929 ms, 852 / 154 token. Đường đi trung bình trong thành phần liên thông lớn nhất bị `InterpretationError/ValidationError`, 1.993 ms, 848 / 189 token. Mỗi lượt một POST có `stop`. Giữ nguyên validator.

## Kiểm tra cục bộ và web trước đợt đo 10 lượt

Snapshot `e9f449833b83ec83148811f1703c2ec4f0799719d5c87b1099e8f2bd1b38eeb3` có 2.640 nút, 2.731 cạnh. Sáu lượt cục bộ dùng draft cố định, không kết nối model, đi qua linker, planner, compiler, Neo4j và renderer. Hàm `check_view` đối chiếu ID, hướng, loại cạnh và 10/10 liên kết trích dẫn với `evidence_ids`. Năm lượt renderer fallback, một lượt thời gian xác định. Đây là đối chứng truy xuất riêng.

- John Casablancas và Alain Kittler sáng lập Elite Model Management. VinFast → SUBSIDIARY_OF → Tập đoàn Vingroup.
- Alain Kittler → FOUNDED → Elite Model Management ← SUBSIDIARY_OF ← The Society Management. Truy vấn shortestPath chỉ đọc xác nhận hai bước.
- Bốn cạnh CEO_OF của Vingroup không đủ xác nhận hiện tại. Lượt tiếp sau hồ sơ FPT Software giải đúng chủ thể và trả RWE IT Slovakia, cạnh ACQUIRED năm 2014.

Launcher khởi động riêng cổng 18010 và dùng Neo4j hiện hữu. Bản build Vite riêng ở 5174 trỏ đúng API này vì bundle mặc định dùng cổng 8000 đang chạy local. Health HTTP 200, `ready`, `neo4j=true`, `ollama_model_available=false`, context 131.072. Trình duyệt hiển thị đúng provider và model trong Cài đặt. Chat xử lý đúng tên giả không tìm thấy. PageRank trả ba nút từ snapshot đúng thứ tự gồm Sở Giao dịch Chứng khoán Hà Nội, Sở Giao dịch Chứng khoán Thành phố Hồ Chí Minh, Vietnam Airlines. Ở lần kiểm tra ban đầu chỉ đối chiếu sự tồn tại ba nút. Đợt đo chính đã tính lại PageRank từ Neo4j. Câu đường đi trung bình trả lỗi như trên.

Đã dừng cổng thử 5174 và 18010. Local 8000 vẫn `ready`. Nhánh launcher remote không gọi Ollama, có kiểm thử cô lập. Máy thật vẫn có Ollama chạy sẵn. Chưa kiểm tra cold start khi tắt hẳn Ollama.

## Chuyển cấu hình trong PowerShell

Chạy trong PowerShell mới ở máy này, sau khi lưu nội dung hội thoại cần giữ. `Stop.ps1` dừng các dịch vụ do launcher quản lý và mất phiên trong RAM. Chỉ gửi nội dung đã được phép ra ngoài khi dùng remote. Helper riêng đọc khóa từ tệp gốc, chọn đúng profile và gọi launcher trong tiến trình con. Không cần nhập khóa hoặc đặt biến bí mật trong PowerShell.

```powershell
Set-Location -LiteralPath 'F:\Project\ptmxh'
.\Stop.ps1
if ($LASTEXITCODE -ne 0) { throw 'Stop failed' }
.\.venv\Scripts\python.exe .runtime\m910\remote.py 16384
if ($LASTEXITCODE -ne 0) { throw 'Remote startup failed' }
Invoke-RestMethod http://127.0.0.1:8000/api/health | Select-Object status,provider,model,effective_context_length,academic_compliant
```

Chuyển remote sang trần 128K trên cùng máy.

```powershell
.\Stop.ps1
if ($LASTEXITCODE -ne 0) { throw 'Stop failed' }
.\.venv\Scripts\python.exe .runtime\m910\remote.py 131072
if ($LASTEXITCODE -ne 0) { throw 'Remote startup failed' }
Invoke-RestMethod http://127.0.0.1:8000/api/health | Select-Object status,provider,model,effective_context_length,academic_compliant
```

Trở lại Ollama bằng cấu hình local gốc trong PowerShell mới.

```powershell
Set-Location -LiteralPath 'F:\Project\ptmxh'
.\Stop.ps1
if ($LASTEXITCODE -ne 0) { throw 'Stop failed' }
.\Run.ps1 -NoBrowser
if ($LASTEXITCODE -ne 0) { throw 'Local startup failed' }
Invoke-RestMethod http://127.0.0.1:8000/api/health | Select-Object status,provider,model,effective_context_length,academic_compliant
```

Mở [chat](http://127.0.0.1:8000/chat) sau khi kiểm tra đúng provider, model và context. Không dùng nếu health sai. Các lệnh chuyển cổng 8000 được cung cấp để vận hành, chưa thực hiện trên phiên local đang mở.

## Tệp và kiểm thử

- `src/vnbizgraph/chatbot/config.py`, `models.py` thêm kiểm tra giới hạn metadata theo profile, mặc định tắt cho các profile cũ.
- `scripts/launcher.py` lấy cổng từ URL launcher để kiểm tra và khởi động cùng địa chỉ. Mặc định vẫn là loopback 8000.
- `tests/test_multi_provider.py` kiểm tra giới hạn, POST bị 429 và cổng launcher.
- `docs/MILESTONE_9_10_ACCEPTANCE.md`, `docs/PROGRESS.md`, `results/milestone_9_10.json` lưu phạm vi, số đo và giới hạn.
- `.runtime/m910/` bị Git bỏ qua, chỉ có trên máy này. Gồm `remote.py`, hai cặp `16384.env/json` và `131072.env/json`, `accepted.py` đo dịch vụ, `verify_snapshot.py` đối chiếu chỉ đọc, bản build thử, trạng thái launcher và số đo cục bộ. Không chứa bản sao khóa. Trên máy khác cần thiết lập lại theo [hướng dẫn provider](MULTI_PROVIDER.md) và xác minh lại endpoint.

```powershell
.\.venv\Scripts\python.exe -m pytest -q tests/test_multi_provider.py tests/test_chatbot_adapters.py --tb=short
git diff --check
git status --short
```

92 kiểm thử tập trung đã đạt ở đợt đầu. Build Vite riêng đạt. Đợt tiếp theo chỉ thêm phép đo, đối chứng và cập nhật tài liệu, không sửa mã ứng dụng hay chạy lại toàn bộ hồi quy, evaluator hoặc 48 câu. Không commit, merge, push, đổi tag hay stash. Dừng tại 9.10.
