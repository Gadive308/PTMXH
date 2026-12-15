# Kiểm toán nghiệm thu Question Understanding v2.0

Ngày 15/12/2026 · Phạm vi chỉ đọc mã, kết quả và đồ thị, chạy hồi quy và lập biên bản. Không tinh chỉnh hay phát hành.

**Kết luận cuối cùng — FAIL theo điều kiện bắt buộc về xác thực ngữ nghĩa.** Các cải thiện trên tập phát triển được xác nhận. Tuy nhiên cùng một bản nháp có mốc thời gian sai có thể đi từ trạng thái bị chặn ở v1.0.0 sang truy vấn không có bộ lọc thời gian ở mã hiện tại. Hai phản ví dụ có thể tái hiện ngoại tuyến. Chưa đo tần suất model tạo ra bản nháp dạng này. Đây là lý do thay đổi đánh giá CONDITIONAL PASS của [mốc trước](SEMANTIC_V2_MILESTONE.md). Không dùng việc thiếu holdout hoặc sai khác tham chiếu để kết luận mã sai.

## 1. Phát hiện chặn nghiệm thu và rủi ro

### A1 · Mất ràng buộc thời gian khi model báo thiếu

Đã dùng cùng JSON giả lập, thư mục tên giả lập có một tổ chức, schema thật và compiler thật trên hai cây mã. Không gọi Qwen hay chạy truy vấn dữ kiện trong phép thử này. [Dữ liệu đầu vào, lệnh Python và đầu ra hai bản](../results/semantic_acceptance_probes.json).

| Đầu vào và trường model | v1.0.0 | Mã hiện tại |
|---|---|---|
| “ABC đã mua lại công ty nào gần nhất?” với as_of và “không có” | InterpretationError | ready, unspecified, biên dịch thành công |
| “ABC đã mua lại công ty nào trong quá khứ?” với historical và “không có” | InterpretationError | ready, unspecified, biên dịch thành công |
| “năm ngoái” với range và “không có” | InterpretationError | InterpretationError |
| Năm 2010 do model tự thêm, câu không có năm | InterpretationError | InterpretationError |
| Câu có “sau năm 2020” với range và “không có” | ready, after | ready, after |

[understanding.py dòng 189–194](../src/vnbizgraph/chatbot/understanding.py#L189) chuẩn hóa placeholder về unspecified nếu phần còn lại không trúng danh sách dấu hiệu. “Gần nhất” và “trong quá khứ” lọt qua. [question_forms.py dòng 213](../src/vnbizgraph/chatbot/question_forms.py#L213) chỉ xét một số mốc hẹp sau “từng” hoặc “trước đây”. [cypher.py dòng 109](../src/vnbizgraph/chatbot/cypher.py#L109) trả điều kiện true khi thời gian không được chỉ định. Với yêu cầu mới nhất, kế hoạch cũng không có sắp xếp hay giới hạn. Điều kiện nghiệm thu cấm làm yếu xác thực ngữ nghĩa, kể cả khi thao tác vẫn là đọc an toàn.

### A2 · Phụ thuộc quy tắc và cách diễn đạt

- Đối chiếu diff và literal trong năm module thay đổi với câu, lượt dẫn nhập, tên, ID neo, mã ca, tên fixture và import evaluator. Không phát hiện bảng tra đáp án, ngoại lệ theo tên thực thể hoặc nhánh theo mã ca. Phân tích tĩnh không chứng minh được khả năng khái quát.
- Hai câu hỏi lại trong [question_forms.py dòng 35–41](../src/vnbizgraph/chatbot/question_forms.py#L35) trùng nguyên văn hai mẫu đã được [scorer chấp nhận dòng 144–145](../scripts/semantic_scoring.py#L144). Mẫu chọn theo ngữ nghĩa quản lý và cấp tổ chức, không tra ID. Cả hai vẫn qua kiểm tra khái niệm. Có phụ thuộc vào văn phong đã duyệt, nên SD045–046 chưa đủ chứng minh xử lý nhiều dạng mơ hồ.
- Đếm tĩnh vị trí gọi search, match, fullmatch, findall, finditer, compile và sub của re trong năm module tăng từ 70 lên 84. Riêng question_forms tăng 25 → 37 và understanding 30 → 32. Đây là số vị trí gọi, không phải số quy tắc độc lập. Các mẫu phân tích chiều, sở hữu lồng nhau và đơn vị đếm có cơ sở ngôn ngữ. Rủi ro cao nhất là suy rằng không có điều kiện khi không khớp từ khóa, đã xảy ra ở A1.
- [understanding.py dòng 367](../src/vnbizgraph/chatbot/understanding.py#L367) bỏ chuỗi “không” ở trường clarification. Trong phép thử không có mơ hồ thực tế, bản cũ dừng hỏi lại, bản mới biên dịch được. Điều này giảm mức thận trọng. Không coi phép thử đó là bằng chứng một câu trả lời thực tế sai.
- Validator chặn aggregate trong direct/multi-hop chặt hơn. Compiler chỉ cho phép bước hai chiều với CODESHARES_WITH và cùng nhãn hai đầu. Không phát hiện thay đổi cho phép Cypher tùy ý, bỏ kiểm tra nhãn/ID hoặc sửa scoring để tăng điểm.

## 2. Nguồn gốc kết quả và tính toàn vẹn

- Tag v1.0.0 và HEAD đều là `e655976fa9f202ded03d654bbff0d899f4d98216`. Đối chiếu [baseline](../results/semantic_v2_baseline.json) với [revised](../results/semantic_v2_revised.json). Tệp có hậu tố final là lần đo trung gian, không phải mã nghiệm thu. Baseline lịch sử tại `4e174eae` thuộc snapshot khác.
- 21 hash module chatbot ở [audit baseline](../results/semantic_v2_baseline_audit.json) khớp Git sau xử lý CRLF. 21 hash ở [audit revised](../results/semantic_v2_revised_audit.json) khớp cây hiện tại. Hai bộ khác đúng năm tệp answers, cypher, query_planning, question_forms, understanding. Cả hai lượt ghi cùng HEAD vì không commit mã ứng viên. Hash nguồn nằm trong audit kèm theo, không được ký hoặc đóng dấu trực tiếp vào từng lượt. Đây là giới hạn truy nguyên.
- Cấu hình hai lượt khớp nhau và khớp Settings hiện hành. Ollama 0.40.22, `qwen3:4b-instruct`, 4.022.468.096 tham số theo metadata cục bộ, digest `0edcdef34593eac1aa2be9c7d06c432dcf81945adca5eca2f27662c18f168ba0`. Context 4096, temperature 0,1, 120 giây, một retry, tối đa 4 bước, 100 kết quả, dự phòng 512 token và biên 128. Không có bằng chứng cùng seed hay cùng trạng thái nóng của GPU.
- Fixture 1.0, SHA-256 `2175d51a8a68e9f79b7f95d46f1a2fb44d370759f95a3ac08f81289a2629c696`, giao thức và evaluator 1.1. Đã kiểm tra quota, nhóm, câu và tiền cảnh có trace, ba hash script, hash hồ sơ review, các tổng hợp từng nhóm, từng lượt và phép chấm lại tám trường từ observed. Đối chiếu lại [so sánh được lưu](../results/semantic_v2_revised_comparison.json). Các trường tuple đã tuần tự hóa thành JSON được phục hồi trước khi chấm lại. Không sửa scorer hay expected. Không quay lại chạy benchmark sinh câu.
- Năm hash snapshot cũ khớp blob Git lịch sử khi tính đúng xuống dòng. Bốn tệp thay đổi ở bản phát hành gồm nodes, edges, evidence và chatbot_schema. [Manifest bổ sung](../results/semantic_v2_manifest.json) chỉ khác manifest cũ ở snapshot_hashes. Cả hai lượt dùng cùng snapshot phát hành `e9f449833b83ec83148811f1703c2ec4f0799719d5c87b1099e8f2bd1b38eeb3`.
- Chế độ once có hai evaluation_error trước model. Có 46 phiên thực thi, 49 lượt gồm lượt dẫn nhập. Tính lại điểm không gộp audit chẩn đoán hay 21 lần lặp. Live ổn định 21/21 thuộc ứng viên đầu. [Replay](../results/semantic_v2_revised_stability_replay.json) có cùng hash nguồn với mã hiện tại, là phép kiểm tra bản nháp đã có, không phải 21 lần sinh mới trên mã cuối.

## 3. So sánh cùng quần thể

[Chi tiết giao, các ca mất và thêm quan sát, thời gian, hash](../results/semantic_acceptance_metrics.json). Với từng chỉ số, giao chỉ gồm ID được chấm pass hoặc fail ở cả hai bản. Số giao thay đổi theo chỉ số. Tử số là số đạt, trừ hai dòng ghi số lỗi. Cột riêng dùng mẫu số quan sát thực tế.

| Chỉ số | Baseline riêng | Revised riêng | Baseline trên giao | Revised trên giao |
|---|---:|---:|---:|---:|
| Khớp đủ ngữ nghĩa | 22/43 | 45/45 | 22/43 | 43/43 |
| Intent | 42/44 | 46/46 | 42/44 | 44/44 |
| Tên từ draft Qwen | 30/41 | 31/43 | 30/41 | **29/41** |
| Tên sau chuẩn hóa và mở rộng | 36/41 | 43/43 | 36/41 | 41/41 |
| Linking theo vai trò và ID | 36/41 | 43/43 | 36/41 | 41/41 |
| Loại quan hệ | 32/39 | 41/41 | 32/39 | 39/39 |
| Chiều | 21/38 | 40/40 | 21/38 | 38/38 |
| Thứ tự, độ sâu và nhãn | 21/38 | 40/40 | 21/38 | 38/38 |
| Aggregation và đơn vị | 35/41 | 43/43 | 35/41 | 41/41 |
| Xếp hạng | 1/1 | 1/1 | 1/1 | 1/1 |
| Thời gian | 39/39 | 41/41 | 39/39 | 39/39 |
| Làm rõ | 0/2 | 2/2 | 0/2 | 2/2 |
| Truy xuất hoặc dừng đúng | 23/44 | 46/46 | 23/44 | 44/44 |
| Trả lời có căn cứ | 19/44 | 42/42 | 19/42 | 42/42 |
| Lỗi invalid_plan | 4/44 | 0/46 | 4/44 | 0/44 |
| Lỗi khẳng định thiếu hỗ trợ | 0/42 | 0/42 | 0/40 | 0/40 |
| Đầu cuối | 18/43 | 41/41 | 18/41 | 41/41 |

Trên toàn bộ 48 ca giao, khớp ngữ nghĩa đạt 22 → 45 và đầu cuối đạt 18 → 41. Mã cuối có 3 ca chưa kết luận ngữ nghĩa, 7 ca chưa kết luận đầu cuối. Trên giao, tỷ lệ khớp ngữ nghĩa là 51,2% → 100%, đầu cuối 43,9% → 100%. Đây là tỷ lệ có điều kiện. Không có bằng chứng đạt 100% trên 48 ca.

Khớp đủ là phép tổng hợp bổ sung của tám trường intent, relations, ordered_plan, direction, entity_linking, aggregation, ranking, temporal. Chỉ cần một trường sai thì ca sai, nếu không sai nhưng còn trường chưa quan sát thì giữ chưa quan sát. Không bao gồm câu chữ làm rõ, chất lượng nguồn hoặc độ đầy đủ của câu trả lời. 8/8 ca nhiều bước của revised đạt đầu cuối so với 3/8 của baseline. Chỉ số thời gian gồm cả câu không có ràng buộc. Riêng bốn câu thời gian đều nhận diện đúng mốc ở hai bản, truy xuất đúng tăng 2/4 → 4/4.

**Thay đổi độ phủ.** SD008 và SD030 có thêm quan sát nhờ tránh được lỗi diễn giải. SD028 và SD044 có thêm draft thay vì dừng trước model. SD024 thêm chức danh vào danh sách tên thô, sau đó được loại đúng. SD010 và SD037 chuyển sang chờ duyệt diễn đạt ở bản mới. Cùng là 0/42 lỗi claim nhưng hai mẫu số chỉ có 40 ID chung. Không coi chưa quan sát là đạt.

| Tầng quan hệ trên giao | N | TP/FP/FN baseline | TP/FP/FN revised | F1 baseline → revised |
|---|---:|---:|---:|---:|
| Draft | 44 | 31/0/14 | 39/0/6 | 81,6% → 92,9% |
| Sau xác thực | 42 | 38/0/5 | 43/0/0 | 93,8% → 100% |
| Bước đã lập | 44 | 27/0/19 | 45/0/1 | 74,0% → 98,9% |
| Hiệu dụng | 39 | 38/0/8 | 46/0/0 | 90,5% → 100% |

Tầng draft và sau xác thực so tập loại. Bước đã lập tính cả quan hệ lặp. Hiệu dụng dùng hints khi không có bước. SD048 dừng đúng do thiếu thực thể, nên vẫn có một FN ở tầng kế hoạch. Không dùng F1 thay kiểm tra chiều hoặc thứ tự.

## 4. Đối chứng đồ thị và bốn câu cần duyệt

[Biên bản Neo4j và evidence](../results/semantic_acceptance_graph.json). Đã chạy verify_cases lần lượt trên cả 48 ca với snapshot khớp phát hành. 40/42 đối chứng cấu trúc khớp, 6/6 ca không cần đường qua kiểm tra tiền đề. Không ghi vào Neo4j và không thay expected.

**SD001 và SD042 là sai khác tham chiếu.** Cùng neo Emotiv `wp:en:50965028`, cùng FOUNDED đi ngược tới Person. Fixture cũ chỉ có Lê Thị Thái Tần qua `edge:fec94aa6e4d7a12a14c4a52a`. Đồ thị hiện hành còn có Geoff Mackellar qua `edge:c0f4b53170c2bde2499d16f1`. [Quy tắc sửa dữ liệu](../scripts/phase82_rules.py#L86) ghi nguồn founder, phân biệt Emotiv với Emotiv Systems. Evidence `ev:c63056792f0474aaaa08e319` gắn cạnh mới có nguồn gốc từ `ev:9a96d979fa704c442fd28f7a` trong mapping 8.2.1. Đây là thay đổi dữ liệu trước mốc hiểu câu hỏi.

Cả hai audit chẩn đoán baseline và revised đều trả đúng hai ID cạnh hiện hành. Tiền cảnh SD042 trả đúng neo. Không có dấu hiệu sai hiểu hay truy xuất ở hai ca. Giao thức khóa dừng trước khi chấm nên vẫn giữ hai evaluation_error, không cộng vào tỷ lệ chính. Không coi chứng cứ dùng chung nguồn là hai nguồn độc lập.

### Phân loại thủ công ngoài điểm máy

Đã đối chiếu loại cạnh, hai đầu lưu, ID evidence, revision, thời gian, coverage và câu trả lời trên mã mới. Không thay đổi danh sách câu đã duyệt của scorer. Đây là đánh giá kỹ thuật của bên kiểm toán, chưa phải phân xử mù của hai người độc lập.

| Ca | Kết luận và căn cứ | Phân loại |
|---|---|---|
| SD010 | FPT Software → ACQUIRED → RWE IT Slovakia, 2014, revision 1263365611. Nguồn mô tả một đơn vị CNTT của RWE. Câu nêu đúng đơn vị và có lưu ý về phạm vi. Không đủ cơ sở khẳng định mua toàn bộ tập đoàn hoặc pháp nhân. Có thể cụ thể hơn về đơn vị CNTT. | Trình bày và giới hạn phạm vi dữ kiện. Không phát hiện sai quan hệ, truy xuất hay phát biểu mua toàn bộ. |
| SD018 | 7 đường, 7 mệnh đề, 7 dẫn nguồn, 7 đường được trình bày. Chỉ 6 đường được đóng gói cho model. Bộ sinh hybrid có thể dùng mệnh đề xác định từ evidence ngoài phần gửi model. | Trình bày thông tin kỹ thuật. Không thiếu kết quả, không phát hiện thiếu nguồn. |
| SD037 | Mua cổ phần tại BIDV năm 2019. Revision 1374008189 nêu KEB Hana Bank và tỷ lệ 15%. Đồ thị dùng tên Hana Bank. Câu hỏi chỉ cần xác định ngân hàng đích. Năm và loại cổ phần đúng. | Trình bày. Chữ “Năm” viết hoa không trùng chuỗi “năm” đã duyệt. Không thiếu trường được hỏi. |
| SD039 | Bổ nhiệm Trương Đình Anh năm 2011. Revision 44518025 nêu nghị quyết của HĐQT Tập đoàn FPT. Hỏi tên người, không yêu cầu tháng và chức danh. | Trình bày, cùng khác biệt chữ hoa. Không phát hiện sai mốc, sai người hoặc thiếu kết quả. |

Không trường hợp nào trong bốn ca chứng minh lỗi hiểu câu hay lỗi truy xuất. Scorer giữ grounded_answer và unsupported_claims ở unobserved. Mức kiểm chứng factual giới hạn ở dữ liệu và trích đoạn trong snapshot.

## 5. SD036 và hợp đồng tổng bậc

Định nghĩa đã khóa là tổng bậc vào và ra trên mọi thực thể, giữ từng quan hệ thuộc dataset vnbizgraph, xếp giảm dần và lấy 10. Một self-loop đóng góp hai khi cộng hai chiều. Snapshot này không có self-loop.

- Đếm độc lập trên Neo4j cho 2.640 nút, 2.731 cạnh và tổng bậc 5.462. Không nút nào khác giữa số cạnh kề và tổng vào + ra trên snapshot này. 20 giá trị [top_degree_neo4j](../src/vnbizgraph/analysis.py#L18) khớp, mười ID đầu theo thứ tự cũng khớp.
- [node_metrics.degree](../src/vnbizgraph/network_metrics.py#L141) dùng đồ thị vô hướng đơn đã gộp quan hệ song song và bỏ self-loop. Khớp số láng giềng riêng biệt của từng nút, tổng 4.964, khác tổng vào + ra ở **310 nút**. Hai trường API cùng tên degree không đủ để suy ra cùng nghĩa.
- SD036 nhận đúng ranking, degree, descending, 10 và VNBusinessEntity. [Planner](../src/vnbizgraph/chatbot/query_planning.py#L163) dùng template analytics, [compiler](../src/vnbizgraph/chatbot/cypher.py#L180) dừng deferred_analytics. [Adapter chấm](../scripts/semantic_scoring.py#L113) đòi degree_definition, trace không có. Đúng hành vi trì hoãn, chưa đủ bằng chứng đúng định nghĩa. Không cộng SD036 vào số ca khớp đầy đủ.

## 6. Chi phí và độ trễ theo giai đoạn

Đối chiếu cửa sổ started_utc đến thời điểm ghi tệp, múi giờ UTC+7, với thứ tự endpoint trong log Ollama cục bộ. Khoảng thời gian baseline 04 giờ 12 phút 16 giây đến 04 giờ 21 phút 23 giây, revised 04 giờ 52 phút 48 giây đến 04 giờ 57 phút 51 giây. Khớp lần lượt 64/64 và 87/87 request. Log máy chủ ghi HTTP 500 sau 120 giây cho lần đầu SD002, trace phía client không có mã phản hồi. Lần gửi lại thành công. Không ghi nhận retry ở revised.

| Chỉ số | Baseline | Revised |
|---|---:|---:|
| Lượt hiểu logic / request generate | 47 / 48 | 49 / 49 |
| Thời gian generate gồm retry, tổng | 349,65 s | 207,91 s |
| Generate thành công, số lượt / tổng / trung vị | 47 / 229,65 s / 4,77 s | 49 / 207,91 s / 4,20 s |
| Sinh trả lời chat, số lượt / tổng / trung vị | 16 / 186,91 s / 9,91 s | 38 / 86,06 s / 1,74 s |
| Cả phiên, tổng / trung vị trên 46 phiên | 545,92 s / 5,31 s | 301,98 s / 6,14 s |

Trên 47 lượt generate thành công cùng ID, vị trí và câu đã giải tham chiếu, trung vị 4,77 → 4,20 giây. Trên 16 lượt chat ứng với cùng câu, trung vị 9,91 → 1,45 giây. Cùng câu không bảo đảm cùng prompt trả lời hoặc điều kiện GPU. Tăng 23 request gồm hai lượt hiểu được phục hồi, bớt một retry, thêm 22 lần sinh câu trả lời.

Đây là thời gian HTTP do máy chủ đo và làm tròn, ghép theo thứ tự vì không có request ID dùng chung. Không phải thời gian toàn module hay thời gian GPU thuần. File once có answer.latency_ms của lượt cuối. Với lượt cuối gọi model, trung vị của bước trả lời là 10,19 giây trên 14 ca và 1,76 giây trên 35 ca. Không cộng hai lần với số đo HTTP. Không có latency_ms của toàn bước hiểu trong báo cáo once. Không quy thời gian dư sau khi trừ chat cho bước hiểu. Không kết luận mã tối ưu tốc độ từ hai lượt này.

## 7. Hồi quy live trên mã cuối

**73/73 ca live đạt, 0 thất bại, 0 lỗi, 0 bỏ qua.** Bật CHATBOT_LIVE_TESTS=1 cho toàn bộ backend trên cùng năm module đã kiểm tra hash. Đối chiếu ID từ marker skipif khi tắt live bằng collect-only với từng testcase trong [JUnit](../results/semantic_acceptance_live.xml). Khớp 73 ID duy nhất, không thiếu ca nào. [Danh sách và thời gian từng ca live](../results/semantic_acceptance_live_subset.json).

| Nhóm | Đạt / tổng |
|---|---:|
| Adapter | 2/2 |
| Hiểu câu hỏi | 10/10 |
| Linking, planning, schema | 3/3 |
| Cypher và remediation | 6/6 |
| Orchestrator | 10/10 |
| Evidence | 3/3 |
| Context và context remediation | 11/11 |
| Trả lời | 22/22 |
| Dịch vụ phiên | 5/5 |
| Phase 4.7 kiểm tra giao dịch đọc | 1/1 |

Toàn bộ backend **523/523** gồm 450 ngoại tuyến và 73 live, 595,05 giây, mã thoát 0. Một cảnh báo deprecation từ Starlette TestClient về httpx. Không thay phiên bản thư viện. Evaluator lịch sử chạy riêng **29/29**, 0,49 giây. Đã xác nhận hash năm blob Git và dùng thư mục tạm làm gốc đọc snapshot lịch sử cho evaluator trong tiến trình pytest. Không đổi manifest, registry hay checkout. Bộ kiểm thử hiện có chưa bắt được A1.

Để kiểm tra lại backend khi launcher đã chạy và dùng đường dẫn báo cáo mới, tại thư mục gốc chạy trong cửa sổ PowerShell riêng.

~~~powershell
$env:CHATBOT_LIVE_TESTS='1'
$env:PYTHONUTF8='1'
$id=Get-Date -Format yyyyMMdd-HHmmss
.\.venv\Scripts\python.exe -m pytest -q tests --ignore=tests/test_semantic_evaluation.py --tb=short -ra "--basetemp=.pytest_cache/acceptance-$id" "--junitxml=results/acceptance-$id.xml"
.\.venv\Scripts\python.exe -m scripts.verify_phase82_runtime
~~~

## 8. Tính bất biến và quyết định

- Trình kiểm chứng chỉ đọc xác nhận toàn bộ snapshot, metadata nút, cạnh, liên kết evidence, schema, analytics, CSV/JSON và cộng đồng khi kiểm toán và sau hồi quy. Cả hai lần đều trả 2.640 nút, 2.731 cạnh, 260 cộng đồng. Neo4j cảnh báo định dạng propertyTypes ở phiên bản chính tiếp theo, không có sai khác schema.
- Manifest tại `F:\Project\ptmxh-release-final\release-sha256.json` có SHA-256 `24AB7BDDE29F493DE8D1A45D76FF1F482BEF5FD3180D1BF76795838E5DEF8124`. Đủ 134 tệp có hash và chính manifest, 135 tệp, 20.057.368 byte. Không thiếu, thừa hay lệch hash. 84 tệp frontend trong gói khớp workspace. Các tệp dữ liệu, kết quả mạng, mã phân tích, config và provider không có khác biệt với bản phát hành. Các tệp đóng gói khác workspace chỉ có năm module chatbot đã nêu. Model digest khớp hai audit. Không có thay đổi sản xuất trong đợt kiểm toán. Đã dừng web, Ollama và Neo4j do phiên này mở.
- **Chặn nghiệm thu kỹ thuật** vì A1 có thể làm rộng yêu cầu mà không cảnh báo. **Giới hạn đánh giá** gồm hai oracle lỗi thời, bốn câu cần phân xử riêng theo giao thức, một hợp đồng thiếu định nghĩa và chưa có holdout độc lập. Không điều chỉnh điểm máy để bù các giới hạn này.
- **Mốc tiếp theo đề xuất** là xử lý riêng tính bảo toàn ràng buộc thời gian khi được cho phép. Tiêu chí đóng là không biên dịch truy vấn bỏ điều kiện với cả hai phản ví dụ, duy trì các trường hợp kiểm soát và xác nhận lại hồi quy. Sau khi khóa mã, chuyển [giao thức holdout](SEMANTIC_HOLDOUT_ACCEPTANCE_PROTOCOL.md) cho bên giữ đề độc lập. Chưa soạn câu, chưa đóng băng hay chạy tập riêng. Không bắt đầu bất kỳ mốc mới nào trong phiên kiểm toán.
