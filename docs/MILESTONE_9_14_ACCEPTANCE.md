# Milestone 9.14 · Nghiệm thu sinh câu trả lời và hiệu năng

**CONDITIONAL PASS · 17/12/2026.** Trên development, trung vị giảm 57,0% và P95 giảm 54,3% so với 9.13. Không có hồi quy mới chặn phát hành. Độ chính xác đầu cuối vẫn là 42/48 theo tập khóa. Hai đối chứng lệch snapshot, bốn ca khác thiếu quan sát đầu cuối. Kết quả giới hạn trong các tập đã kiểm tra. Không truy cập holdout.

| Hạng mục | Kết luận | Căn cứ |
|---|---|---|
| Tiếng Việt tự nhiên | CONDITIONAL PASS | Rõ vai trò và đơn vị đếm hơn, giảm lặp. Đánh giá định tính, câu cảnh báo và tên dài vẫn có thể lặp |
| Tổng hợp chứng cứ | CONDITIONAL PASS | Đã nối các bước và gộp phần chung theo ID. Model chọn biến thể cho đường đủ điều kiện. Chưa chứng minh cải thiện nhờ SLM tự tổng hợp |
| Dữ kiện | PASS | Không thay đổi chữ ký 64 phát biểu. Bốn số đếm đúng, không phát hiện phát biểu mới thiếu nguồn |
| Trích dẫn | PASS | 60/60 đối chiếu được với cạnh và bản sửa đổi tương ứng |
| Giải thích nhiều bước | PASS | 8/8 đúng thứ tự, bảo toàn hướng và phân biệt phần minh họa với phần truy xuất |
| Hiệu năng | PASS | Cả lượt ấm có kiểm soát và development đều giảm trung vị và P95. Chưa có đối chứng lạnh cân bằng |
| Tương thích hồi quy | PASS | Giữ đủ 765 ca backend cũ, không giảm chỉ số phát triển, evaluator lịch sử và frontend đạt |

**Sẵn sàng tích hợp Entity Profile** ở mốc kế tiếp bằng triển khai sẵn có của đồng đội, sau đó nghiệm thu toàn hệ thống. Chưa hợp nhất, chưa thiết kế lại tính năng. Không thay QU, truy xuất, mô hình, cấu hình mặc định, đồ thị hay phép tính metric.

## Nền đã khóa

Ngày nghiệm thu 17/12/2026, nhánh `integration/v2`. [Mốc 9.13](MILESTONE_9_13_ACCEPTANCE.md) tại `fa5b86d3f32ae371a95a6d85a2591492a050248c`, tag có chú thích `backend-v2-semantic-remediation`. Đã xác nhận lại tag trỏ đúng HEAD trước nghiệm thu. Bundle `F:\Project\backups\VN-BizGraph-v2-Semantic-Remediation.bundle` đã qua `git bundle verify`, đủ lịch sử và 23 refs, SHA-256 `04AE5B73FC1C971CF81372BF13518F1BC9CF9181391FEF96765437B22A62E756`. Giữ nguyên bản này và stash. Hai tệp XML trong checkpoint 9.13 đã thay tên máy bằng local, không thay kết quả.

## Kiến trúc và giới hạn của SLM

| Quyết định | 9.13 | 9.14 trong dịch vụ hội thoại và API |
|---|---|---|
| Nguồn dữ kiện | Neo4j, thời gian, nguồn đã chọn và snapshot | Giữ nguyên. Kiểm thêm liên kết ID đánh giá thời gian, chứng cứ, loại và chiều từng cạnh so với plan |
| Định danh, quan hệ trực tiếp, danh sách, chuỗi có kiểu | Nếu đủ ngữ cảnh, gọi model chọn câu cho một bản ghi hoặc đường đầu tiên. Phần còn lại do mã dựng | Dựng trực tiếp, thống nhất cách đặt chủ ngữ ở các nhánh. Khi đi từ công ty con sang mẹ có thể nêu công ty mẹ trước |
| Đếm, trạng thái dừng, bất định, analytics | Dựng từ dữ liệu cấu trúc | Giữ cơ chế. Thay thuật ngữ đầu nguồn, đầu đích bằng vai trò và tên neo khi xác định được. Nêu nghĩa và phạm vi metric |
| Đường mở, nút chung | Model chọn các câu đã duyệt cho một đường | Chỉ dùng khi có ít nhất hai bước đủ ngữ cảnh và có lựa chọn. Ghi rõ trung gian, gộp tiền tố đủ điều kiện, công khai độ bao phủ |
| Lỗi sinh | Từ chối câu ngoài enum và dùng câu gốc | Giữ kiểm tra trường, trùng khóa, stop, token và câu hợp lệ. Ghi nguyên nhân dự phòng đã lọc khi bật trace |

**Giới hạn thực tế.** SLM hiểu câu hỏi và đề xuất cấu trúc trước truy xuất. Sau truy xuất, SLM có thể chọn cách đặt chủ ngữ hoặc cách nói ngược chiều cùng nghĩa. SLM không được tạo sự kiện, tự nối hai tên, tự đổi mốc thời gian hay chọn nguồn ngoài tập đã kiểm tra. Không có lời gọi chấm bằng model. Cải thiện tổng hợp nhiều sự kiện đến từ việc dựng câu có kiểm soát bằng ID. Chưa có bằng chứng rằng cho phép sinh tự do sẽ cải thiện chất lượng mà vẫn đạt mức bảo vệ này.

Hợp đồng [ARCHITECTURE](ARCHITECTURE.md) giữ chế độ mặc định của `GraphRAGOrchestrator.answer` cho bên gọi trực tiếp. Bộ kiểm thử live cũ gọi trực tiếp và yêu cầu `model` hoặc `hybrid` với validation thành công cho đường hoặc metadata đủ điều kiện. Chỉ số đó đo việc có dùng model. Đánh giá dịch vụ chính dùng `ChatbotService.ask` với chính sách chọn lọc. Không sửa evaluator để cho phép một kết quả xác định được tính là lượt model.

Chứng cứ được chọn và đóng gói như trước. Duyệt đúng thứ tự đường đã trả. Gộp khi cặp nút có thứ tự và toàn bộ claim trùng nhau, gồm ID cạnh, ID nguồn, thời gian và quy thuộc chủ thể. Tên giống nhau hoặc đi ngược cùng cạnh không đủ điều kiện gộp. Các nhánh giữ marker riêng. Mỗi đường hoàn chỉnh cần đủ từng bước. Không đổi giới hạn truy xuất hay tăng ngân sách. Câu tiếp lời dùng tên sau giải tham chiếu để người đọc có thể kiểm tra chủ thể, không lấy câu trả lời trước làm nguồn mới.

## Vì sao độ trễ từng tăng

Dữ liệu gốc [9.8](../results/ag98_final_trace.json) và [9.13](../results/remediation_913_trace.json) có 49 lượt mỗi lần. Cùng model và context, 49 request QU, 38 request AG, cùng 61.881 token vào. Tổng thời gian QU giảm 173,364 → 163,271 giây. AG tăng 86,342 → 187,906 giây, đóng gói tăng 5,422 → 7,402 giây, planner giảm 0,057 → 0,043 giây và truy xuất giảm 0,248 → 0,150 giây. Chênh lệch tập trung ở giai đoạn AG. Hai trace cũ thiếu thời gian tải, đánh giá prompt, giải mã và thông tin cache từng request, nên không thể quy chính xác mức tăng 40,4% cho một cơ chế.

**Phép đo bổ sung.** Dùng lại [trước](../results/ag914_before.json) và [sau](../results/ag914_after.json) từ ngày 16/12. Năm câu cùng thứ tự rồi đảo ngược, mỗi lượt một phiên độc lập. Bao gồm một quan hệ đơn, danh sách, chuỗi có kiểu, tìm đường và đếm. Cả 10 cặp cùng câu, chữ ký dữ kiện, đường được thể hiện, ID dẫn nguồn và trạng thái. Qwen3 4B Instruct local ở 16.384 token. Không đổi context remote 131.072, không gọi remote.

- Lượt đầu bản cũ không có model trong /api/ps. QU cần 21,806 giây để tải và toàn lượt mất 32,599 giây. Bản mới bắt đầu với model đã nạp. Không so hai lần đầu như một thử nghiệm lạnh cân bằng. Không buộc dỡ model.
- Cùng prompt AG 2.883 token của câu chuỗi ở bản cũ, đánh giá prompt mất 14.109 → 33 ms, giải mã 2.121 → 2.089 ms, tải 6 → 8 ms. Câu danh sách có 1.115 token, đánh giá prompt 5.129 → 28 ms. Kết quả phù hợp với tái sử dụng ngữ cảnh. Không có bộ đếm cache hit để xác nhận từng lần. Lần gọi đầu vào prompt dài vẫn có thể đắt khi model đã ở trong bộ nhớ.
- Dung lượng runtime báo 5.417.384.015 byte, trong đó 4.295.250.410 byte VRAM, cùng digest trước và sau. Một lần lấy mẫu GTX 1660 SUPER ghi GPU 50%, dùng 5.507/6.144 MiB toàn thiết bị. Không phân bổ được thời gian CPU và GPU cho từng phép tính từ các số này.
- Cửa sổ và ngân sách không phải nguyên nhân đã chứng minh. Câu dài nhất ở lượt development 9.13 đưa 3.661 token vào AG. Không giảm nguồn, không cache câu trả lời và không bỏ bước đóng gói để tăng tốc.

### So sánh có kiểm soát khi đã nạp model

Dùng năm lượt đảo thứ tự ở mỗi bản. Số liệu tính bằng ms, P95 theo thứ hạng gần nhất làm tròn lên nên là cực đại với n = 5. Giai đoạn có thể lồng nhau. Tổng chi phí ngoài HTTP suy luận gồm xử lý ứng dụng, tokenizer và cơ sở dữ liệu.

| Giai đoạn | Trung vị trước → sau | P95 trước → sau |
|---|---:|---:|
| Đầu cuối | 4.885,64 → 3.718,38 | 6.006,09 → 5.037,21 |
| QU | 3.564,54 → 3.391,50 | 3.606,52 → 3.602,08 |
| AG | 1.326,95 → 0,22 | 2.256,84 → 1.385,87 |
| Truy xuất | 3,05 → 4,05 | 5,31 → 224,61 |
| Tập hợp chứng cứ | 2,45 → 3,15 | 4,24 → 4,65 |
| Đóng gói | 143,53 → 107,99 | 189,82 → 177,15 |
| Tuần tự hóa JSON trong context | 0,16 → 0,17 | 0,46 → 0,58 |
| AG ngoài adapter, gồm dựng và xác thực | 0,31 → 0,22 | 0,43 → 0,61 |
| Ngoài HTTP suy luận | 210,55 → 213,86 | 291,81 → 485,28 |

Trung vị đầu cuối giảm 23,9%. Tổng tiết kiệm 5.280 ms, trong đó 4.397 ms là chi phí adapter AG trước đây của ba lượt được bỏ, tương đương khoảng 83% chênh lệch quan sát. Đây là phân rã thời gian, không phải ước lượng nhân quả độc lập. Câu tìm đường vẫn gọi SLM. Một lượt truy xuất tăng tới 225 ms, chưa đủ dữ liệu kết luận xu hướng. Đo riêng phép ghi plan khi tắt và bật chẩn đoán ngoài lượt trả lời cho trung vị dưới 0,001 ms và dưới 0,024 ms. Không ngoại suy sang toàn bộ trace.

Trên năm lượt ấm, QU giữ 5 request, 2.392 token vào, 581 → 550 token ra. AG giảm 4 → 1 request, 5.785 → 1.055 token vào, 177 → 48 token ra. Trên cả 10 lượt, tổng số gọi giảm 18 → 12. Đo riêng từng pha tải, xử lý prompt và sinh token trong [kết quả hiệu năng](../results/ag914_performance.json).

Trung vị/P95 của Ollama trong lượt ấm, đơn vị ms. Ba cột phân tách chi phí bên trong lần gọi. Mẫu AG sau chỉ còn một đường mở, nên không thể suy ra tốc độ giải mã đã thay đổi.

| Pha | n | Tải | Đánh giá prompt | Sinh token |
|---|---:|---:|---:|---:|
| QU trước | 5 | 7,09/24,83 | 312,69/480,69 | 2.980,90/3.474,73 |
| QU sau | 5 | 6,72/14,04 | 301,78/511,86 | 2.899,56/3.248,07 |
| AG trước | 4 | 6,94/12,02 | 27,83/33,27 | 1.298,52/2.088,90 |
| AG sau | 1 | 12,99/12,99 | 26,74/26,74 | 1.274,45/1.274,45 |

## Development khóa 48 ca

Chạy đúng một lần lúc 14:37 giờ Việt Nam, 17/12. Dùng [kết quả 9.14](../results/ag914_development.json), [trace](../results/ag914_trace.json) và [kết quả 9.13](../results/remediation_913_development.json). Cùng cấu hình Qwen3 4B Instruct local 16.384, fixture và evaluator khóa. Trường revision ghi HEAD nền `fa5b86d` trước khi commit. Hash các tệp kiểm tra khớp trace và `source_unchanged=true`. Không trộn hai ca lỗi đối chứng vào thời gian phản hồi. 46 câu có kết quả, ba lượt dẫn nhập tạo thành 49 lượt thực thi.

| Chỉ số | 9.13 | 9.14 | Mẫu quan sát 9.14 |
|---|---:|---:|---:|
| Khớp ngữ nghĩa | 45/48 | 45/48 | 45/45 |
| Truy xuất | 46/48 | 46/48 | 46/46 |
| Đầu cuối | 42/48 | 42/48 | 42/42 |
| Liên kết thực thể | 43/43 | 43/43 | 43 |
| Chiều quan hệ | 40/40 | 40/40 | 40 |
| Thứ tự nhiều bước | 8/8 | 8/8 | 8 |
| Thời gian | 41/41 | 41/41 | 41 |
| Dẫn nguồn | 60/60 | 60/60 | 60 |
| Kế hoạch không hợp lệ đã chạy | 0 | 0 | 43 lượt biên dịch gồm các lượt dẫn nhập |

- Evaluator kết thúc mã 2 theo trace, PowerShell báo lỗi. SD001 và SD042 về Emotiv vẫn có một đường FOUNDED trong đối chứng và hai đường khi đọc Neo4j. Hai ca dừng trước trả lời, không tính đạt. Không sửa đối chứng hay snapshot.
- SD036 thiếu thông tin `degree_definition` cho phép chấm xếp hạng. SD010 nêu chưa rõ phạm vi mua lại, SD037 và SD039 nhắc phạm vi năm. Các câu này phù hợp với giới hạn của chứng cứ khi đọc lại, vẫn để trống điểm cần đánh giá độc lập. 41 thành công và một trường hợp từ chối đúng kỳ vọng tạo thành 42 ca đạt. Số lượt khớp đề cập thô vẫn chỉ 33/43, phân biệt với liên kết sau xử lý.
- [Đối chiếu tự động](../results/ag914_grounding.json) không có sai khác ở các điều kiện đã kiểm trên 46 cặp. 18 câu đổi văn bản. Giữ nguyên 52 đường truy xuất được trình bày, gồm hai đường chưa chắc chắn, cùng 42 thông báo giới hạn hoặc điều kiện. Toàn bộ 60 lần dẫn nguồn khớp. Bốn phát biểu số khớp kết quả đếm và đối chứng truy xuất. Scorer xác nhận căn cứ và không có phát biểu thiếu hỗ trợ ở 43/43 ca chấm được, không có cờ vi phạm ở 46 câu.

### Thời gian trên development

Đơn vị ms. Thời gian đầu cuối tính trên từng ca có lượt thực thi, gồm ngữ cảnh đi trước nếu có. Thời gian từng pha tính theo lượt. Không cộng các trung vị. Không phân loại đợt này như thử nghiệm ấm hoặc lạnh vì không có số liệu tải từng request trong trace.

| Pha | n | Trung vị 9.13 → 9.14 | P95 9.13 → 9.14 |
|---|---:|---:|---:|
| Đầu cuối | 46 | 7.702,57 → 3.312,73 | 13.553,65 → 6.195,00 |
| QU | 49 | 3.280,94 → 3.102,81 | 3.879,92 → 3.881,37 |
| Liên kết | 49 | 0,67 → 1,57 | 0,95 → 9,43 |
| Lập kế hoạch | 49 | 0,40 → 1,18 | 1,18 → 11,36 |
| Biên dịch | 49 | 0,11 → 0,25 | 0,17 → 1,26 |
| Truy xuất | 43 | 2,96 → 12,61 | 8,31 → 142,45 |
| Đóng gói | 49 | 152,44 → 127,94 | 208,02 → 190,56 |
| AG | 49 | 3.120,41 → 0,29 | 9.213,22 → 1,75 |

Tổng thời gian AG giảm 187,906 → 0,023 giây khi bỏ 38 lượt gọi. QU giảm 163,271 → 153,673 giây. Truy xuất tăng 0,150 → 1,776 giây, P95 cao hơn rõ rệt. Chưa xác định nguyên nhân biến động này trên một lần chạy. Chi phí còn lại chủ yếu ở QU. Không suy rộng mức giảm sang tập nhiều câu hỏi tìm đường mở.

| Giai đoạn | Lượt gọi 9.13 → 9.14 | Token vào | Token ra |
|---|---:|---:|---:|
| QU | 49 → 49 | 23.319 → 23.319 | 5.456 → 5.366 |
| AG | 38 → 0 | 38.562 → 0 | 1.664 → 0 |
| Tổng | 87 → 49 | 61.881 → 23.319 | 7.120 → 5.366 |

Trên 46 câu cuối, 9.13 có 11 xác định, 30 model, 5 kết hợp. 9.14 có 46 xác định, 0 model và 0 kết hợp. Không có fallback ở cả hai bản. Phân bố trên 10 lượt đo riêng là 2/4/4 → 8/2/0 theo cùng thứ tự, cũng không có fallback. Bỏ qua AG theo chính sách khác với thử gọi rồi gặp lỗi. Tập development giảm 43,7% lượt gọi, 62,3% token vào và 24,6% token ra.

## Kiểm tra kỹ thuật

- Giữ kết quả trên cùng mã production trước gián đoạn. 288 ca tập trung ngoại tuyến đạt, một ca dành cho Neo4j không bật trong đợt này. Hai ca tích hợp có Neo4j và Ollama đạt riêng, gồm tiếp lời và phép đếm. Không cộng các lượt này vào kết quả toàn suite.
- [Hồi quy backend](../results/ag914_backend.xml) bật live local, 784/784 trong 505,14 giây, không skip. Đối chiếu từng tên với XML 9.13 giữ đủ 765 ca cũ và thêm đúng 19 ca trong `tests/test_ag914.py`. Cảnh báo StarletteDeprecationWarning liên quan httpx trong TestClient. Không đổi dependency.
- [Evaluator lịch sử](../results/ag914_historical.xml) chạy tách, đạt 29/29 trên năm tệp khớp SHA-256. Chỉ ẩn tên máy ở hai tệp XML mới.
- Frontend đạt 28/28 trong sáu tệp. TypeScript `tsc -b` và production build Vite thành công, 3.306 module. Không sửa frontend. Không kiểm tra giao diện trực quan.
- Bảy biến thể đối kháng ép model trả câu bịa, sai số, sai marker, đảo chiều, đổi tên, mất năm hoặc suy diễn nguyên nhân đều bị bác với `ungrounded_clause`. Cả bảy quay về hai claim đúng chiều và nguồn, không gọi lần hai. Các ca khác kiểm tra thiếu chứng cứ, ID thời gian lệch, sai loại hoặc chiều theo plan, trùng thực thể, giới hạn hàng, nguồn mâu thuẫn, sự kiện chưa đủ thời gian và giới hạn đường minh họa. Đây là kiểm thử lỗi chủ động, tách khỏi tỷ lệ dự phòng khi chạy thật.

## Cách đọc kết quả chất lượng

1. **Kiểm tra tự động trên development.** Giữ scorer khóa và xác minh hash. Đối chiếu từng ca có quan sát giữa hai lần chạy về ngữ nghĩa, đường, đơn vị và số đếm, toàn bộ chữ ký claim trừ cách viết, nguồn, thời gian, cảnh báo và độ bao phủ. Đọc lại từng cạnh theo ID từ Neo4j. Kiểm tra cặp ID có thứ tự, tên hai đầu, loại, năm khi có, ID chứng cứ, trích đoạn gốc không rỗng, tiêu đề, trang, bản sửa đổi, URL, locator, method và marker. Đúng với snapshot không chứng nhận sự thật ngoài đời.
2. **Rubric cũ.** Giữ nguyên `check_answer` và kiểm tra bổ sung `audit` của 9.8. Các điều kiện chuỗi, ngưỡng dẫn nguồn và yêu cầu không có cảnh báo trong văn bản chỉ được báo theo rubric. Không xóa cảnh báo bắt buộc và không tạo nguồn cạnh giả cho metadata. Không dùng tỷ lệ này làm điểm ngôn ngữ.
3. **Đánh giá diễn đạt.** Đọc cặp câu thực tế để xét trọng tâm, chủ thể, tính liên tục, từ kỹ thuật thừa, lặp cụm hoặc marker, độ rõ đường suy luận và mức chắc chắn. Không cộng điểm chỉ vì khớp một cách viết. Chưa có chấm mù độc lập hoặc khảo sát người dùng. Không dùng model sinh câu làm giám khảo.

### Đối chiếu bổ sung với 9.8

[Kết quả từng câu](../results/ag914_quality_comparison.json) dùng lại đầu ra QU đã xác thực của 9.8, truy vấn lại graph và chạy chính sách AG của dịch vụ. Đây là phép so sánh sau QU, không cộng vào benchmark. Bản cũ đạt 4/12 theo rubric gốc và 14/15 theo kiểm tra bổ sung. Q10 cũ dừng ở `stage_error`, không có đầu vào hợp lệ để phát lại. Không bổ sung giả định cho Q10.

Trên phần chung, rubric gốc đạt **4/11 → 4/11**, kiểm tra bổ sung đạt **14/14 → 14/14**. Cả 14 cặp giữ nguyên dữ kiện và nguồn. Q01 vướng kiểm tra trích dẫn và claim của metadata. Q02, Q03, Q06, Q07, Q08 và Q09 vướng điều kiện không có cảnh báo. Q07 còn đổi từ `success` sang `resource_limit` vì chỉ minh họa hai đường. Báo nguyên kết quả chấm, đồng thời coi việc giữ cảnh báo là cần thiết khi đánh giá ngôn ngữ.

12 câu dựng trực tiếp, Q07 kết hợp, P01 dùng model, không có dự phòng. Hai ca sau xác nhận có thể dùng model với các biến thể đã duyệt. Dòng giới thiệu, gộp phần chung và điều kiện về số đường đều do mã dựng. Không có phép chấm cho thấy riêng model viết hay hơn.

### Trích đoạn thực tế và nhận xét

Các dòng dưới lấy từ hai bản development 9.13 và 9.14, trừ P2 từ chẩn đoán 9.13 và Q07, P01 từ phép so sánh 9.8. Rút gọn các dòng cảnh báo giống nhau trong bảng. Bản đầy đủ nằm trong JSON. Dấu ngoặc vuông là số nguồn trong từng câu.

| Trường hợp | Trước | Sau |
|---|---|---|
| SD005 · Chức vụ | Lưu Phước Sang có quan hệ PRESIDENT_OF hướng tới Hãng phim Phước Sang (tại thời điểm nguồn ghi nhận) [1]. | Lưu Phước Sang giữ chức President tại Hãng phim Phước Sang (tại thời điểm nguồn ghi nhận) [1]. |
| SD034 · Đếm | Trong đồ thị có 3 thực thể ở đầu nguồn khác nhau (Tập đoàn Novaland) phù hợp với truy vấn. | Đồ thị ghi nhận 3 người khác nhau là thành viên hội đồng quản trị của Tập đoàn Novaland. |
| SD030 · Hai bước | Công ty Điện Lực Củ Chi là công ty con của Tổng công ty Điện lực Thành phố Hồ Chí Minh [1]. Tổng công ty Điện lực Thành phố Hồ Chí Minh là công ty con của Tập đoàn Điện lực Việt Nam [2]. | Công ty mẹ của Công ty Điện Lực Củ Chi là Tổng công ty Điện lực Thành phố Hồ Chí Minh [1]. Công ty mẹ của Tổng công ty Điện lực Thành phố Hồ Chí Minh là Tập đoàn Điện lực Việt Nam [2]. |
| SD038 · Năm | VinES sáp nhập vào VinFast vào năm 2023 [1]. | VinES sáp nhập vào VinFast năm 2023 [1]. |
| P2 · Mạng | Trong thành phần liên thông lớn nhất (1562 nút), đường đi ngắn nhất trung bình dài 4,704 bước. | Trong thành phần liên thông lớn nhất (1562 nút), đường đi ngắn nhất trung bình dài 4,704 bước. Mỗi bước nối hai nút kề nhau, không xét chiều. Giá trị trung bình chỉ tính các cặp nút trong thành phần này. |
| SD040 · Thiếu chứng cứ hiện tại | Chứng cứ về thời điểm chưa đủ để xác nhận quan hệ vẫn còn hiệu lực hiện nay. | Chứng cứ về thời điểm chưa đủ để xác nhận quan hệ vẫn còn hiệu lực hiện nay. |
| SD041 · “Công ty đó đã sáp nhập vào doanh nghiệp nào?” | VinES sáp nhập vào VinFast vào năm 2023 [1]. | VinES sáp nhập vào VinFast năm 2023 [1]. |
| P01 · Đường mở | Alain Kittler sáng lập Elite Model Management [1]. Elite Model Management là công ty mẹ của The Society Management [2]. | Đường đi qua Elite Model Management.<br>Alain Kittler sáng lập Elite Model Management [1]. Elite Model Management là công ty mẹ của The Society Management [2]. |

SD005 giữ đúng tên chức danh trong câu hỏi. SD034 nêu đơn vị đếm và vai trò. SD030 bám sát câu hỏi tìm công ty mẹ, hai cạnh vẫn đi từ con tới mẹ. SD040 vẫn hiển thị hai ứng viên với giới hạn thời gian, không chọn một người giữ chức hiện nay. SD041 xác định được VinES. SD043 cũng giải “doanh nghiệp đó” thành FPT Shop ở cả hai bản. P2 giữ nguyên giá trị, phạm vi và dòng nguồn snapshot tổng hợp nhiều thời điểm.

**Q07 trước** (hai đường qua cùng nút)

~~~text
Bách Hóa Xanh là công ty con của Tập đoàn Thế Giới Di Động [1]. Nguyễn Đức Tài giữ chức chủ tịch của Tập đoàn Thế Giới Di Động (tại thời điểm nguồn ghi nhận) [2].
Bách Hóa Xanh là công ty con của Tập đoàn Thế Giới Di Động [1]. Nguyễn Đức Tài sáng lập Tập đoàn Thế Giới Di Động [3].
~~~

**Q07 sau**

~~~text
Bách Hóa Xanh là công ty con của Tập đoàn Thế Giới Di Động [1].
  Nguyễn Đức Tài giữ chức chủ tịch của Tập đoàn Thế Giới Di Động (tại thời điểm nguồn ghi nhận) [2].
  Nguyễn Đức Tài sáng lập Tập đoàn Thế Giới Di Động [3].
~~~

Chỉ cạnh đầu chung được nêu một lần. Chủ tịch và sáng lập vẫn tách riêng. Câu đầy đủ nêu “Truy xuất 17 đường, đủ căn cứ cho 17 đường, đưa 17 đường vào ngữ cảnh và minh họa 2 đường có dẫn nguồn.” Con số 17 mô tả kết quả truy xuất trong phạm vi đã xét. Không khẳng định tổng số đường trên toàn đồ thị khi không có phép đếm đầy đủ. Nếu truy xuất chạm giới hạn hàng, phải giữ cảnh báo ngay cả khi đã trình bày hết phần nhận được.

## Danh mục thay đổi

| Nhóm | Tệp |
|---|---|
| Sửa production | `src/vnbizgraph/chatbot/answers.py`, `src/vnbizgraph/chatbot/analytics.py`, `src/vnbizgraph/chatbot/orchestrator.py`, `src/vnbizgraph/chatbot/service.py` |
| Thêm kiểm thử và phép đo | `tests/test_ag914.py`, `scripts/profile_ag914.py`, `scripts/verify_ag914.py` |
| Sửa tài liệu | `docs/ARCHITECTURE.md`, `docs/PROGRESS.md` |
| Thêm tài liệu | `docs/MILESTONE_9_14_ACCEPTANCE.md` |
| Thêm kết quả | `results/ag914_before.json`, `results/ag914_after.json`, `results/ag914_backend.xml`, `results/ag914_historical.xml`, `results/ag914_development.json`, `results/ag914_trace.json`, `results/ag914_performance.json`, `results/ag914_quality_comparison.json`, `results/ag914_grounding.json` |

## Lệnh tái lập

PowerShell tại gốc repo, môi trường local đã có Neo4j và Ollama. Lệnh kiểm tra trên bản lưu không gọi model.

~~~powershell
$env:PYTHONUTF8 = '1'
$env:PYTHONPATH = 'src;.'
$env:VNBIZGRAPH_IGNORE_DOTENV = '1'
$env:VNBIZGRAPH_CONFIG_FILE = $null
$py = '.\.venv\Scripts\python.exe'
& $py -c "from scripts.verify_ag914 import samples,stage_summary; print(samples()['after']['warm']); print(stage_summary('ag914'))"
& $py -m pytest -q tests/test_ag914.py --tb=short
npm.cmd --prefix frontend run typecheck
npm.cmd --prefix frontend test -- --maxWorkers=1
npm.cmd --prefix frontend run build
~~~

Các lệnh bên dưới ghi lại quy trình đã chạy. Chỉ tái lập trong thư mục thử có tên đầu ra còn trống, giữ nguyên tệp lịch sử. Lệnh đầu đã dùng trên mã 9.13 với script đo mới trước khi sửa. Các lệnh còn lại dùng bản cuối. Không chạy lại development để tổng hợp báo cáo.

~~~powershell
$env:CHATBOT_LIVE_TESTS = '1'
& $py -m scripts.profile_ag914 --output results/ag914_before.json
& $py -m pytest -q tests/test_remediation_913.py::test_snapshot_read_only tests/test_chatbot_service_live.py::test_live_followup_and_aggregation --tb=short
& $py -m scripts.profile_ag914 --output results/ag914_after.json
& $py -m pytest -q tests --ignore=tests/test_semantic_evaluation.py --tb=short -ra --basetemp=.pytest_cache/ag914-final --junitxml=results/ag914_backend.xml
& $py -m scripts.run_qu_acceptance historical --output results/ag914_historical.xml
& $py -m scripts.run_qu_acceptance development --output results/ag914_development.json
& $py -m scripts.verify_ag914 quality
& $py -m scripts.verify_ag914 compare
~~~
