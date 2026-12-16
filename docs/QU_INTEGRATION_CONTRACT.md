# Question Understanding v2.0 · Hợp đồng tích hợp

Phạm vi là giao tiếp nội bộ giữa bộ hiểu câu, phiên, liên kết thực thể và planner. Đây là đặc tả cho bên tích hợp sau này. Mốc này chưa tạo endpoint hay thay đổi bộ sinh câu trả lời.

## Đầu vào và biên tin cậy

- Đưa câu tiếng Việt có hoặc không dấu vào `ChatbotService.ask(session_id, question)` cho hội thoại. ID phiên là chuỗi không rỗng tối đa 128 ký tự. Câu tối đa 2.000 ký tự sau chuẩn hóa NFC và bỏ khoảng trắng ngoài cùng, tính cả phần thay đại từ. Bộ hiểu gộp khoảng trắng nội bộ.
- Cho một lượt độc lập, gọi `QuestionUnderstanding.interpret(question)` với schema đã xác minh. Kết quả là `Interpretation`. Truyền cả câu đã giải tham chiếu cho planner để đối chiếu thời gian, thao tác, chiều và số bước. Cần giữ nguyên văn câu gốc và câu đã giải tham chiếu ở hai trường riêng.
- Đầu vào chỉ là dữ liệu. Không nhận ID, nhãn tùy ý, kết quả cũ, Cypher, điều kiện truy vấn hoặc chứng cứ do model đề xuất làm quyền thực thi. Tách quyền tra cứu tên khỏi truy vấn dữ kiện.

## Ý nghĩa trường đã xác thực

| Trường | Hợp đồng |
|---|---|
| intent | entity_info, direct_relationship, multi_hop, path_search, aggregation, ranking, network_metrics, community, network_core, ambiguous, out_of_scope |
| mentions | Danh sách tối đa 20 đối tượng có text là tên trong câu và label theo schema hoặc null. Giữ chính tả nguồn. Bộ liên kết có thể mở rộng một đoạn tên khi khớp tên đầy đủ trong câu. |
| expected_label | Nhãn đích theo schema hoặc null. Phải tương thích với nhãn ở cuối đường. |
| relationship_hints | Tập gợi ý loại cạnh từ từ vựng schema. Không dùng thứ tự danh sách này để suy chiều hoặc thứ tự đi. |
| hops | Số bước trong miền 0–4 hoặc null. Quan hệ trực tiếp cần 1, multi_hop cần ít nhất 2. Tìm đường chưa biết độ dài chịu giới hạn cấu hình. |
| temporal | Đối tượng mode và phrase. Câu không ràng buộc dùng unspecified và null. Khi có ràng buộc, phrase giữ đoạn thời gian trong nguồn. Chỉ dùng kết quả sau xác thực và kiểm tra clarification. |
| aggregation | none, count, sum, average, min, max, group_by. Compiler hiện chỉ hỗ trợ count khi xác định được đơn vị. Truy vấn direct_relationship hoặc multi_hop không mang phép tổng hợp. |
| ranking, limit | none, ascending, descending và số nguyên dương có căn cứ trong câu hoặc null. Xếp hạng cần có chiều, vượt giới hạn thì hỏi lại. |
| analytics | pagerank, degree, clustering, average_path_length, components, small_world, community, k_core, centrality, diameter. Từ vựng không bảo đảm snapshot có giá trị để trả. |
| analytics_scope, projection | Sau QU, tùy chọn. Phạm vi whole_graph, largest_connected_component hoặc unsupported. Chiều directed hoặc undirected nếu có yêu cầu tường minh. null giữ mặc định của metric. |
| degree_definition | Trường bổ sung tùy chọn sau xác thực. Có giá trị chỉ với degree trong ranking hoặc network_metrics. Không thuộc schema draft của model. |
| clarification, context_references | Lý do cần làm rõ hoặc null và danh sách cụm tham chiếu gồm text, number (singular hoặc plural). Còn yêu cầu làm rõ thì không chạy truy vấn dữ kiện. |
| asks_existence, shared, discover_neighbors | Cờ kiểm tra tồn tại, loại quan hệ chung (founder, founded_organization, affiliation hoặc null), cờ khám phá lân cận. Do bước tinh chỉnh nội bộ thiết lập. |

## Từ đề xuất tới kế hoạch

1. Gọi model với JSON Schema động, giới hạn nhãn, loại cạnh và chỉ số. Pydantic kiểm tra kiểu nghiêm ngặt và cấm khóa thừa. Sau đó kiểm tra đoạn nguồn và chuẩn hóa ý nghĩa theo câu hiện tại. Kiểm tra lại bằng Interpretation. Chuỗi thay null của model không chứng minh rằng người dùng không hỏi thời gian.
2. EntityLinker xét tên, bí danh, nhãn, độ tương đồng và khoảng cách giữa các ứng viên. Mỗi Link có mention, status (resolved, ambiguous, not_found) và candidates. Candidate có id, name, labels, method, matched_name, similarity. Không thay tên mơ hồ bằng ứng viên đầu tiên. Chỉ ID đã giải quyết mới được dùng. ID từ phiên phải còn trong các liên kết sau khi giải câu.
3. QueryPlan chứa request, links, entity_ids, allowed_patterns, steps, max_hops, limit, template và state. Với đường định kiểu, đọc steps theo thứ tự từ thực thể neo. stored_source và stored_target là nhãn hai đầu theo chiều lưu. outgoing đi từ nguồn tới đích, incoming đi ngược. both chỉ dành cho CODESHARES_WITH có hai đầu cùng nhãn. Giữ từng bước khi loại cạnh lặp. Đường không định kiểu có path_direction riêng, giới hạn chiều sâu và điều kiện đầu cuối.
4. Với count, phân biệt node, source, target, relationship và path. Đếm thực thể đích phân biệt khác đếm số cạnh hay đường. Không trả số chính xác nếu còn ứng viên chưa được chứng minh hoặc vượt trần tài nguyên.
5. state có thể là ready, clarification hoặc insufficient_data. Compiler xác thực lại kế hoạch, chặn mẫu hoặc chiều không phù hợp, kiểm tra ID, schema và giới hạn. Kế hoạch analytics hiện dừng ở deferred_analytics. Kế hoạch sẵn sàng chưa bảo đảm có dữ liệu trả lời.

## Ràng buộc đường đi và nhãn đích từ 9.13

- QU và planner dùng chung `path_form` trên câu đã che tên. Cụm “qua tối đa N bước” giới hạn trên, cho phép từ 1 tới N cạnh, cả hai chiều. “Trực tiếp” giới hạn một cạnh. Đếm đường cần giới hạn từ nguồn. Hai tên phải phân giải thành hai ID khác nhau. Tìm đường kết nối không chứng minh có quan hệ trực tiếp cụ thể.
- Đường phải qua trung gian dù có tên hay chưa biết tên, đúng N bước, ngắn nhất, có hướng hoặc còn điều kiện ngoài mẫu đều không được hạ thành duyệt hai chiều tự do. Tách biệt tìm lân cận, kiểm tra tồn tại một quan hệ và chuỗi định kiểu. Chuỗi công ty đọc từ trong ra ngoài, kể cả vai trò lặp. Danh sách hints không cấp thứ tự.
- Đọc kiểu được hỏi từ cụm nghi vấn ngoài tên, kể cả bổ ngữ ngắn. Với một neo và một bước, xét thêm hai đầu khả dĩ theo schema. Planner đối chiếu nhãn thực sau liên kết, chiều và đích từng bước. Không có đường hợp lệ thì dừng. Nhiều hướng hoặc kiểu đích chưa phân biệt được thì hỏi lại. Xếp hạng mọi loại chấp nhận cả null và VNBusinessEntity.

## Thời gian

| Ý định | Diễn giải |
|---|---|
| unspecified | Không có yêu cầu thời gian đã xác định. Cần kiểm tra cả clarification trước khi thực thi. |
| historical | Từng, trước đây, trong quá khứ. Giữ ngữ nghĩa quá khứ, không suy ra mục gần nhất. Chỉ các câu hỏi về việc từng xảy ra được hợp đồng cũ cho phép mới dùng sự kiện thiếu năm làm bằng chứng. |
| current | Hiện nay, hiện tại, đương nhiệm và các dấu hiệu hiện hành được hỗ trợ. Snapshot không chứng minh hiệu lực thời gian thực. Có thể trả insufficient_temporal_evidence. |
| as_of | So sánh năm sự kiện bằng năm được hỏi. Không khẳng định cả nhiệm kỳ. |
| before, after | So sánh năm chặt, không tính năm mốc. |
| since, until, range | Tính cả năm mốc. Khoảng năm phải tăng hoặc bằng nhau. |
| Gần nhất, sớm nhất, ngày hoặc tháng chi tiết, thời gian tương đối, nhiều mốc không thể biểu diễn | Hỏi lại hoặc từ chối xác thực. Không tự chọn một năm, lấy kết quả đầu hay biến thành truy vấn không lọc. |

Sau bước tinh chỉnh cuối, kiểm tra phần thời gian còn sót ngoài cụm đã hiểu. Planner đối chiếu lại với câu nguồn nếu được cung cấp. Khi câu không có thời gian và model chỉ báo giá trị rỗng bằng chữ, giữ hành vi tra cứu không lọc trên câu thông thường. Không dùng riêng draft hoặc tự tạo kế hoạch từ trường mode. Với dữ liệu do thành phần khác đưa vào, luôn cung cấp câu nguồn vì chỉ có cấu trúc JSON thì không thể phát hiện điều kiện bị bỏ khỏi câu.

## Bậc và phạm vi

- Tổng bậc dùng `in_degree + out_degree`, tính từng quan hệ, bao gồm quan hệ song song. Một self-loop đóng góp hai. Chỉ có thể đối chiếu trực tiếp với số cạnh kề trong snapshot không có self-loop. Bậc vào và bậc ra đứng riêng có giá trị in_degree và out_degree.
- Số láng giềng phân biệt dùng distinct_neighbors theo đồ thị vô hướng đơn đã gộp cạnh và bỏ self-loop. Trường degree trong node_metrics có ý nghĩa này. Không thay metric này bằng tổng bậc.
- Khi thiếu căn cứ hoặc mâu thuẫn, hỏi lại. Không có truy vấn tính toán mới. Tích hợp sau phải chuyển cả định nghĩa, phạm vi nhãn và chiều xếp hạng.

### Trả từ snapshot và truy vết nội bộ từ 9.13

- Compiler giữ `deferred_analytics`. Chỉ khi bật `snapshot_analytics_answers` và đủ điều kiện, orchestrator mới có thể trả câu từ snapshot đã kiểm tra. Trạng thái truy xuất và trạng thái câu trả lời có thể khác nhau. Không dùng snapshot cho câu có neo, lọc cạnh, năm, nhiều metric hoặc phép tổng hợp chưa hỗ trợ.
- PageRank dùng chiều lưu. Xếp hạng hỗ trợ PageRank, số láng giềng phân biệt và core_number với chiều và hạn mức. Tổng bậc, bậc vào, bậc ra vẫn hoãn. Không suy ra độ trung tâm khác từ PageRank.
- Thành phần, phân cụm trung bình, Louvain và lõi dùng mạng vô hướng đơn. Độ dài trung bình và đường kính dùng lần lượt average_shortest_path_lcc và diameter_lcc. So sánh thế giới nhỏ cũng dùng thành phần liên thông lớn nhất. Khi nguồn chỉ nói “của mạng” hoặc “của đồ thị”, câu trả lời nêu rõ phạm vi thực. Yêu cầu tường minh toàn mạng cho metric LCC, phạm vi khác hoặc chiều không tương thích sẽ hỏi lại hoặc hoãn. Không đổi sang trung bình trên tất cả cặp có thể tới nhau.
- Dùng `with capture_semantics() as events:` từ `vnbizgraph.chatbot.semantic_trace` bao quanh lượt gọi. Danh sách cục bộ ghi hình chiếu draft đã qua schema, chuẩn hóa, vai trò, ràng buộc, xác thực, request và plan hiệu lực, hợp đồng snapshot nếu có và trạng thái thực thi. Trường changed so với bước ngay trước. Không ghi prompt, câu hỏi, tên, ID, nội dung lỗi hoặc cấu hình. Draft hỏng schema chỉ có loại lỗi và vị trí trường nếu lấy được. Không tạo log mặc định hay trường API mới.

## Hội thoại, model và lỗi

- Lưu 64 phiên cục bộ, mặc định 16 lượt mỗi phiên. Bộ giải đại từ dùng tối đa hai lượt cuối. Khi đổi năm trên cùng câu, thay cụm cũ một lần. Khi đổi tên, kiểm tra tên mới có trong các mention. Nếu thiếu ứng viên duy nhất, yêu cầu xác nhận và dừng. reset chỉ xóa phiên được chỉ định.
- Chỉ đưa lịch sử liền mạch có ID trùng, đủ dữ liệu và phù hợp loại quan hệ, thời gian vào prompt. Không chuyển nhãn intent hoặc câu trả lời cũ. Lượt đếm trước không được áp đặt phép đếm cho câu khác. Câu mới, bằng chứng mới và giới hạn hiện tại được ưu tiên.
- Model dùng Ollama với generate_json, JSON Schema, num_ctx 16384, tối đa 1024 token đầu ra QU, biên 128 và tối đa 6144 token lịch sử. Không tăng số lần gọi. Thường một lần hiểu, có thể không gọi khi thiếu tham chiếu. Bước kiểm tra phạm vi phụ đã có chỉ được từ chối, không được cấp quyền đọc. Thời gian chờ 120 giây và mặc định một lần thử lại lỗi kết nối tạm thời.
- Nếu thay model, phải xác minh lại giới hạn 9B, metadata từ /api/show, định dạng /api/generate, hỗ trợ schema, done_reason, prompt_eval_count, eval_count và template. Việc đếm chính xác phụ thuộc digest model, template, Windows, tiến trình llama-server và endpoint tokenizer loopback đã kiểm tra. Khi không xác minh được, dùng cận byte bảo thủ hoặc chặn đầu vào quá ngân sách. Không suy khả năng tương thích của provider khác từ kết quả này.
- Câu quá dài phát sinh ValueError. Draft không thể xác thực gây InterpretationError. Orchestrator ghi stage_error cùng giai đoạn và kiểu lỗi. Phân biệt clarification_required, unsupported_operation, deferred_analytics, invalid_plan, empty, insufficient_temporal_evidence, resource_limit và database_error. Không biến lỗi thành phủ định dữ kiện. Thành phần nhận chỉ dùng kết quả truy xuất và nguồn đã xác thực khi được phép.
