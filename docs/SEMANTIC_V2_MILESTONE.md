# VN BizGraph v2.0 · Kiểm chứng Question Understanding

Ngày 15/12/2026. Phạm vi dừng ở hiểu câu hỏi và kiểm chứng tác động qua ChatbotService, planner, compiler, truy xuất và câu trả lời. Không phát hành phiên bản mới.

## 1. Điểm xuất phát và tính toàn vẹn

Đầu phiên, mã tracked tại `e655976fa9f202ded03d654bbff0d899f4d98216` sạch. Các tệp benchmark có sẵn chưa được Git theo dõi. So với `backend-baseline-474` tại `4e174eaeab5a013a7c74cd540c133ea61f1faa7a`, trong chatbot chỉ có `answers.py` khác. Mã đang chạy vẫn tạo `QuestionDraft` có hints theo từ vựng, không có các trường `ordered_steps`, `count_unit`, `ambiguity` của lần thử cũ. Tên revision của lần thử đó trùng baseline, thiếu hash mã đang sửa. Không thể khôi phục chính xác bản ứng viên cũ từ revision đó.

Đã đối chiếu [giao thức](SEMANTIC_BENCHMARK_PROTOCOL.md), [biên bản](SEMANTIC_BENCHMARK_REVIEW.md), [kiểm toán](SEMANTIC_UNDERSTANDING_AUDIT.md) và [dấu vết chẩn đoán](../results/semantic_audit_diagnostics.json). Các trạng thái “chờ chạy” trong biên bản có trước kết quả JSON. Đã tính lại tổng hợp từ từng dòng, kiểm tra hash ba script, cấu hình, fixture, phân bổ và các tệp lịch sử từ Git. Fixture 1.0 dùng evaluator 1.1, SHA-256 `2175d51a8a68e9f79b7f95d46f1a2fb44d370759f95a3ac08f81289a2629c696`. [Đối chứng nháp](../results/semantic_development_reference_audit.json) có hash của bản nháp. [Hồ sơ DQ](../results/semantic_benchmark_dq_leads.json) khớp review_record của manifest. [Verify 1.1](../results/semantic_development_verify_v1_1.json) ghi 42 đối chứng cấu trúc cho tập đã khóa.

| Lượt lịch sử | Khớp ngữ nghĩa trên số giao | Intent quan sát | Truy xuất đúng | Đầu cuối trên số giao | Request | Tổng / trung vị (giây) |
|---|---:|---:|---:|---:|---:|---:|
| [Baseline cũ](../results/semantic_baseline_development.json) | 25/48 | 44/46 | 26/46 | 21/48 | 70 | 244,02 / 2,64 |
| [Ứng viên cũ](../results/semantic_candidate_development.json) | 0/48 | 0/5 | 0/5 | 0/48 | 49 | 709,44 / 13,11 |

Ở lần thử cũ, 43/48 lượt cuối lỗi xác thực tại bước hiểu, bốn phiên không thiết lập được. Đọc được JSON không đảm bảo đúng nghĩa. [Ổn định baseline cũ](../results/semantic_baseline_stability.json) đạt 5/21 đầu cuối, SD023 đạt 2/3 và 1 lần invalid_plan. Những con số lịch sử chỉ dùng để chẩn đoán.

## 2. Thiết kế so sánh trên bản hiện hành

Snapshot phát hành `e9f449833b83ec83148811f1703c2ec4f0799719d5c87b1099e8f2bd1b38eeb3` có 2.640 nút và 2.731 cạnh. So với manifest cũ, nodes, edges, evidence và chatbot_schema khác hash. [Manifest bổ sung](../results/semantic_v2_manifest.json) chỉ thay hash snapshot. Script audit kiểm tra các trường còn lại bằng so sánh toàn bộ manifest. Trường baseline_commit vẫn chỉ baseline lịch sử. Hai lượt mới có cùng revision HEAD, nên dùng thêm hash từng tệp Python trong audit để nhận diện mã thực chạy. Đã đối chiếu 21 tệp chatbot của baseline với HEAD, có tính đến CRLF.

Chạy evaluator nguyên bản trên cùng Neo4j, Ollama 0.40.22, Qwen `qwen3:4b-instruct` digest `0edcdef34593eac1aa2be9c7d06c432dcf81945adca5eca2f27662c18f168ba0`, context 4096, nhiệt độ 0,1, timeout 120 giây, tối đa một lần thử lại, 4 bước, 100 kết quả, dự phòng 512 token và biên 128. Phiên mới cho từng ca, giữ lượt dẫn nhập, reset sau mỗi lần, không chạy song song hai lượt sinh. Không đặt seed mới. Các lượt độc lập có thể sinh bản nháp khác nhau.

**Sai khác đối chứng.** [Verify](../results/semantic_v2_verify.json) ghi lỗi đầu tiên tại SD001 và kết quả kiểm tra lần lượt toàn tập. Có 40/42 đối chứng cấu trúc trùng, 6/6 ca hành vi qua kiểm tra điều kiện đầu vào. SD001 và SD042 cùng thêm cạnh sáng lập Emotiv `edge:c0f4b53170c2bde2499d16f1`. Không sửa expected. Evaluator chính dừng trước khi gọi dịch vụ cho hai ca đó, giữ hai dòng evaluation_error. Audit riêng chạy đúng câu và tiền cảnh của cả hai, lưu đường thật, phép chấm trường ngữ nghĩa và tham chiếu cũ. Không cộng chẩn đoán này vào điểm hay chi phí chính. Holdout 32 ca chỉ có đặc tả. Không mở, tạo hay sử dụng holdout để tinh chỉnh.

## 3. Nguyên nhân và thay đổi

| Mẫu lỗi | Tầng và bằng chứng | Biện pháp |
|---|---|---|
| Thiếu loại quan hệ với từ đồng nghĩa, chữ viết tắt hoặc câu không dấu | Bộ lọc schema từng loại hết ứng viên ngay trước Qwen. SD007, SD012, SD014, SD016 có tên nhưng thiếu quan hệ. | Dùng chung từ vựng vị từ cho chọn schema và phân tích chủ thể. Tách mua lại, mua cổ phần, nắm vốn, rút vốn, tư cách thành viên, chức vụ chính/phó. Chuẩn hóa khoảng trắng và giữ kiểm tra tên trong câu. |
| Hỏi danh sách nhưng mang count, hoặc đếm sai nhãn | SD004, SD023, SD026 tới compiler với aggregation trái template. SD034 đếm người nhưng yêu cầu Organization. | Kiểm tra đồng thời phép tính, cấu trúc câu, nhãn và độ sâu. Chỉ suy nhãn từ schema khi đầu còn lại xác định duy nhất. Validator từ chối aggregate trong direct/multi-hop. Không tăng số lần gọi để sửa bản nháp. |
| Tên chung, chức vụ lẫn tên riêng | SD013, SD021, SD037 có “ngân hàng” như một tên riêng. Không phải lỗi thiếu nút của linker. | Loại danh từ chung và chức danh đứng riêng, giữ cơ chế bảo vệ tên trích dẫn và xác minh span. Giữ nguyên thuật toán so tên, alias và ngưỡng fuzzy. |
| Nhầm đại từ và lượt dẫn nhập | SD028 bị chặn trước Qwen vì “do” bị coi như “đó”. SD044 mất tiền cảnh do lượt hỏi thông tin bị phân loại quan hệ. | Phân biệt mệnh đề tác nhân với đại từ. Chỉ nhận mẫu hỏi thông tin khớp toàn câu và tên. Vẫn dùng kiểm tra binding của phiên. |
| Mất chiều và thứ tự của chuỗi | SD006, SD010, SD011 có hai đầu cùng nhãn. SD030 lặp một loại nên tập hints mất số bước. | Xét vai trò cú pháp cạnh neo, đọc chuỗi sở hữu từ trong ra ngoài, giữ bước lặp và giới hạn độ sâu. Planner tiếp tục đối chiếu nhãn và pattern. |
| Quan hệ đối xứng | SD016 cần duyệt ngược chiều lưu, SD033 cần đếm đối tác khác nhau. | Bổ sung direction=both chỉ với CODESHARES_WITH có hai đầu cùng nhãn. Compiler kiểm tra loại, giữ source/target thật và đếm DISTINCT trên nút tới. Không cho phép đảo chiều tùy ý. |
| Quản lý mơ hồ | SD045–046 dừng đúng nhưng phản hồi chung không nêu lựa chọn. | Chỉ chuyển hai câu làm rõ cố định ra phản hồi, phân biệt cấp tổ chức với cá nhân và điều hành với quản trị. Không đưa văn bản tùy ý từ model ra ngoài. |
| Thời gian, xếp hạng và ngoài phạm vi | SD008 từng có phrase không xuất hiện, SD036 thiếu định nghĩa tổng bậc, SD040 thiếu hiệu lực hiện tại. SD047 từ chối đúng. | Giữ kiểm tra nguồn thời gian, bằng chứng và ranh giới analytics. Nhận giới hạn trong “xếp N”. Không suy hiệu lực hiện tại hay tự thêm định nghĩa chỉ số. |

Giữ nguyên prompt và schema JSON động của adapter ngoài danh mục từ vựng liên quan. Thử nghiệm cũ cho thấy rủi ro khi yêu cầu bản nháp phức tạp hơn. Không thêm provider, mẫu truy vấn tự do, lời gọi sửa nghĩa hoặc bảng tra câu hỏi. Tập khóa không có phép so sánh tùy ý hay nhiều ví dụ phủ định, nên chưa có căn cứ mở rộng các intent này. Hai ca xếp hạng kiểm tra cách hiểu và hành vi trì hoãn. Không tính toán lại mạng.

## 4. Kết quả trên snapshot phát hành

**CONDITIONAL PASS.** Khớp đủ ngữ nghĩa tăng từ 22/48 (45,8%) lên 45/48 (93,8%). Đầu cuối tăng từ 18/48 (37,5%) lên 41/48 (85,4%). Tất cả 18 ca từng đạt đầu cuối vẫn đạt. Cả 23 ca từng đạt truy xuất vẫn đạt. Kết luận chỉ áp dụng cho phát triển, còn thiếu phân xử và holdout độc lập.

### Các lần đo độc lập

| Mã thực chạy | Khớp đủ / 48 | Truy xuất / quan sát | Đầu cuối / 48 | Lỗi hoặc thay đổi được phát hiện |
|---|---:|---:|---:|---|
| [HEAD trước sửa](../results/semantic_v2_baseline.json) · [audit](../results/semantic_v2_baseline_audit.json) | 22 | 23/44 | 18 | Bốn lỗi compiler do đếm, hai lỗi xác thực, một phiên thiết lập sai |
| [Ứng viên 1](../results/semantic_v2_candidate.json) · [audit](../results/semantic_v2_candidate_audit.json) | 44 | 45/45 | 40 | SD014 có phrase “không có”. SD010 thiếu cảnh báo phạm vi mua lại |
| [Ứng viên 2](../results/semantic_v2_final.json) · [audit](../results/semantic_v2_final_audit.json) | 44 | 46/46 | 40 | SD014 đã đạt, SD010 chuyển sang chờ duyệt. SD048 gộp danh từ chỉ loại vào tên, vẫn từ chối an toàn |
| [Mã cuối, revised](../results/semantic_v2_revised.json) · [audit](../results/semantic_v2_revised_audit.json) | **45** | **46/46** | **41** | SD048 đã đạt, không còn trường ngữ nghĩa quan sát được bị chấm sai |

Không ghép điểm giữa các lần chạy. Cả bốn lượt once trả mã 2 do hai đối chứng lệch. Mỗi lần audit có thêm 6 request cho hai phiên chẩn đoán. Cả baseline và mã cuối hiểu đúng trường áp dụng ở SD001 và SD042, mỗi câu trả hai đường trên đồ thị hiện hành trong khi expected có một. Không công nhận hai câu này là đạt đầu cuối.

Hai lần sửa sau dùng các nguyên tắc chung sau đây.

- Nếu Qwen dùng chuỗi báo thiếu làm mốc thời gian, chỉ chuẩn hóa về unspecified khi không còn tín hiệu thời gian cần xử lý. Dò mốc rõ trước, che tên để tránh nhầm “Nam” với “năm”, chặn mốc chưa hiểu và tiếp tục yêu cầu span nguyên văn với ngày cụ thể. Với ACQUIRED, giải thích rằng loại cạnh chưa xác định phạm vi mua toàn bộ hay một bộ phận. ACQUIRED_STAKE_IN có nghĩa riêng.
- Tách danh từ chỉ loại viết thường đứng trước tên riêng viết hoa. Bảo vệ tên trong dấu trích dẫn và một số loại hình pháp lý, giữ bước mở rộng từ tên đầy đủ của linker. Khi phát lại 92 draft lượt cuối của hai ứng viên trung gian trên mã mới, chỉ SD014 của ứng viên 1 và SD048 của ứng viên 2 thay đổi kết quả hiểu. Không dùng phát lại để tính điểm live.

### Trường ngữ nghĩa và hành vi

[Đối chiếu từng ca](../results/semantic_v2_revised_comparison.json). Cột **U** là số chưa quan sát trên 48, bao gồm hai dòng lỗi đối chứng ngay cả khi chỉ số có thể không áp dụng. Phần còn lại ngoài mẫu số và U là không áp dụng. Ở hai dòng lỗi, tử số là số vi phạm. Các dòng khác dùng số đạt.

| Chỉ số | HEAD | U | Revised | U |
|---|---:|---:|---:|---:|
| Khớp đủ ngữ nghĩa | 22/43 | 5 | 45/45 | 3 |
| Intent | 42/44 | 4 | 46/46 | 2 |
| Tên từ draft trước chuẩn hóa nghiệp vụ | 30/41 | 4 | 31/43 | 2 |
| Tên sau chuẩn hóa và mở rộng | 36/41 | 4 | 43/43 | 2 |
| Linking theo ID, vai trò hoặc tên chưa tìm thấy | 36/41 | 4 | 43/43 | 2 |
| Loại quan hệ | 32/39 | 4 | 41/41 | 2 |
| Chiều | 21/38 | 4 | 40/40 | 2 |
| Thứ tự, độ sâu và nhãn | 21/38 | 4 | 40/40 | 2 |
| Phép tính và đơn vị, kể cả không đếm | 35/41 | 4 | 43/43 | 2 |
| Ranking | 1/1 | 3 | 1/1 | 3 |
| Thời gian, kể cả không có ràng buộc | 39/39 | 4 | 41/41 | 2 |
| Làm rõ đúng lựa chọn | 0/2 | 2 | 2/2 | 2 |
| Truy xuất hoặc dừng đúng | 23/44 | 4 | 46/46 | 2 |
| Câu trả lời có căn cứ | 19/44 | 4 | 42/42 | 6 |
| Lỗi invalid_plan | 4/44 | 4 | 0/46 | 2 |
| Lượt có khẳng định thiếu hỗ trợ | 0/42 | 6 | 0/42 | 6 |
| Đầu cuối | 18/43 | 5 | 41/41 | 7 |

Khớp đủ ngữ nghĩa là phép tổng hợp bổ sung từ tám kiểm tra của giao thức, gồm intent, loại, thứ tự, chiều, binding, aggregation, ranking và thời gian. Một lỗi làm cả ca sai, không lỗi nhưng thiếu quan sát thì giữ U. Không dùng điểm này thay đầu cuối. So tên là chẩn đoán bổ sung bằng normalize trên danh sách tên theo thứ tự, không chấm offset hay alias tương đương. Trace sau chuẩn hóa đã đi qua qualify_mentions nên không tách riêng được mọi đóng góp của linker.

| Tầng quan hệ | HEAD P / R / F1 (%) | Số quan sát | Revised P / R / F1 (%) | Số quan sát |
|---|---:|---:|---:|---:|
| Draft | 100 / 68,9 / 81,6 | 44 | 100 / 85,4 / 92,1 | 46 |
| Đã xác thực | 100 / 88,4 / 93,8 | 42 | 100 / 100 / 100 | 46 |
| Bước kế hoạch | 100 / 58,7 / 74,0 | 44 | 100 / 98,0 / 99,0 | 46 |
| Hiệu dụng theo 1.1 | 100 / 82,6 / 90,5 | 39 | 100 / 100 / 100 | 41 |

Bảy loại bị thiếu ở tầng draft của revised được khôi phục sau xác thực. Một FN ở tầng kế hoạch là SD048, đúng hành vi dừng vì không có binding. Không được suy từ kết quả sau xử lý rằng model luôn chọn đúng.

### Nhóm năng lực

Mỗi ô ghi số đạt trước → sau trên toàn bộ số ca giao ở cột N. Ca U nằm trong N, không được tính đạt.

| Nhóm | N | Ngữ nghĩa | Truy xuất | Đầu cuối |
|---|---:|---:|---:|---:|
| Trực tiếp | 6 | 3 → 5 | 3 → 5 | 3 → 5 |
| Diễn đạt tương đương | 10 | 2 → 10 | 2 → 10 | 2 → 9 |
| Đảo chiều | 6 | 4 → 6 | 4 → 6 | 3 → 5 |
| Nhiều bước | 8 | 3 → 8 | 3 → 8 | 3 → 8 |
| Đếm và xếp hạng | 6 | 3 → 5 | 4 → 6 | 3 → 5 |
| Thời gian | 4 | 2 → 4 | 2 → 4 | 1 → 2 |
| Hội thoại | 4 | 1 → 3 | 1 → 3 | 1 → 3 |
| Biên và làm rõ | 4 | 4 → 4 | 4 → 4 | 2 → 4 |

- SD023 trả 5 đường với SUBSIDIARY_OF xuôi rồi FOUNDED ngược. SD028 đi FOUNDED xuôi trước SUBSIDIARY_OF xuôi. SD030 giữ hai bước cùng loại. Nhóm nhiều bước đạt kế hoạch có thứ tự 6/8 → 8/8. Kế hoạch có thể đúng bước nhưng sai phép tính.
- SD031–034 đếm lần lượt 2, 1, 2, 3 endpoint phân biệt, so với chỉ hai phép đếm đầu đúng ở baseline. SD041 giải “Công ty đó” thành VinES rồi truy xuất quan hệ sáp nhập. SD040 không khẳng định người đương nhiệm khi thiếu bằng chứng thời gian.
- SD045 hỏi công ty mẹ hay cá nhân điều hành. SD046 hỏi CEO hay chủ tịch HĐQT. SD047 vẫn từ chối yêu cầu ngoài phạm vi. SD048 giữ tên chưa biết và dừng trước truy vấn dữ kiện.
- **Bảy ca chưa thể công nhận đầu cuối** gồm SD001 và SD042 lệch đối chứng, SD036 chỉ quan sát được degree, SD010 cần duyệt câu cảnh báo phạm vi thương vụ, SD018 cần duyệt câu mô tả 7 đường với 6 đường đưa vào context, SD037 và SD039 cần duyệt câu thời gian có “Năm” viết hoa. SD010 và SD037 chuyển từ không phát hiện claim thiếu căn cứ sang chưa chấm được về prose. Không có lỗi khẳng định dương tính được chứng minh, nhưng chỉ 42/48 ca kiểm được. Không tự phân xử hoặc hạ validator.
- Tín hiệu tốt nhất là ở nhận dạng tác vụ, chuẩn hóa và thực thi có ràng buộc. Chưa đo tổng quát hóa mù. Các giới hạn về khác biệt tên pháp nhân, alias, phạm vi giao dịch và độ đầy đủ của nguồn vẫn còn. Đúng cạnh snapshot không chứng minh tính đúng ngoài đời.

## 5. Chi phí, độ trễ và JSON

| Trên 46 phiên có telemetry, gồm 49 lượt | HEAD | Revised |
|---|---:|---:|
| HTTP hiểu câu / sinh câu trả lời | 48 / 16 | 49 / 38 |
| Tổng request / trung vị mỗi phiên | 64 / 1 | 87 / 2 |
| Request vượt số lần gọi logic | 1 | 0 |
| JSON dạng object / draft nhận được | 47/47 | 49/49 |
| Lượt cuối có Interpretation / phiên | 44/46 | 46/46 |
| Giây toàn phiên, tổng / trung vị | 545,92 / 5,31 | 301,98 / 6,14 |
| Token đầu vào / đầu ra | 35.445 / 5.677 (45 phiên) | 61.406 / 6.871 (46 phiên) |

Một request của SD002 baseline không có phản hồi trong trace, sau đó có một lần gửi lại. Phiên này mất 136,1 giây. Hai lượt cuối baseline SD028 và SD044 dừng ở giải tham chiếu trước model, nên số Interpretation không đồng nghĩa với số JSON được model xác thực. Mã cuối xử lý đủ 49 lượt qua model đúng một lần hiểu mỗi lượt. Số request tăng 23, gồm thêm một request hiểu tính cả retry và 22 request sinh trả lời vì phục hồi truy xuất. Không phát sinh vòng gọi sửa nghĩa.

Trung vị tăng 0,83 giây trên tất cả phiên có số đo. Với 24 phiên có cùng số request, trung vị là 13,25 → 4,90 giây. Với 22 phiên khác số request, trung vị là 4,75 → 6,56 giây. Nhóm 11 phiên không cần sinh câu trả lời ở cả hai bản là 4,92 → 4,37 giây. Tổng thời gian chịu ảnh hưởng của khởi động, retry và điều kiện GPU. Không kết luận tăng tốc model hoặc giảm độ trễ toàn hệ thống. Chi phí token giữa hai lượt có độ phủ khác nhau.

## 6. Độ ổn định và hồi quy

Tách [baseline 21 lượt](../results/semantic_v2_baseline_stability.json) và [ứng viên 21 lượt](../results/semantic_v2_candidate_stability.json) khỏi điểm 48 ca. Mỗi ô là thứ tự ba vòng. Ký hiệu S là success, C là clarification_required, I là invalid_plan, E là stage_error, T là insufficient_temporal_evidence. Số trong ngoặc là số lượt đạt đầu cuối. C và T chỉ đúng khi phù hợp kỳ vọng. Cột cuối đếm bản nháp JSON khác nhau sau chuẩn hóa thứ tự khóa ở lượt cuối.

| Ca | Baseline | Ứng viên | Draft khác nhau trước → sau |
|---|---|---|---|
| SD007 | C C C (0) | S S S (3) | 1 → 1 |
| SD023 | S I I (1) | S S S (3) | 2 → 2 |
| SD030 | E E E (0) | S S S (3) | 2 → 2 |
| SD033 | C C C (0) | S S S (3) | 1 → 1 |
| SD040 | T T T (3) | T T T (3) | 2 → 2 |
| SD041 | C C C (0) | S S S (3) | 1 → 1 |
| SD045 | C C C (0) | C C C (3) | 1 → 1 |

- Đầu cuối tăng từ 4/21 lên 21/21. Invalid_plan từ 2/18 quan sát (3 chưa đo) xuống 0/21. Số request từ 28 lên 39, tổng thời gian từ 152,33 xuống 95,27 giây, trung vị từ 5,00 xuống 4,44 giây. Mẫu nhỏ, không ước lượng xác suất lỗi ngoài tập.
- Lượt live trên ứng viên đầu có một cách hiểu đã chuẩn hóa cho mỗi ID dù ba ID có hai draft. Các thay đổi sau lượt này chỉ liên quan đến cụm thời gian báo thiếu, phát biểu ACQUIRED và ranh giới tên riêng. [Phát lại trên mã cuối](../results/semantic_v2_revised_stability_replay.json) dùng nguyên 24 draft của 21 phiên, kiểm tra cả lượt dẫn nhập. Cả 21 kết quả hiểu lượt cuối trùng từng trường và không có claim ACQUIRED. Đây là kiểm tra lại ngoại tuyến, không gọi lại model hay đo lại độ trễ.
- Hồi quy backend bật live trên bản ứng viên đầu đạt **514/514** (488 cũ và 26 mới, 551,77 giây). Trên mã cuối, bộ tập trung đạt **35/35**, toàn bộ ngoại tuyến **450 đạt, 73 bỏ qua** do không bật live, 13,48 giây. Có một cảnh báo deprecation TestClient của Starlette/httpx. Chưa chạy lại trọn bộ 73 live sau các chỉnh sửa cuối. Không cộng các tập trùng nhau.
- Evaluator lịch sử **29/29** đạt trên mã cuối. Đọc năm blob tại commit cũ bằng `git show` vào thư mục tạm, khôi phục CRLF cho hai JSON nếu cần và xác nhận từng SHA-256. Chỉ chuyển gốc đọc snapshot của module evaluator trong tiến trình pytest. Không thay đổi manifest cũ, dữ liệu hoặc checkout. Chạy thẳng bộ này trên snapshot hiện tại sẽ bị chặn ở kiểm tra hash.

## 7. Danh mục tệp và lệnh kiểm tra

Đã sửa trong `src/vnbizgraph/chatbot/` gồm [understanding.py](../src/vnbizgraph/chatbot/understanding.py), [question_forms.py](../src/vnbizgraph/chatbot/question_forms.py), [query_planning.py](../src/vnbizgraph/chatbot/query_planning.py), [cypher.py](../src/vnbizgraph/chatbot/cypher.py), [answers.py](../src/vnbizgraph/chatbot/answers.py). Đã cập nhật [PROGRESS.md](PROGRESS.md).

Tệp mới ngoài kết quả gồm [báo cáo này](SEMANTIC_V2_MILESTONE.md), [kiểm thử](../tests/test_chatbot_semantic_refinement.py), [audit snapshot](../scripts/semantic_snapshot_audit.py) và [so sánh](../scripts/compare_semantic_runs.py).

Các JSON mới trong `results/` được liệt kê đầy đủ dưới đây. Các tệp evaluator, fixture và kết quả ngữ nghĩa đã tồn tại vẫn giữ nguyên.

- `semantic_v2_manifest.json`, `semantic_v2_verify.json`.
- `semantic_v2_baseline.json`, `semantic_v2_baseline_audit.json`, `semantic_v2_baseline_stability.json`.
- `semantic_v2_candidate.json`, `semantic_v2_candidate_audit.json`, `semantic_v2_candidate_comparison.json`, `semantic_v2_candidate_stability.json`.
- `semantic_v2_final.json`, `semantic_v2_final_audit.json`, `semantic_v2_final_comparison.json`, `semantic_v2_stability_replay.json`.
- `semantic_v2_revised.json`, `semantic_v2_revised_audit.json`, `semantic_v2_revised_comparison.json`, `semantic_v2_revised_stability_replay.json`.

Lệnh PowerShell tại gốc dự án. Hai lệnh đầu kiểm tra ngoại tuyến, các lệnh tiếp theo cần dịch vụ cục bộ. Dùng tên mới vì evaluator mở tệp ở chế độ tạo độc quyền. Chạy từng lệnh riêng. Với snapshot hiện tại, once trả mã 2 vì hai lỗi tham chiếu. Dùng audit để xem riêng cả hai, không đổi fixture.

~~~powershell
$py = '.\.venv\Scripts\python.exe'
$env:PYTHONUTF8 = '1'
$id = Get-Date -Format yyyyMMdd-HHmmss
$m = 'results/semantic_v2_manifest.json'
& $py -m pytest -q tests/test_chatbot_semantic_refinement.py
& $py -m scripts.compare_semantic_runs results/semantic_v2_baseline.json results/semantic_v2_revised.json --manifest $m --output "results/compare-$id.json"
.\Run.ps1 -NoBrowser
& $py -m scripts.evaluate_semantic_understanding --manifest $m --mode once --output "results/once-$id.json"
& $py -m scripts.semantic_snapshot_audit --manifest $m --output "results/drift-$id.json"
& $py -m scripts.evaluate_semantic_understanding --manifest $m --mode stability --output "results/stability-$id.json"
$env:CHATBOT_LIVE_TESTS = '1'
& $py -m pytest -q tests --ignore=tests/test_semantic_evaluation.py --tb=short -ra "--basetemp=.pytest_cache/qu-$id"
Remove-Item Env:CHATBOT_LIVE_TESTS
.\Stop.ps1
~~~
