# Milestone 9.11 · So sánh Qwen3 4B Instruct và GPT-6 Luna trên GraphRAG

Ngày 16/12/2026 · `integration/v2` · checkpoint `68b6622` · protocol 1.1 · development đã khóa.

**Kết luận.** Luna cho bản nháp tốt hơn trên nhiều trường và giảm 23,54% trung vị thời gian đầu cuối. Lợi thế ở bản nháp không chuyển thành điểm đầu cuối cao hơn. Qwen đạt 42/48, Luna 41/48. Chỉ SD011 đổi phán quyết. Hai bản đều trả lời đúng VinFast và năm 2023 ở ca này, nhưng Luna để nhãn đích quá rộng. Không có bằng chứng cải thiện độ đúng của AG. Tiếp tục dùng Qwen cho cấu hình học thuật.

## 1. Thiết kế và tính tương đương

- Chạy **một lần** remote bằng `gpt-6-luna` qua OpenCode Go. Dùng đúng [48 câu](../tests/fixtures/semantic_development.json), cùng thứ tự, prefix và nhóm đã khóa trong [manifest](../results/semantic_v2_manifest.json). Không chạy lại lỗi, không thêm câu ngoài tập, không chạy holdout hay stress test. Chỉ gửi nội dung thử và chứng cứ công khai cần thiết. Đối chứng, scorer và lời giải tham chiếu xử lý cục bộ.
- Tái sử dụng [kết quả Qwen 9.8](../results/ag98_final_development.json) và [trace](../results/ag98_final_trace.json). Báo cáo cũ ghi HEAD `16d67a3` do lần đo khi tích hợp chưa commit. Đối chiếu bằng SHA-256 của cây thực đo. 24/27 tệp trùng trực tiếp, 3 tệp còn lại khớp blob tại `68b6622`. Diff 9.10 chỉ bổ sung kiểm tra metadata riêng cho remote trong config và adapter, cùng cách lấy cổng launcher. Không ảnh hưởng đường chạy Qwen. Cả ba hash evaluator, reference, scorer trùng. Các hàm hỗ trợ chấm, fixture, manifest và hai tệp network metrics không đổi. Không chạy lại model local.
- `load_split` xác minh hash fixture `2175d51a8a68e9f79b7f95d46f1a2fb44d370759f95a3ac08f81289a2629c696`, cùng năm tệp snapshot. Đối chiếu Neo4j trước và sau, 2.640 nút và 2.731 cạnh cùng snapshot `e9f449833b83ec83148811f1703c2ec4f0799719d5c87b1099e8f2bd1b38eeb3`. Các sai lệch với hai **reference** Emotiv đã tồn tại ở 9.8.
- Remote dùng `.runtime/mp911/benchmark.env` riêng, 16.384 token như local. Giữ QU/AG/phụ lần lượt 1.024/512/1.024 token đầu ra, biên 128, trần vào 15.232/15.744/15.232, memory 6.144, 16 lượt, 4 hop, 100 kết quả, timeout 120 giây, một retry theo cấu hình. Giữ `SNAPSHOT_ANALYTICS_ANSWERS=false` theo nhánh đã quan sát ở 9.8. Runtime remote thường vẫn 131.072, Ollama 16.384. Không sửa `.env`.
- Ollama dùng generate/chat, `format`, `num_ctx`, `num_predict` và temperature 0,1 cho QU, 0 cho AG. Remote dùng Chat Completions, một user message cho QU, JSON Schema strict yêu cầu cả trường nullable, `max_tokens`, mã phiên và bỏ temperature theo profile 9.10. Remote kiểm tra theo byte JSON và dự phòng khung, Ollama có tokenizer local. Remote chỉ retry GET, không lặp POST sinh. QU/AG giữ prompt nghiệp vụ và validator. Khác tokenizer, chi phí schema, reasoning và chính sách lấy mẫu là các yếu tố đi kèm provider. Không tách được tác động thuần của số tham số. [OpenAI](https://developers.openai.com/api/docs/models/gpt-6-luna) và metadata gateway chưa xác minh tổng tham số Luna. Remote chỉ là cấu hình thử nghiệm với enforcement tắt. Không kết luận Luna lớn hơn hoặc đạt ≤9B.
- Dùng `evaluate_semantic_understanding.main` chế độ `once`. Lớp đo riêng thay bộ đếm HTTP chỉ hiểu Ollama và ghi thời gian trên trace. Giữ nguyên scorer, kiểm tra tham chiếu, xử lý lỗi và kết quả `summarize`. Trường `accounting_status` gốc của remote vẫn là `unobserved` do điều kiện provider trong evaluator. [Hiệu năng](../results/mp911_performance.json) cộng trực tiếp các request từ `turns[].model_calls`. Không giả danh Ollama. Kết quả gốc của cả hai bên đều có mã thoát 2 vì hai đối chứng lệch.

## 2. Kết quả theo scorer khóa

| Chỉ số | Qwen / 48 | Luna / 48 | Qwen / 46 chung | Luna / 46 chung |
|---|---:|---:|---:|---:|
| Khớp đủ ngữ nghĩa | 45 | 44 | 45 | 44 |
| Truy xuất hoặc dừng đúng | 46 | 46 | 46 | 46 |
| Câu trả lời có căn cứ được xác nhận | 43 | 43 | 43 | 43 |
| Đầu cuối | 42 | 41 | 42 | 41 |

46 ca chung có lượt chatbot ở cả hai bên. Hai ca không có lượt model vẫn giữ trong mẫu 48. Trong 46 ca có 4 phán quyết đầu cuối chưa xác định. Nếu chỉ xét **42 ca có phán quyết pass/fail ở cả hai bên**, Qwen đạt 42/42 và Luna 41/42. Không đổi mẫu chính. Sáu ca chưa xác định của mỗi bên gồm hai lỗi đối chứng, một thiếu trường quan sát và ba yêu cầu duyệt văn bản. Qwen không có fail xác định, Luna có một.

| Trường áp dụng và quan sát được | Qwen | Luna |
|---|---:|---:|
| Intent sau diễn giải | 46/46 | 46/46 |
| Loại quan hệ | 41/41 | 41/41 |
| Liên kết thực thể | 43/43 | 43/43 |
| Chiều | 40/40 | 40/40 |
| Kế hoạch có thứ tự, số bước và nhãn đích | 40/40 | 39/40 |
| Riêng nhóm multi-hop | 8/8 | 8/8 |
| Ràng buộc thời gian | 41/41 | 41/41 |
| Aggregation và đơn vị theo scorer | 43/43 | 43/43 |
| Ranking | 1/1, thiếu 1 | 1/1, thiếu 1 |
| Câu làm rõ | 2/2 | 2/2 |
| Hội thoại có tiền cảnh đúng và đạt đầu cuối | 3/3, thiếu 1 | 3/3, thiếu 1 |
| Kế hoạch sai trong các lượt biên dịch | 0/43 | 0/43 |

SD041, SD043 và SD044 giải đúng lần lượt VinES, FPT Shop và Touliver. SD042 bị chặn trước cả tiền cảnh. SD045 hỏi lại công ty mẹ hay cá nhân điều hành, SD046 phân biệt CEO và chủ tịch HĐQT. SD035–036 yêu cầu **trì hoãn** analytics theo fixture, không đo độ đúng của bảng xếp hạng tính được. SD035 đạt mục tiêu đó. SD036 thiếu quan sát cho định nghĩa bậc.

## 3. Model tự hiểu đến đâu

So sánh bổ sung trên draft chính của lượt được chấm, không tính prefix lần thứ hai. Đối chiếu mười trường có thể biểu diễn chung gồm intent, chuỗi tên chuẩn hóa, tập loại quan hệ, hops, nhãn đích, phép tổng hợp, chiều xếp hạng, limit, metric và thời gian theo mode/năm. Với xếp hạng toàn đồ thị, nhãn null tương ứng VNBusinessEntity. Không ép draft biểu diễn ID liên kết, chiều cạnh hoặc thứ tự lặp mà schema không có. Những phần này do planner và scorer kiểm sau. Đây là phép chẩn đoán riêng, không cộng vào điểm khóa.

| Trong 46 lượt cuối | Qwen | Luna |
|---|---:|---:|
| Đúng ngay cả 10 trường và giữ đúng | 23 | 31 |
| Có sai khác, sau tinh chỉnh và chuẩn hóa khớp đủ | 23 | 14 |
| Đúng ban đầu rồi sai | 0 | 0 |
| Còn sai sau tinh chỉnh | 0 | 1 |
| Thiếu quan sát ngoài mẫu chung | 2 | 2 |

| Trường | Qwen draft → sau QU | Luna draft → sau QU |
|---|---:|---:|
| Intent | 36 → 46 | 44 → 46 |
| Tên, chỉ 43 ca có tên kỳ vọng | 32 → 43 | 40 → 43 |
| Tập loại quan hệ, kể cả tập rỗng | 41 → 46 | 46 → 46 |
| Số bước | 37 → 46 | 43 → 46 |
| Nhãn đích | 43 → 46 | 36 → 45 |
| Phép tổng hợp | 44 → 46 | 46 → 46 |
| Thời gian | 41 → 46 | 45 → 46 |
| Xếp hạng, limit, analytics, mỗi trường kể cả mặc định | 46 → 46 | 46 → 46 |

Draft của Luna tốt hơn về intent, tên và loại quan hệ, nhưng thường trả nhãn quá rộng. Trên 8 câu multi-hop, Qwen có 0/8 draft khớp đầy đủ, Luna 7/8. Sau tinh chỉnh cả hai đạt 8/8. Qwen thường đọc chuỗi quan hệ thành một bước. Ở SD030, cùng loại SUBSIDIARY_OF lặp hai lần chỉ được xác nhận bằng kế hoạch. F1 micro loại quan hệ draft là 0,9333 và 1,0000. Sau QU cả hai đạt 1,0000. Phép đo trên 10 trường không thay thế semantic exact, đặc biệt ở SD036.

## 4. AG, nguồn và độ đầy đủ

Trên 46 câu cuối, mỗi bên có 30 câu dùng model, 5 hybrid và 11 kết xuất xác định. 35 lượt AG ở câu cuối và 3 ở tiền cảnh. Hai bản có cùng 46 tập kết quả truy xuất hoặc trạng thái dừng, chữ ký claim, ID dẫn chứng, cảnh báo và độ phủ. Không có lỗi fallback được quan sát. Bộ sinh chỉ chọn các biến thể đã ràng buộc với nguồn và đường đi, do đó khác biệt ngôn ngữ bị giới hạn.

- Mỗi bản có 64 claim gồm 60 claim cạnh và 4 phép đếm. Kiểm tra độc lập từng citation trong Neo4j cho 60/60 liên kết đúng ID, loại, hai đầu theo hướng lưu và năm nếu có. 60/60 có trích đoạn, title, revision ID, URL bản lưu, locator và dấu nguồn trong câu trả lời. Không thấy claim trùng. Đây là kiểm tra tính khớp với snapshot, không xác nhận mọi dữ kiện ngoài đời.
- 52/52 đường đã lấy được đóng gói và thể hiện, gồm 2 đường bất định. SD040 không khẳng định CEO hiện tại từ các ghi nhận thiếu thời điểm. 42 cảnh báo hoặc giới hạn trên 36 câu của mỗi bản đều hiển thị đúng một lần. SD031–034 trả lần lượt 2, 1, 2 và 3 theo đơn vị đối chứng. Scorer không phát hiện phát biểu thiếu căn cứ trên 43 ca chấm được, 5 ca chưa quan sát.
- 42/46 văn bản giống hệt. Bốn khác biệt dưới đây đều thuộc nhóm cả hai đạt. Đánh giá định tính trực tiếp theo chủ thể, mạch nối và độ rõ nghĩa, không dùng model dự thi làm giám khảo. Không có đánh giá mù của người đọc độc lập.

| Ca | Đánh giá khác biệt |
|---|---|
| SD017 | Luna nêu công ty mẹ trước, trả lời trực tiếp “đơn vị nào”. Qwen diễn đạt đúng từ phía công ty con. |
| SD023 | Luna đi từ Bách Hóa Xanh tới công ty mẹ. Qwen nêu công ty mẹ trước rồi nối với danh sách nhà sáng lập. Cả hai rõ. |
| SD025 | Luna đặt Chu Thị Thanh Hà làm chủ ngữ, dễ đọc hơn cấu trúc “FPT Software có … giữ chức”. Cùng cảnh báo lịch sử. |
| SD028 | Qwen dùng lại TMA Solutions làm chủ ngữ bước hai nên dễ lần theo chuỗi. Luna nhấn vào tên công ty mẹ. |

Điểm yếu chung có cả ở câu đạt. SD031 và SD034 dùng cách gọi kỹ thuật “thực thể ở đầu nguồn”. SD032 có cụm “1 công ty mẹ khác nhau”. Không có bằng chứng một model viết tốt hơn một cách nhất quán.

## 5. Phân tích lỗi theo cặp

| Phán quyết đầu cuối | Ca | Nguyên nhân |
|---|---|---|
| Local đạt, remote sai | SD011 | Sai nhãn đích trong draft, refinement chưa thu hẹp được. |
| Remote đạt, local sai | Không có | Không quan sát ca đảo chiều. |
| Cả hai sai xác định | Không có | Không gộp ca thiếu quan sát vào fail. |
| Cả hai đạt | 41 ca | 37 văn bản trùng và 4 khác cách viết như trên. |
| Cả hai dừng vì đối chứng | SD001, SD042 | Fixture Emotiv khóa 1 cạnh FOUNDED, Neo4j có 2. `checked_reference` dừng trước khi sinh. |
| Cả hai chờ duyệt lời văn | SD010, SD037, SD039 | Cảnh báo phạm vi giao dịch chưa thuộc câu được duyệt hoặc khác chữ hoa “Năm” với “năm”. |
| Cả hai thiếu quan sát | SD036 | `degree_definition` có trong understanding nhưng thiếu ở `observe`. |

**SD011.** Với “VinES đã sáp nhập vào doanh nghiệp tiếp nhận nào?”, Luna chọn `VNBusinessEntity` thay vì `Organization`. Phát lại ngoại tuyến hai draft qua QU tái hiện khác biệt. `requested_label` không nhận ra cụm “doanh nghiệp tiếp nhận nào”, nhưng nhận ra “doanh nghiệp nào” ở SD038 và SD041. Cả hai planner tạo cùng bước MERGED_INTO chiều ra Organization và cùng câu trả lời VinFast năm 2023. Bộ chấm kế hoạch còn kiểm nhãn đích của diễn giải, nên Luna mất semantic exact và end-to-end. Không có bằng chứng lỗi hướng, Cypher, truy xuất hay AG. Không đủ dữ liệu tách riêng nguyên nhân prompt và suy luận nội tại model.

**SD010, SD037 và SD039.** Hai bản giữ cảnh báo về phạm vi mua lại RWE IT Slovakia hoặc nhắc lại đúng năm 2019 và 2011. Các câu cần xét duyệt lời văn, không tự nâng thành pass. **SD036** có `in_degree + out_degree` trong cả hai diễn giải. Bộ chấm không quan sát trường này. Giữ nguyên kết quả.

### Chẩn đoán ngoài 48 câu, không gọi model thêm

- **Hai cách hỏi đường đi ở 9.10.** Cả hai nhận độ sâu 2. Với “có liên hệ gì với nhau qua tối đa 2 bước”, quy tắc nhận dạng loại phần “tối đa 2 bước” nhưng để lại “qua”. `connection_question` trả false. Planner yêu cầu làm rõ khi thiếu cả tín hiệu này và từ “đường”. “Tìm đường đi …” đi qua nhánh còn lại và trả đúng hai cạnh. Đây là giới hạn nhận dạng cách diễn đạt và lập kế hoạch. Tám ca multi-hop ở development không bao phủ đúng cặp này.
- **Đường đi trung bình.** Câu “Đường đi trung bình trong thành phần liên thông lớn nhất là bao nhiêu?” thiếu từ phạm vi mà `_analytics_request` yêu cầu, dẫn tới danh sách metric rỗng. Thử ngoại tuyến cho thấy schema `analytics.maxItems=0` từ chối `average_path_length`, còn `network_metrics` đi với danh sách rỗng bị validator từ chối vì thiếu metric. Thêm “của đồ thị” trong phép kiểm tra nhận dạng lại khớp đồng thời hai metric. Đã xác minh xung đột giới hạn schema và routing. Không có draft thô 9.10 để chứng minh nhánh lỗi cụ thể. Đối chứng 9.10 là 4,7040 bước trên 1.562 nút.
- **Q10 ở 9.8 khác SD010.** “Tra cứu doanh nghiệp Lưu Ly QXTR.” trả ValidationError tại QU của Qwen 16K. Không có tên hay alias khớp chính xác trong Neo4j. Draft entity_info hợp lệ được chấp nhận khi thử ngoại tuyến. [Artifact cũ](../results/answer_quality_v2.json) của Luna 32.768 trả entity_not_found, khác thiết lập. [Artifact 9.8](../results/ag98_final_quality.json) thiếu draft lỗi nên không thể quy nguyên nhân cụ thể hoặc dùng để tính thắng thua.

## 6. Hiệu năng và quota

| Giai đoạn | Model | POST | Vào | Ra | Trung vị ms | P95 ms |
|---|---|---:|---:|---:|---:|---:|
| QU | Qwen | 49 | 23.319 | 5.439 | 3.443 | 4.493 |
| QU | Luna | 49 | 43.476 | 9.064 | 2.257 | 3.648 |
| AG | Qwen | 38 | 38.562 | 1.665 | 1.793 | 3.710 |
| AG | Luna | 38 | 40.954 | 4.755 | 1.930 | 2.907 |
| Đầu cuối | Qwen | 87 | 61.881 | 7.104 | 5.487 | 9.444 |
| Đầu cuối | Luna | 87 | 84.430 | 13.819 | 4.195 | 8.530 |

Dùng trung vị thông thường và P95 theo hạng gần nhất trên 49 lượt QU, 38 lượt AG có gọi model và 46 ca đầu cuối gồm lượt tiền cảnh. Không gán độ trễ 0 cho hai ca dừng trước suy luận. Đầu cuối bao gồm dịch vụ và chuẩn bị ngữ cảnh, không gồm truy vấn đối chứng hay UI. Mỗi bên 0 timeout, 0 retry, 0 lỗi HTTP sinh quan sát được và 0 lượt phụ. Remote có 4 GET metadata HTTP 200 trong lượt đo, ngoài 87 POST. 87/87 phản hồi sinh khớp model và `stop`. Reasoning 4.994 token QU và 3.016 AG đã nằm trong đầu ra.

Luna nhanh hơn ở 43/46 ca, trung vị QU giảm 34,45%, AG tăng 7,64%, đầu cuối giảm 23,54% và P95 đầu cuối giảm 9,67%. Đóng gói ngữ cảnh trung vị khoảng 104 ms với Qwen và 0,59 ms với Luna. Hai lần đo khác thời điểm, thiết bị, giao thức, tokenizer và điều kiện mạng. Không diễn giải chênh lệch là tốc độ thuần của trọng số.

[OpenCode Go](https://opencode.ai/docs/console/go/) công bố cửa sổ 5 giờ, tuần và tháng. GET usage xác thực trước và sau đều cho tỷ lệ đã dùng làm tròn 1%, 10%, 43%. Dựa trên hạn mức nhỏ nhất cho model trong metadata, sau dự phòng một điểm phần trăm còn tối thiểu 2,94 USD quy đổi ở cửa sổ 5 giờ. Dự toán từ 9.10 và số request 9.8 khoảng 0,0144 USD. Trần dự phòng 156 request cho 52 lượt khả dĩ, mỗi request 16.384 token vào và 1.024 ra, khoảng 0,3355 USD. Có kiểm tra lại quota trước khi chạy.

Theo giá [metadata model](https://opencode.ai/inference/go/openai/v1/models) 0,10 USD/triệu token vào và 0,50 USD/triệu token ra, không có cache read được báo. QU **0,0088796 USD**, AG **0,0064729 USD**, tổng **0,0153525 USD** quy đổi. Không có dấu hiệu vượt gói. Đây là ước tính mức sử dụng, không phải hóa đơn. Không đo điện hoặc chi phí phần cứng local.

## 7. Trả lời sáu câu hỏi quyết định

1. **QU có cải thiện?** Draft Luna khớp nhiều hơn, nhất là chuỗi quan hệ. Sau tinh chỉnh Qwen hơn một ca. Chưa xác minh được thứ tự kích thước hai model.
2. **AG có cải thiện?** Không thấy tăng độ đúng, căn cứ hay độ phủ. Khác bốn cách diễn đạt.
3. **Quy tắc giúp hay cản?** Giúp mạnh ở cả hai bản trên tập này. Không ghi nhận draft đúng cả mười trường rồi bị làm sai. Vẫn có điểm mù về cụm từ và xung đột schema ở các ca ngoài tập.
4. **Nút thắt ở đâu?** Sáu ca chưa thể kết luận do đối chứng hoặc khả năng quan sát của bộ chấm. Lỗi phân biệt hai bản là nhãn đích QU. Hai lỗi 9.10 thuộc nhận dạng và routing trước truy xuất. Không có bằng chứng thiếu dung lượng là nguyên nhân.
5. **Ưu tiên tiếp theo?** Tách việc quản lý phiên bản đối chứng và bổ sung quan sát evaluator khỏi cải tiến model. Về ứng dụng, ưu tiên nhận dạng nhãn đích, câu hỏi đường đi và tính nhất quán giữa schema analytics với validator. Đây là đề xuất, chưa triển khai.
6. **Có cần tăng context?** Chưa có cơ sở. QU tối đa 525/942 token vào và 149/462 ra, AG 3.661/3.527 vào và 89/300 ra theo thứ tự local/remote. Không mất đường khi đóng gói, không có dấu hiệu hết ngân sách. Bước phụ không phát sinh nên chưa đánh giá được. Giữ local 16K và cấu hình runtime remote 128K.

## 8. Bằng chứng và kiểm tra lại

- [Remote development](../results/mp911_remote_development.json) giữ đủ 48 dòng, draft, lượt gọi và phán quyết gốc.
- [So sánh](../results/mp911_comparison.json) có từng trường, nhãn sau QU, kế hoạch, câu trả lời, mẫu chung và hash.
- [Phân tích lỗi](../results/mp911_error_analysis.json) có phân loại từng ca, các khác biệt lời văn và ba chẩn đoán ngoài mẫu.
- [Hiệu năng](../results/mp911_performance.json) có thời gian và số request từng lượt, token, quota và giá ước tính.
- Cập nhật [PROGRESS](PROGRESS.md). Mã đo và đối chiếu riêng ở `.runtime/mp911/`, bị Git bỏ qua. Không đổi tệp sản phẩm, evaluator, fixture, checkpoint hay cấu hình vận hành trong 9.11.

Kiểm tra ngoại tuyến từ gốc dự án, không gửi thêm request.

```powershell
.\.venv\Scripts\python.exe -c "import json,pathlib; p=pathlib.Path('results'); d=[json.loads((p/('mp911_'+n+'.json')).read_text(encoding='utf8')) for n in ('remote_development','comparison','error_analysis','performance')]; print(len(d[0]['rows']),len(d[1]['pairs']),len(d[2]['case_diagnostics']),d[3]['remote']['stages']['end_to_end']['requests'])"
git diff --check
git status --short
```

Kết quả mong đợi `48 48 48 87`. Đây là một lượt trên development, chưa có holdout độc lập hay phép đo độ ổn định. Dừng tại 9.11.
