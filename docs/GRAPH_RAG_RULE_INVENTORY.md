# 9.12 · Kiểm kê quy tắc GraphRAG

Phạm vi là các quyết định có thể thay đổi nghĩa, quyền thực thi, bằng chứng hoặc câu trả lời. Mỗi dòng gom một họ quy tắc có cùng mục đích. Mốc dòng theo bản làm việc integration/v2 kiểm ngày 16/12/2026. Đường dẫn bắt đầu ở [src/vnbizgraph/chatbot](../src/vnbizgraph/chatbot/) trừ khi chỉ rõ. Các mã P dẫn đến `probes` trong [kết quả máy đọc được](../results/architecture_audit_912.json). SD là ID development trong [so sánh 9.11](../results/mp911_comparison.json). Cột tác động mô tả hành vi mã nguồn. Cột rủi ro là dự báo, trừ nơi có ca kiểm chứng.

| Loại | Tiêu chí chính | Xử lý mặc định |
|---|---|---|
| A | Bất biến an toàn hoặc đúng đắn | Giữ, kiểm thử cả đường từ chối |
| B | Chuẩn hóa có thể dùng chung | Giữ khi không mất nghĩa, lưu giá trị gốc |
| C | Khôi phục từ dự đoán thiếu hoặc sai | Chỉ áp dụng khi có căn cứ, ghi lý do |
| D | Phụ thuộc cấu trúc ngôn ngữ hẹp | Đo độ nhạy bằng cặp tương đương và phản ví dụ |
| E | Có dấu hiệu nhắm riêng benchmark | Cần bằng chứng ràng buộc với fixture hoặc đáp án |
| F | Trùng trách nhiệm hoặc hợp đồng mâu thuẫn | Thống nhất nguồn quyết định, giữ kiểm tra độc lập |

## Đầu vào, hội thoại và QU

| ID | Loại | Nguồn và hàm | Tác động | Rủi ro và khuyến nghị |
|---|---|---|---|---|
| R01 | B | question_forms.py 6–8 fold, entity_linking.py 14–16 normalize, understanding.py 319–324 interpret | Chuẩn NFC, khoảng trắng và đối sánh bỏ dấu | Hợp nhất từ khác nghĩa. Giữ span gốc, so sánh có dấu trước khi rút gọn tên. |
| R02 | D | question_forms.py 115–136 references, session.py 104–171 resolve | Mẫu đại từ, số ít/nhiều, ngoại lệ “do”, “Hồ”, đổi mốc và tiếp lời | P8 bỏ sót “đơn vị vừa nêu”. Hỏi lại khi thiếu tiền ngữ, kiểm thử cả tên chứa đại từ. |
| R03 | A | service.py 38–49 ask, session.py 36–100, orchestrator.py 107–129 run | Giới hạn lịch sử theo phiên, kiểm lại tên và ID sau thay thế, dừng nếu sai ràng buộc | Có thể mất tham chiếu cũ. Giữ cô lập phiên và yêu cầu xác nhận. |
| R04 | D | understanding.py 19–49 _CUES, relationship_cues, question_forms.py 18–33 PREDICATES | Regex động từ, viết tắt, chức vụ và phủ định tiền tố “phó” chọn quan hệ từ schema | P4 thiếu từ đồng nghĩa hoặc thêm vai trò nằm trong tên. Dùng làm gợi ý, phân biệt ngữ cảnh tên. |
| R05 | F | understanding.py 332–367 interpret, 413–416 | Cùng tín hiệu từ vựng vừa giới hạn prompt và enum, vừa giới hạn số phần tử rồi thay tập đề xuất | P2, P4 cấm câu trả lời hợp nghĩa ngay tại schema. Tách tập được phép theo schema khỏi độ tin cậy của tín hiệu. |
| R06 | A | understanding.py 94–121 Fields, _Draft, 315–328, 362–367, models.py 135–143 generate_json | Kiểu chặt, nhãn từ schema, giới hạn tên, độ dài, từ chối JSON sai và tham chiếu chưa giải | Dữ liệu lỗi mất trước refinement. Giữ kiểm tra, ghi đường dẫn trường lỗi đã lọc. |
| R07 | D | understanding.py 37–91 _METRICS, _analytics_request | Lọc tiêu đề trích dẫn, phạm vi mạng, thuật ngữ, lệnh và xung đột với tra quan hệ | P2 không nhận LCC làm phạm vi, đếm thêm components. Tách đại lượng khỏi tập nút. |
| R08 | C | understanding.py 368–379, question_forms.py 89–112 population, 200 trở đi identity_subject | Đổi về tra thực thể hoặc đếm quần thể, xóa trường không tương thích | Có thể xóa neo hoặc phép toán khác. Chỉ sửa khi khớp toàn yêu cầu và lưu lý do. |
| R09 | C | understanding.py 393–412, 197–205 _source_span, question_forms.py 78–86 named_span | Loại danh từ chung, chức danh, năm, tên thuật toán, phục hồi chuỗi trong câu | Dễ mất tên trùng vai trò. Giữ xác minh span, kiểm tên có ngoặc kép và tên nhiều từ. |
| R10 | B | understanding.py 427–428, 434–438 | Chuẩn hóa câu hỏi lại rỗng, kiểm số giới hạn có trong câu | Số năm có thể trùng con số yêu cầu. Gắn số với loại giới hạn. |
| R11 | C | understanding.py 255–305 _refine_relation, 414–415 | Đối chiếu vị từ ngoài tên, sửa tra cứu nhầm, phục hồi quan hệ đơn, số bước và phép toán | Lợi ích SD023 và SD030 ở P9. Giữ sửa có điều kiện, không suy ra ý định chỉ từ số từ khóa. |
| R12 | F | question_forms.py 70–75 requested_label, understanding.py 280–290, 419–426 | Đầu câu, danh từ nghi vấn và loại đích duy nhất có thứ tự ưu tiên khác nhau | P3 bỏ lọt nhãn rộng SD011. Dùng một chính sách nhãn đích có kiểm tra vai trò, bảo toàn nhãn cụ thể hợp lệ. |
| R13 | D | question_forms.py 39–42 management_question, 139–147, understanding.py 259–262 | Nhận “quản lý”, trực thuộc, sở hữu và yêu cầu phân biệt vai trò | SD045–046 dừng đúng. Kiểm biến thể mơ hồ, tránh tự chọn CEO hay công ty mẹ. |
| R14 | D | question_forms.py 66–67 wants_count, understanding.py 277–305, 391–392, 462–468 | Nhận “mấy”, “bao nhiêu”, liệt kê, xếp hạng, đuôi “không/chưa” và kiểm hai neo | Phủ định, so sánh hoặc nhiều phép tính có thể bị hiểu thành tồn tại. Xác nhận phép toán và đối tượng riêng. |
| R15 | F | understanding.py 380–392, 416–418, 429–438, 470–473, 52–64 _degree_definition | Ghi lại intent, chiều xếp hạng, metric và nghĩa bậc. Làm rõ bậc mơ hồ | P2 ghi đè metric đúng. Giữ nghĩa bậc tường minh, chỉ chuẩn hóa một lần theo khả năng trả lời. |
| R16 | D | understanding.py 208–239 _temporal, question_forms.py 231–241 unresolved_time | Ẩn tên, ưu tiên khoảng/năm, “đang”, “từng”, loại phần thời gian còn dư | P7 chỉ có một phạm vi toàn câu. Giữ từ chối tháng và khoảng đảo, làm rõ hai thời điểm. |
| R17 | A | understanding.py 127–173 Interpretation, 469–493 _Scope, temporal_from_source 242–252 | Kiểm tương thích ý định, phép toán, metric và thời gian. Phân loại phụ chỉ cho phép từ chối | Q10 thiếu thông tin lỗi. Giữ điều kiện, phân biệt lỗi draft, lỗi miền và thiếu dữ kiện. |
| R18 | D | question_forms.py 150–191, 271–277, understanding.py 443–461 | Mẫu tìm chung, khám phá, đếm đường, độ sâu có thể ghi lại intent và xóa câu hỏi lại | Nguy cơ xóa ràng buộc khác. Kiểm mọi phần còn dư trước khi chọn mẫu. |

## Liên kết, lập kế hoạch và truy xuất

| ID | Loại | Nguồn và hàm | Tác động | Rủi ro và khuyến nghị |
|---|---|---|---|---|
| R19 | C | entity_linking.py 41–86 qualify_mentions, query_planning.py 111–113 | Mở rộng tên model đã chọn đến span bao lớn nhất duy nhất trong danh mục | Không khôi phục tên bị bỏ hẳn. Giữ nguồn và kiểm tên lồng, không ép khi nhiều cách. |
| R20 | A | entity_linking.py 88–113 link, query_planning.py 139–157 | Lọc nhãn, tên, alias, chuẩn hóa, ngưỡng gần đúng và khoảng cách ứng viên, chặn thiếu hoặc nhập nhằng | Tên ngắn, gần nhau dễ sai. Giữ quyền từ chối, theo dõi phương pháp khớp. |
| R21 | D | query_planning.py 39–75 _count_unit, _count_target, 124–137, 198–205 | Tách đếm người, tổ chức, cạnh, đường, vai trò và hai đầu phân biệt | Đổi đơn vị gây sai dù số tình cờ trùng. Kiểm đơn vị, hướng và khử trùng bằng oracle riêng. |
| R22 | D | query_planning.py 78–95 _verb_direction, 220–244 | Chiều theo vị trí neo, thể bị động, mẹ/con, ngoại lệ liên danh đối xứng | P6 không bắt thể bị động có từ chen. Giữ kiểm schema và hỏi lại khi có nhiều hướng. |
| R23 | D | question_forms.py 45–63 company_chain, query_planning.py 210–237 | Đọc sở hữu từ trong ra ngoài, phục hồi số lần lặp và hướng, có thể ghép vị từ của tác nhân | P5 đổi “công ty” thành “doanh nghiệp” mất một bước trong helper. Kiểm chuỗi đầy đủ và bảo toàn thứ tự. |
| R24 | F | understanding.py 304–305, 413, query_planning.py 121, 210–255 | Danh sách được biến thành tập rồi planner dựng lại thứ tự bằng hoán vị và mẫu chuỗi | P9 bước lặp không có trong hints. Giữ kiểm duy nhất, cân nhắc biểu diễn bước có thứ tự nếu mở rộng. |
| R25 | F | question_forms.py 258–268 connection_question, understanding.py 454–457, query_planning.py 178–197 | Xóa cụm độ sâu rồi khớp toàn câu, kiểm lại intent đường bằng từ “đường” hoặc mẫu kết nối | P1 còn “qua”, dừng sai. Dùng chung phân tích ràng buộc và phần dư, giữ chặn lọc không hỗ trợ. |
| R26 | A | query_planning.py 139–177, 179–193, 206–257 plan_linked | Kiểm schema, ID, thời gian lại từ nguồn, giới hạn, đầu mút, lệnh ngoài phạm vi, đường duy nhất | Có thể từ chối câu đúng nhưng chưa biểu diễn được. Giữ nguyên các chốt an toàn, nêu lý do. |
| R27 | A | cypher.py 148–322 compile, database.py 29–31 _read | Kiểm lại mẫu, bindings, số bước, chiều, tham số, phép đếm. Chỉ phát truy vấn cho mẫu hỗ trợ | Tốn kiểm tra lặp có chủ đích. Không giao văn bản Cypher cho model quyết định. |
| R28 | A | cypher.py 109–140 _temporal, 327 trở đi execute_detailed và _collect, temporal_evidence.py 48–89 evaluate | Lọc theo trạng thái thời gian, tách đường chưa chắc và so chứng cứ | Thiếu thời gian không chứng minh hiện tại. Giữ SD040 và kiểm mâu thuẫn. |
| R29 | A | cypher.py 179–183, orchestrator.py 86–92, analytics.py 68–128 answer_analytics, _global | Hoãn analytics ở compiler. Chỉ dùng thống kê snapshot khi bật, thỏa phạm vi, một metric và định nghĩa hỗ trợ | Không dùng số toàn mạng trả câu lọc riêng. Giữ rào này khi sửa R07, R15. |

## Bằng chứng, phản hồi và đo lường

| ID | Loại | Nguồn và hàm | Tác động | Rủi ro và khuyến nghị |
|---|---|---|---|---|
| R30 | A | evidence.py 39–151 _record, _read_edge, 191–204 _quarantine_shared_ids, 221–299 bundle | So ID, nguồn, binding, cách ly chứng cứ trùng sai cạnh | Có thể thiếu dẫn nguồn dù có cạnh. Giữ tách dữ liệu không đáng tin và công bố giới hạn. |
| R31 | B | evidence.py 154–183 _rank, 207–218 _edge_order và select, context_budget.py 60–88 _share_path_ids | Xếp và chia sẻ tham chiếu để giảm trùng | Trích đoạn đại diện có thể thiếu ngữ cảnh khác. Kiểm cả nguồn mâu thuẫn, không suy diễn đồng thuận. |
| R32 | A | context_budget.py 156–222 project và options, 240–269 understanding_prompt, 271–400 mandatory_overflow, prepare, _pack | Dành ngân sách đầu ra, ưu tiên phần bắt buộc, đường và nguồn, rút lịch sử | Mất đường hoặc tiền ngữ khi đầy. Giữ chẩn đoán và báo thiếu, không cắt rời citation. |
| R33 | A | models.py 85–102, 191–262, 343–389, answers.py 131–178 _realize | Kiểm model, kết thúc, usage và ngân sách tùy giao thức | Dữ liệu không đầy đủ phải dừng hoặc về mẫu an toàn. Không nới kiểm tra vì đổi provider. |
| R34 | A | answers.py 71–114 _time_note và readings, 181–259 _packed_path và _path_slots, 293–307 _confirmed | Ràng buộc chủ thể, quan hệ, hướng, thời gian và marker quá trình tạo claim, xác nhận tồn tại khi có căn cứ | Có thể còn vấn đề đồng nhất thực thể dù marker hợp lệ. Giữ kiểm cạnh và nguồn. |
| R35 | D | answers.py 96–114, 131–178, 336–394 _answer | Từ điển diễn đạt và enum từng bước, một nhóm đủ ngữ cảnh hoặc một thực thể cho model | Hạn chế diễn giải liên đường. Chỉ mở rộng cách trình bày nếu giữ được kiểm chứng từng claim. |
| R36 | B | answers.py 257–259, 270–292, 395–434 | Minh họa tối đa hai nhóm bounded_path, gộp câu trực tiếp, tiền tố đường giống nhau, bỏ trùng | Có thể ít ví dụ hơn kết quả. Giữ số liệu bao phủ và kiểm đuôi đường không bị ghép nhầm. |
| R37 | A | answers.py 308–355, 435–497 | Mẫu đếm và trạng thái, cảnh báo mua lại, mâu thuẫn thời gian, giới hạn dòng, attribution, thiếu chứng cứ | Không biến “chưa biết” thành phủ định. Bảo toàn cảnh báo trong API và bản sao văn bản. |
| R38 | A | graph_view.py 6–33 project, contracts.py 201–217, 265–288, ../api.py 132–149 chat | Chiếu kết quả cho UI và đóng gói hợp đồng phản hồi | Đồ thị trả về có thể rộng hơn phần được minh họa. Phân biệt bằng chứng dẫn và tập truy xuất. |
| R39 | F | scripts/semantic_scoring.py 53–79 observe, 99–115 semantic_checks, 135–185 audit_prose (từ gốc repo) | Đo nhãn tường minh trước nhãn bước cuối, dùng trường bậc thiếu, chuyển câu văn cần xét duyệt | SD011, SD036, SD010/037/039. Tách lỗi đo và lỗi hệ thống. Giữ nguyên điểm, xem xét quy trình đánh giá riêng. |

## Phạm vi kết luận

**E chưa có bằng chứng đủ mạnh.** Rà soát các nhánh trên và tìm có giới hạn trong mã Python chatbot theo ID dạng SD0xx, Emotiv, VinFast, VinES, Hana Bank, Lưu Ly, Bách Hóa Xanh, Alain Kittler và QXTR không thấy nhánh gắn với các giá trị này. Các mẫu sở hữu lồng, quản lý và câu hỏi chung rất gần cách hỏi development. Đây là rủi ro phụ thuộc cách diễn đạt thuộc D. Không có đối chứng về lịch sử thiết kế hay tập độc lập để quy kết tối ưu riêng theo đáp án.

R17, R26 và R27 cùng kiểm dữ liệu ở các biên khác nhau. Việc kiểm lại khi nhận đối tượng có thể được tạo trực tiếp là cần thiết. R05, R12, R15, R24 và R25 đáng xem xét vì có thể đổi nghĩa hoặc chặn yêu cầu sau khi một tầng khác đã chọn nghĩa. R39 chỉ thuộc phép đo.
