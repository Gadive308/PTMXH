# Milestone 9.12 · Kiểm toán kiến trúc và mức phụ thuộc quy tắc của GraphRAG

**16/12/2026 · integration/v2 · Chỉ kiểm toán ngoại tuyến.** [Kiểm kê quy tắc](GRAPH_RAG_RULE_INVENTORY.md) · [Dữ liệu, ma trận 48 ca và kiểm tra P1–P9](../results/architecture_audit_912.json) · [Đề xuất 9.13](MILESTONE_9_13_REMEDIATION_PLAN.md)

## Kết luận cho mười câu hỏi

1. **Kiến trúc lai, quyền quyết định thực thi thuộc mã tất định.** Model đề xuất nghĩa trong không gian đã lọc và chọn cách diễn đạt. Mã quyết định cả những phần mang nghĩa như loại cạnh được phép, thứ tự, hướng, đơn vị đếm, phạm vi và sự kiện có thể khẳng định. Không thể quy một tỷ lệ phần trăm “suy luận” cho từng bên.
2. **Cần giữ các bất biến.** Kiểm schema và binding, tách phiên, giới hạn độ sâu và ngân sách, hỏi lại khi đa nghĩa, compiler dùng mẫu tham số, kiểm bằng chứng, thời gian, nguồn, cảnh báo và từ chối khi thiếu căn cứ. Xem 14 họ A trong kiểm kê.
3. **Lỗi có bằng chứng.** R25 chặn đường hợp lệ khi còn từ “qua”. R05/R07/R15 có thể khóa metric hoặc ghi đè metric đúng. R12 không thu hẹp đích quá rộng của Luna ở SD011. Lỗi thứ ba là bỏ sót sửa, khác với việc phá draft đúng. R39 ảnh hưởng phép đo SD036.
4. **Rủi ro khái quát hóa.** Từ đồng nghĩa, tên chứa chức danh, vị trí tác nhân bị động, sở hữu lồng, đại từ và nhiều mốc thời gian phụ thuộc mẫu. P4–P8 định vị giới hạn, chưa đo tần suất lỗi thực địa. Chưa đủ bằng chứng loại E.
5. **Vì sao Luna không tăng điểm cuối?** Lợi thế 8 draft khớp mất đi khi Qwen được sửa ở 23 ca và Luna ở 14 ca. Cả hai đi đến cùng 46 kế hoạch quan sát được, cùng truy xuất và chữ ký claim. Nhãn SD011 làm Luna mất một điểm dù cùng trả VinFast năm 2023.
6. **Có suy luận nhiều bước trong phạm vi mẫu.** Có duyệt thật, phục hồi bước lặp và chiều. Biểu diễn hiện tại thiếu thứ tự tường minh, ràng buộc từng bước và biến trung gian nên chưa đủ cho truy vấn tổ hợp tổng quát.
7. **AG rất hẹp cho mục tiêu giải thích.** Model chọn biến thể cho từng ô có sẵn. Cách này phù hợp trả lời có dẫn chứng, hạn chế giải thích xuyên nhiều đường. Chưa có bằng chứng cần nới để tăng độ đúng trên development.
8. **Thay đổi có căn cứ.** Chọn phương án A, thống nhất phân tích đường đi, phân biệt đại lượng với phạm vi, giải nhãn đích theo vai trò. Chưa đủ cơ sở thay toàn bộ tầng hiểu câu.
9. **Giữ nguyên** giới hạn học thuật ≤9B, Qwen3 4B làm đối chứng phù hợp, runtime local 16.384 và remote 131.072, an toàn truy vấn, snapshot, đối chứng, scorer, API và cơ chế dẫn nguồn. Tổng tham số Luna chưa xác minh.
10. **9.13 tối thiểu** gồm C1–C3 và các kiểm thử âm, dương, bảo toàn hợp đồng đi kèm. O1–O4 độc lập, cần quyết định riêng. Chưa triển khai.

## Phương pháp và giới hạn chứng cứ

- **Quan sát** từ [9.8](MILESTONE_9_8_ACCEPTANCE.md), [9.10](MILESTONE_9_10_ACCEPTANCE.md), [9.11](MILESTONE_9_11_MODEL_COMPARISON.md), [cặp đã chấm](../results/mp911_comparison.json), [chẩn đoán lỗi](../results/mp911_error_analysis.json) và [hiệu năng](../results/mp911_performance.json). Đã kiểm SHA-256 của 27 tệp theo current_sha256 và ba tệp đánh giá, cùng [báo cáo local](../results/ag98_final_development.json), [trace local](../results/ag98_final_trace.json) và [lượt remote](../results/mp911_remote_development.json). Tất cả khớp bản ghi 9.11. Giữa cây local cũ và cây 9.11 có 24/27 hash trực tiếp giống nhau. Phạm vi khác ở config, models và launcher đã được 9.11 đối chiếu. Xác nhận snapshot kế thừa từ 9.11.
- **Tái hiện** bằng hàm thật với schema lưu cục bộ, đối tượng trả JSON cố định, ID giả khi cần, chặn kết nối socket. P3 và P9 phát lại draft đã lưu. P1/P2/P4 thay đầu vào có kiểm soát. P5–P8 chỉ đo helper. Không chạy model, DB, benchmark, không tạo hay xem holdout. Mọi câu thử đều đã lộ cho người thiết kế, chỉ dùng chẩn đoán.
- **Suy luận** về nguyên nhân dựa trên mã và đối chiếu cặp. Thiếu can thiệp tắt từng rule, nhiều lần chạy, log từng bước giữa và so sánh trên mẫu độc lập. Không suy ra năng lực theo kích thước model hay độ chính xác ngoài tập.
- Dùng [kiến trúc](ARCHITECTURE.md), [hợp đồng QU](QU_INTEGRATION_CONTRACT.md) và [API](API_CONTRACT.md) để đối chiếu với mã. Các đường dẫn dưới đây tính từ [thư mục chatbot](../src/vnbizgraph/chatbot/). Dòng mã theo cây lúc kiểm toán. Rxx tra trong bản kiểm kê.

## Dòng dữ liệu và quyền quyết định

Trước QU, `service.py:38–49 ask` phối hợp phiên. `session.py:36–100 capture_turn, related_history` và `104–171 resolve` chọn lịch sử, giải tham chiếu hoặc hỏi lại. `orchestrator.py:95–146 run` điều phối, kiểm ngân sách bắt buộc, ghi lỗi theo tầng. Phải giữ cả nguyên văn và câu đã giải tham chiếu. Lỗi tiền ngữ có thể làm sai ngay đầu vào QU.

| Tầng và nguồn | Phụ thuộc, đầu vào → đầu ra | Model và quyết định tất định | Điểm hỏng hoặc mất thông tin |
|---|---|---|---|
| 1. QU · understanding.py 108–121, 319–367 interpret, models.py 135–143 generate_json | Câu đã giải, lịch sử vừa ngân sách, schema → _Draft | Model chọn intent, tên, nhãn, hints, hops, thời gian, phép toán, ranking, metric và làm rõ trong schema động. Mã lọc từ vựng trước lời gọi | Danh sách tối đa 0 cấm khái niệm ngay cả khi model nhận ra. Draft sai kiểu không vào refinement. |
| 2. Tinh chỉnh · understanding.py 197–305, 368–475 _refine_relation và interpret | Draft, câu và mẫu tiếng Việt → từ điển giá trị đã chỉnh | Không gọi model ở các bước sửa. Nhận dạng, đếm, tên, target, thời gian, metric, chia sẻ và khám phá có thể thay đề xuất | Nhiều lần ghi cùng trường. Xóa clarification, sắp và gộp hints, mất thứ tự và số lần. |
| 3. Liên kết · entity_linking.py 41–113 qualify_mentions, link, query_planning.py 111–113 | Interpretation hợp lệ và danh mục → tên mở rộng, Link, ứng viên và ID | Model đã chọn span và có thể gắn nhãn. Mã đối chiếu toàn tên, alias, gần đúng, mơ hồ | Không cứu được tên đã mất. Loại gợi ý sai có thể lọc ứng viên đúng. |
| 4. Xác thực nghĩa · understanding.py 127–173 consistent, 469–493, orchestrator.py 118–132 | Trường đã chỉnh → Interpretation hoặc lỗi. Sau liên kết kiểm lại binding phiên | Kiểm chéo ý định, metric, đếm, nguồn thời gian và ngoài phạm vi. Model phụ chỉ hỗ trợ từ chối trong nhánh hẹp | Xảy ra cả **trước** liên kết và sau đó. StageError chỉ giữ loại lỗi và nguyên nhân cấp lớp. |
| 5. Lập kế hoạch · query_planning.py 39–95, 115–257 plan_linked | Câu, Link, Interpretation, mẫu có hướng → QueryPlan hoặc dừng | Không lời gọi model. Mã chọn template, vai trò, chiều, hoán vị hợp lệ duy nhất, đích, đơn vị đếm, độ sâu | Cần đọc lại câu để lấy nghĩa thiếu trong JSON. Mẫu đường có thể phủ quyết intent đúng. |
| 6. Biên dịch · cypher.py 109–140 _temporal, 148–322 compile | Plan và schema → mẫu Cypher, tham số hoặc PlanRejected | Kiểm độc lập template, hướng, ID, độ sâu, giới hạn, thời gian và count. Hoãn analytics | Không hỗ trợ mọi kết hợp trường hợp lệ ở QU. Trạng thái ready chưa đảm bảo có truy vấn. |
| 7. Neo4j · cypher.py 327 trở đi execute_detailed, _collect, database.py 29–31 _read | Truy vấn đã kiểm → node, cạnh, đường, đếm, kết quả bất định hoặc trạng thái | Chỉ đọc mẫu, không LLM. Phân biệt thiếu thời gian, thiếu dữ liệu và dừng trước đọc | Giới hạn dòng và snapshot ảnh hưởng độ đầy đủ. Không tìm thấy không đủ để bác bỏ sự kiện. |
| 8. Context · evidence.py 79–204, 221–299 bundle, temporal_evidence.py 48–89 evaluate, context_budget.py 156–222, 240–400 | Đường, evidence, thời gian, lịch sử và ngân sách → gói có nguồn, chẩn đoán | Xếp hạng, cách ly ID mâu thuẫn, chia sẻ tham chiếu, đóng gói theo đường. Không để model chọn sự kiện | Mất lịch sử hoặc đường thiếu nguồn, có thể thiếu ngữ cảnh bắt buộc. So retrieved, supported, packed và displayed riêng. |
| 9. AG · orchestrator.py 82–93 answer, answers.py 192–259 _path_slots, 336–434 _answer | Retrieval, gói và trạng thái → claim, câu, nguồn | Mã dựng nội dung và ứng viên. Model chọn biến thể trên một nhóm đủ dữ kiện. Đếm và trạng thái theo mẫu. Analytics dùng nhánh riêng | Chỉ một nhóm được model diễn đạt, ít chỗ cho lý giải nhiều nguồn. |
| 10. Xác thực phản hồi · answers.py 124–178 _realize, 435–497, contracts.py 201–217, graph_view.py 6–33 project, ../api.py 132–149 chat | JSON ứng viên, claim, số liệu bao phủ → GroundedAnswer và hình chiếu UI | Kiểm khóa, enum, stop và token trong AG, dùng dự phòng, ghép cảnh báo và dẫn nguồn. API đóng gói | Kiểm hợp đồng không xác nhận sự thật độc lập. Không có bộ phán xét ngữ nghĩa tự do ở cuối. |

**Các ranh giới đáng chú ý.** `Interpretation` vừa là sản phẩm QU vừa là đầu vào chưa đủ cho planner. Đọc lại câu được hợp đồng QU yêu cầu để bảo toàn các điều kiện, nhưng nhận diện lại cùng ý bằng hai mẫu khác nhau tạo lỗi R25. `result.understanding` bị thay khi mở rộng tên. Planner còn có thể tạo bản request riêng khi kiểm thời gian ở dòng 158–164. Do vậy không thể xem cặp raw/validated là trước và sau một hàm duy nhất. Ngược lại, kiểm lại binding ở compiler là phòng vệ cần thiết vì plan có thể được tạo ngoài orchestrator.

## Từ draft đến phán quyết

Dùng `pairs[id].{local,remote}` và kiểm lại bảng chuyển từ hai véc-tơ `raw_fields`, `validated_fields`. Giữ 48 ID, hai đối chứng Emotiv SD001 và SD042 lệch số cạnh tham chiếu (1 so với 2) dừng trước QU. Chỉ 46 lượt cuối có cặp. Ba lượt tiền đề phục vụ phiên không cộng vào mẫu. “Khớp” dưới đây tính trên 10 trường chẩn đoán, gồm cả giá trị rỗng hoặc mặc định. Chuẩn hóa chuỗi tên theo thứ tự, quan hệ theo tập, thời gian theo mode và năm, phạm vi ranking rỗng quy về VNBusinessEntity. Không tính nhãn từng mention, hướng, thứ tự bước, binding ID và đơn vị đếm như quyết định draft độc lập.

| Chuyển trên 10 trường | Qwen3 4B | Luna |
|---|---:|---:|
| Khớp và giữ khớp | 23 | 31 |
| Lệch rồi khớp | 23 | 14 |
| Khớp rồi lệch | 0 | 0 |
| Lệch còn lệch | 0 | 1 (SD011) |
| Không quan sát | 2 | 2 |

Hai bên cùng giữ đúng 14, cùng được sửa 6, chỉ Qwen cần sửa khi Luna đã khớp 17, chỉ Luna cần sửa khi Qwen đã khớp 8, còn một ca Qwen đúng và Luna lệch. Tất cả 8 câu multi_hop SD023–030 được Qwen sửa, Luna khớp ngay 7 và được sửa ở SD025. Việc sửa đồng thời nhiều trường trên một câu không tương đương nhiều ca thành công độc lập.

| Trường trên 46 | Qwen trước → sau | Luna trước → sau |
|---|---:|---:|
| Intent | 36 → 46 | 44 → 46 |
| Chuỗi tên | 35 → 46 | 43 → 46 |
| Tập quan hệ | 41 → 46 | 46 → 46 |
| Số bước | 37 → 46 | 43 → 46 |
| Nhãn đích | 43 → 46 | 36 → 45 |
| Aggregation | 44 → 46 | 46 → 46 |
| Chiều xếp hạng | 46 → 46 | 46 → 46 |
| Limit | 46 → 46 | 46 → 46 |
| Analytics | 46 → 46 | 46 → 46 |
| Temporal | 41 → 46 | 45 → 46 |

**Bị bác sau khi khớp.** Trong 23 và 31 draft khớp, semantic lần lượt 22 và 30 pass, mỗi bên một thiếu quan sát SD036. Không thấy diễn giải đúng bị bác sai trên phần chấm được. SD035–036 hoãn analytics có chủ đích, SD047 ngoài phạm vi, Luna còn SD048 cần làm rõ và SD040 thiếu chứng cứ thời gian. Đây là kết quả đúng theo điều kiện dừng. Không đủ log để loại trừ thay đổi tạm thời, lỗi nghĩa ngoài mười trường hay suy ra draft thật trong các lần QU lỗi. P1/P2/P4 cung cấp phản ví dụ **ngoài** 46 cặp.

**Chỗ hai model hội tụ.** Sau QU, 19 cặp còn khác nhau trong JSON, 18 khác mentions, 2 khác expected_label, có giao nhau. Chỉ SD011 và SD036 khác ở `observed`. Tất cả có cùng `plan` theo phép chiếu lưu của 9.11, không chứng minh mọi thuộc tính nội bộ giống nhau. Mỗi bên có 28 neighbors, 8 typed_path, 4 aggregate, 2 analytics, 3 clarification và 1 insufficient_data. Không có bounded_path trong 46 ca. Điểm cao ở typed_path không kiểm tra cửa nhận diện đường của 9.10.

| Chỉ số đã chấm | Qwen | Luna | Diễn giải |
|---|---:|---:|---|
| Semantic | 45/48 | 44/48 | 3 thiếu quan sát mỗi bên, Luna sai SD011 |
| Liên kết, chiều, thời gian | 43/43, 40/40, 41/41 | 43/43, 40/40, 41/41 | Các mẫu số áp dụng khác nhau |
| Bước có thứ tự kèm đích | 40/40 | 39/40 | Nhãn đích có thể sai dù chiều đúng |
| Truy xuất hoặc dừng đúng | 46/48 | 46/48 | Bao gồm từ chối và làm rõ đúng |
| Có căn cứ | 43/48 | 43/48 | 5 thiếu quan sát, 43 ca chấm được không phát hiện claim thiếu nguồn |
| Đầu cuối | 42/48 | 41/48 | 6 thiếu quan sát mỗi bên. Một fail thực ở Luna |

Ngoài Emotiv và SD036, SD010 cần xét câu cảnh báo phạm vi mua lại, SD037/039 cần xét cách diễn đạt năm theo `scripts/semantic_scoring.py:135–185 audit_prose`. Không tự đổi các ca này thành pass. Ba phiên quan sát SD041/043/044 giữ được tiền đề. SD042 thiếu đối chứng.

## Kế hoạch giống nhau có làm mất nghĩa?

**Cần phân biệt ba hiện tượng.** Bảng `benchmark.projection_audit` liệt kê các ID và trường thực sự khác nhau.

| Hiện tượng | Bằng chứng | Ý nghĩa |
|---|---|---|
| Khác biểu diễn, cùng quyết định trên snapshot | 18 cặp khác mention chỉ ở label. Cùng chuỗi tên, Qwen Organization, Luna VNBusinessEntity. Cả 46 cặp có bindings quan sát giống nhau. | `entity_linking.py:88–94` lọc ứng viên theo nhãn có trong tập nhãn. Một tổ chức có thể thỏa cả hai. Sau khi liên kết, planner dùng nhãn của nút đã giải để nối bước ở `query_planning.py:218–251`. 17 cặp khác QU có toàn bộ observed giống nhau. Nhãn rộng vẫn có thể gây nhập nhằng khi có thực thể đồng tên. |
| Mất thông tin ở **bản ghi** | `scripts/evaluate_semantic_understanding.py:202–203` chỉ lưu state, template, steps và reason. `query_planning.py:22–36,124–137` giữ thêm request, links, entity_ids, max_hops, limit, count_target, distinct_endpoints, path_direction, allowed_patterns và clarification_kind. | Cả 46 bản chiếu bằng nhau. Không được suy ra QueryPlan đầy đủ hoặc tham số Cypher bằng nhau. SD011 thuộc cả nhóm khác mention và nhóm khác đích, SD036 chỉ khác đích. |
| Mất nghĩa hoặc không biểu diễn được **trong pipeline** | `understanding.py:413` bỏ thứ tự và lặp của hints. `query_planning.py:210–255` phục dựng từ câu và mẫu. P5 mất một bước ở helper, P2 biến phạm vi thành metric. | Có giới hạn thực ngay trước kế hoạch. Không thể gán mọi hội tụ cho việc planner xóa nghĩa. P9 cho thấy khôi phục thành công trong mẫu quen thuộc. |

**SD011.** “VinES đã sáp nhập vào doanh nghiệp tiếp nhận nào?” có đích Qwen Organization và Luna VNBusinessEntity từ draft đến validated. P3 phát lại đúng cả hai. `requested_label` không khớp khi có “tiếp nhận” chen giữa. SD038 và SD041 sau giải tham chiếu có “doanh nghiệp nào” nên thu hẹp đúng cùng loại draft rộng. Cả hai đích cùng thỏa mẫu cuối Organization có nhãn cơ sở, tạo neighbors với MERGED_INTO outgoing. `cypher.py:193–207,280` vẫn đưa expected_label vào tham số `$expected` và kiểm nhãn đích. Theo mã, hai giá trị lọc khác nhau dù tập kết quả ở đây trùng. Không có log đầy đủ tham số trên dây. `scripts/semantic_scoring.py:75,99–100` ưu tiên nhãn tường minh, nên Luna trượt ordered_plan, semantic và đầu cuối. Đây là sai khác ngữ nghĩa có thật về độ cụ thể, chưa gây sai sự kiện.

**SD036.** Ranking “mọi loại thực thể” cho đích VNBusinessEntity so với null. Phạm vi được chuẩn hóa tương đương trong chẩn đoán. Cả hai giữ `degree_definition = in_degree + out_degree`. `observe` không xuất trường này, nhưng `semantic_checks` cần nó ở dòng 110–115. Giữ kết quả thiếu quan sát. Cả SD035 và SD036 đi vào analytics với cờ trả snapshot tắt ở 9.11. Không suy ra đã trả được mọi câu analytics từ chỉ số retrieval.

## Phụ thuộc quy tắc, tính tổ hợp và khả năng khái quát

**Mức phụ thuộc thực tế.** Sau schema đã lọc, 23/46 draft Qwen và 14/46 draft Luna chuyển từ lệch sang khớp. Đây là số ca có thay đổi cần thiết để đạt chuẩn mười trường của bản ghi. Không thể tính chúng thành số đáp án sẽ mất nếu tắt refinement. Ngay cả draft khớp vẫn cần mã chọn ID, dựng bước và kiểm bằng chứng. Không có nhánh nào để model tự chọn câu Cypher. Số nhóm quy tắc không đo tần suất hay đóng góp nhân quả. Đặc biệt, 46/46 khớp metric draft gồm nhiều danh sách rỗng bị giới hạn trước khi sinh.

**Hai lỗi 9.10.** Đối chiếu [bản ghi smoke](../results/milestone_9_10.json) với P1–P2.

- **Đường kết nối.** Câu “Alain Kittler và The Society Management có liên hệ gì với nhau qua tối đa 2 bước?” đã có intent path_search nhưng bị hỏi lại. P1 cố định hai đầu và độ sâu 2. `connection_question` bỏ “tối đa 2 bước” còn “qua”, nên khớp toàn câu thất bại. Bỏ riêng “qua” cho bounded_path. “Tìm đường đi giữa …” cũng không khớp helper nhưng qua cửa từ “đường” ở planner dòng 195. Hai biến thể đòi đúng 2 bước hoặc có hướng bị từ chối đúng. Lượt explicit 9.10 có hai cạnh và hai nguồn, còn lưu ý tên hiển thị liên kết wiki ở cạnh công ty mẹ. Lỗi dừng ở lập kế hoạch trước đọc graph.
- **Đường đi trung bình.** “Đường đi trung bình trong thành phần liên thông lớn nhất là bao nhiêu?” gặp ValidationError ở QU, thiếu raw. P2 đưa đúng một metric average_path_length thì schema giới hạn 0 phần tử. Đưa danh sách rỗng với network_metrics thì `consistent` báo thiếu metric. Thêm “của đồ thị” cho phép hai metric, nhưng dòng 416 ghi đè đề xuất đúng thành average_path_length và components. Planner ready, `answer_analytics` hoãn do đòi đúng một metric. `analytics.py:118–120` đã có nhánh đọc average_shortest_path_lcc. Biến thể chỉ hỏi độ dài trung bình của đồ thị qua được bước lập kế hoạch. P2 chưa kiểm số liệu trả về. Hai đường lỗi đầu đều khả dĩ, chưa biết draft thật đi đường nào.

**Q10 9.8.** [ag98_final_quality](../results/ag98_final_quality.json) ghi “Tra cứu doanh nghiệp Lưu Ly QXTR.” lỗi InterpretationError do ValidationError ở QU. [Phân tích 9.11](MILESTONE_9_11_MODEL_COMPARISON.md) xác nhận thiếu khớp tên hoặc alias chính xác, draft entity_info hợp lệ đi qua thử nghiệm và lượt Luna 32K cũ trả entity_not_found. Cấu hình khác, thiếu draft lỗi và vị trí trường. Không thể quy trách nhiệm cho model, linker hay một rule cụ thể. Q10 khác SD010.

**Mức tổ hợp.** P9 phát lại SD023, Qwen ban đầu dự đoán quan hệ trực tiếp một bước SUBSIDIARY_OF. Refinement bổ sung FOUNDED và sửa thành hai bước như Luna. Planner đi từ Bách Hóa Xanh theo SUBSIDIARY_OF outgoing rồi FOUNDED incoming đến Person. SD030 dùng cùng một hint để lập hai bước SUBSIDIARY_OF outgoing qua quan hệ mẹ của mẹ. Cơ chế này tạo phép nối và lặp thật, nhờ mẫu đọc từ trong ra ngoài. Ngoài chuỗi đặc biệt, planner thử hoán vị quan hệ khác nhau, chủ yếu dùng tín hiệu động từ ở bước đầu, chấp nhận duy nhất một chuỗi hợp schema. Không có biến tự do để gắn bộ lọc cho nút giữa, thứ tự do model khai báo, hay thời gian riêng cho mỗi cạnh. Bounded_path hai chiều giới hạn độ sâu, shared_neighbor và typed_path giải các bài toán khác nhau.

| Khía cạnh | Kết quả có thể kiểm lại | Rủi ro còn mở |
|---|---|---|
| Diễn đạt chưa gặp, đồng nghĩa, tên mới | P4 “sáng lập” cho phép FOUNDED, “dựng nên” cho maxItems 0. Tên giả “Công ty Chủ Tịch Xanh” thêm CHAIRPERSON_OF dù stub vẫn giữ đúng FOUNDED. | Có thể thiếu quan hệ ngầm hoặc nhiễu vai trò từ tên. Chưa chứng minh tên mới luôn làm sai. |
| Đảo chiều và quan hệ ẩn | P6 “đã mua lại” → outgoing, “được mua lại bởi” → incoming, “được đơn vị nào mua lại” → không xác định ở helper. | Schema có thể cứu nếu chỉ còn một hướng. Nếu hai đầu cùng loại, nên làm rõ. Quan hệ không có động từ rõ ràng có thể bị loại từ QU. |
| Tổ hợp | P5 “công ty mẹ của công ty mẹ” có hai bước, đổi cụm ngoài thành “doanh nghiệp mẹ” còn một. “Con của mẹ” giữ outgoing rồi incoming. | Nguy cơ rút ngắn yêu cầu hoặc hỏi lại. Chưa chạy toàn tuyến cho các câu này. |
| Thời gian trộn quan hệ | P7 lấy năm 2010, phát hiện phần dư 2020 để hỏi lại. Từ chối “đầu năm” và khoảng đảo. | Chưa thể gắn hai năm cho hai cạnh riêng. Không nên áp một năm cho tất cả. |
| Mơ hồ, thiếu thông tin, ngoài phạm vi | SD045–046 hỏi lại, SD047 từ chối viết thơ, SD048 cần làm rõ tên. P1 bảo toàn hai ca âm. | Ít ví dụ, chưa xác nhận đủ khả năng từ chối yêu cầu pha trộn. |
| Tiếp lời | P8 bắt “công ty đó”, không bắt “đơn vị vừa nêu”, không nhận nhầm “công ty do … sáng lập”. | Ba phiên thành công chưa bao phủ nhiều tiền ngữ, đổi chủ đề hoặc hội thoại dài. |

Có dấu hiệu nhạy với cấu trúc câu, chưa có căn cứ cho rằng mã bám ID hoặc đáp án. Các kiểm tra này chỉ đo cơ chế và bất biến. Chưa đo overfitting thống kê, chưa đánh giá độc lập.

## Answer Generation

**Lai, chủ yếu dựng câu tất định với model chọn biến thể.** `answers.py:131–178` tạo từng khóa buoc_i với enum câu có sẵn, bắt buộc đủ khóa, từ chối câu ngoài tập, khóa lặp, lỗi stop hoặc usage. Khi không hợp lệ, dùng mẫu có căn cứ. `_answer:357–394` chỉ giao một danh tính hoặc nhóm đường đầu tiên có đủ dữ kiện cho model. Các nhóm khác dùng mẫu. Hậu xử lý có thể gộp câu trực tiếp, tách tiền tố chung typed_path hoặc thêm lời dẫn. Bounded_path minh họa tối đa hai nhóm, báo giới hạn nếu thiếu. Cảnh báo mua lại, độ tin cậy, thời gian và xung đột do mã gắn sau cùng.

- Mỗi bên 30 lượt ghi model, 5 hybrid, 11 deterministic trên 46 lượt cuối. Nhãn model vẫn chỉ lựa chọn enum. 35 lượt có model hỗ trợ, 38 lời gọi AG tính cả ba tiền đề. Chỉ SD017/023/025/028 khác văn bản, không đổi chữ ký claim, cảnh báo, tập nguồn và bao phủ. Không có đánh giá độc lập xác nhận bên nào tự nhiên hơn.
- Mỗi bên có 52/52 đường truy xuất được đóng gói và thể hiện, gồm 2 bất định. 60/60 trích dẫn khớp liên kết, tổng 64 claim gồm bốn phép đếm. 42 cảnh báo hoặc giới hạn xuất hiện trên 36 câu. Không suy ra đầy đủ so với mọi đường tồn tại hay xác nhận sự thật ngoài snapshot.
- **Giới hạn** ở việc giải thích vì sao từng bước nối được, tổng hợp nguồn bổ trợ hoặc bất đồng, trả lời tiếp lời theo trọng tâm trước. Lịch sử có thể hỗ trợ giải tham chiếu nhưng không mở thêm câu ngoài enum. Cải tiến an toàn nếu có là thêm cấu trúc giải thích dựa trên chuỗi claim đã kiểm, giữ nguyên hướng, ID, marker, thời gian và cảnh báo. Không cho sinh văn bản tự do thiếu bộ kiểm tương đương.

## So sánh phương án

Dự báo kỹ thuật dựa trên các cơ chế đã thấy, chưa đo bằng thực nghiệm. Cả ba phương án phải giữ compiler tham số, chặn mẫu không hỗ trợ và kiểm chứng nguồn.

| Tiêu chí | A · Giữ kiến trúc lai, sửa có mục tiêu | B · Model đề xuất trước, kiểm ràng buộc và sửa giới hạn | C · Biểu diễn truy vấn tổ hợp |
|---|---|---|---|
| Khái quát kỳ vọng | Cải thiện một số nhóm diễn đạt, vẫn nhạy từ vựng | Có thể nhận đồng nghĩa tốt hơn khi không bị lọc sớm | Mở rộng tổ hợp nếu model phân tích đúng từng vai trò |
| Khả năng dùng ≤9B | Giữ hỗ trợ Qwen đã quan sát | Rủi ro mất phần sửa của Qwen, cần đo riêng | JSON dài, khó giữ thứ tự, cần thử model nhỏ |
| Chính xác nghĩa | Giải quyết P1–P3, giữ P9 | Giảm ghi đè đúng, tăng phụ thuộc draft | Bảo toàn thứ tự, bước lặp, biến và lọc cục bộ |
| Bịa đặt | Gần mức hiện có nếu giữ guard | Có thể chọn nhầm cạnh hợp schema, cần bằng chứng từ câu | Có thể bịa bước hoặc điều kiện, cần kiểm từng biến |
| An toàn truy vấn | Compiler cũ | Giữ allowlist và kiểm độc lập | Cần xác thực biểu thức và giới hạn độ phức tạp trước hạ về mẫu |
| Độ phức tạp | Thấp, ít module | Vừa, thay hợp đồng và chính sách sửa | Cao, ảnh hưởng QU, planner, compiler, truy vết |
| Nguy cơ hồi quy | Cục bộ, nhất là từ chối nhầm | Vừa đến cao ở câu Qwen đang được cứu | Cao trên chuỗi, đếm, thời gian và UI |
| Độ trễ | Không cần thêm lời gọi | Có thể tăng nếu prompt rộng hoặc cần sửa | Có thể tăng do sinh nhiều bước và kiểm tra thêm |
| Token | Gần hiện tại | Tăng nếu mở từ vựng | Tăng theo số biến và bước |
| Bảo trì | Rẻ ban đầu, tránh tích lũy mẫu ngoại lệ | Đòi chính sách sửa và log rõ ràng | Đắt ban đầu, quy tắc tổ hợp có thể tái sử dụng |
| API và frontend | Giữ nguyên | Có thể ánh xạ về Interpretation hiện tại | Cần lớp chuyển đổi hoặc phiên bản mới nếu công khai biến và bước |

**Chọn A.** B có lý do để thử nếu các cặp đồng nghĩa tiếp tục bị chặn rộng sau sửa. C chỉ đáng đầu tư khi có nhu cầu đã xác nhận đối với ràng buộc từng bước mà mẫu hiện tại không biểu diễn được. Không có dấu hiệu thiếu context trong mẫu 16K của 9.11, QU tối đa 525/942 token vào và AG 3.661/3.527 theo thứ tự Qwen/Luna. Tăng cửa sổ không giải quyết giới hạn schema hoặc enum. Dừng ở [kế hoạch đề xuất](MILESTONE_9_13_REMEDIATION_PLAN.md).
