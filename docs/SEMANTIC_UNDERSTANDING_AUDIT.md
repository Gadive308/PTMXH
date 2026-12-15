# Phase 8.1.1 — Kiểm toán kiến trúc hiểu câu hỏi

## 1. Kết luận điều hành

**Ưu tiên sửa hợp đồng ngữ nghĩa giữa Qwen và bộ lập kế hoạch.** Với cả năm câu VinFast, Qwen nhận đúng tên và chọn truy vấn quan hệ trực tiếp. Tuy nhiên, schema của chính yêu cầu buộc danh sách quan hệ phải rỗng. Ngay cả khi cung cấp đúng loại cạnh công ty con, bộ lập kế hoạch vẫn cần biết người hỏi muốn tìm đầu nào của cạnh. Với U04, loại cạnh và chiều đều đúng ở cả ba lượt, nhưng một trường đếm mâu thuẫn làm lượt thứ ba dừng trước Neo4j. Hai vấn đề cần hai biện pháp riêng: biểu diễn nghĩa và chiều của quan hệ, rồi kiểm tra tính nhất quán giữa các trường trước khi đánh dấu kế hoạch sẵn sàng.

**Phạm vi bằng chứng.** Kiểm toán trên `main`, HEAD và tag `backend-baseline-474` cùng trỏ tới `4e174eaeab5a013a7c74cd540c133ea61f1faa7a`. Tag ghi 474/474 đạt, chủ dự án xác nhận mốc này gồm Neo4j và Ollama live. Đợt kiểm toán chạy tám lượt hỏi qua dịch vụ, ba truy vấn đối chứng chỉ đọc và các phép đối chứng biên dịch ở mục 5. Không chạy lại toàn bộ pytest. Cấu hình live là `qwen3:4b-instruct`, cửa sổ 4096, nhiệt độ hiểu câu 0,1. Nhãn **quan sát** chỉ mã hoặc đầu ra đã kiểm tra, **suy luận** chỉ hệ quả kỹ thuật, **chưa xác minh** chỉ điều cần đo hoặc thiếu vết lịch sử. [Vết chẩn đoán UTF-8](../results/semantic_audit_diagnostics.json)

## 2. Luồng hiện tại từ câu hỏi đến câu trả lời

Các tham chiếu dạng `tệp.py:dòng` dưới đây thuộc [src/vnbizgraph/chatbot](../src/vnbizgraph/chatbot), trừ khi ghi đường dẫn khác. Số dòng áp dụng cho commit nêu trên.

| Bước | Đầu vào → đầu ra và nơi quyết định | Kiểm tra, xử lý thất bại |
|---|---|---|
| HTTP và vòng đời | `POST /api/chat` nhận `ChatRequest(session_id, question)`. `lifespan` tạo một kết nối, orchestrator và service. `chat` gọi `ask`, mã hóa `ChatResponse.to_dict()`. Hoàn toàn xác định. [api.py](../src/vnbizgraph/api.py#L30) dòng 30–68, 136–152 | Pydantic chặn trường dư, chuỗi rỗng, ID >128, câu >2000 ký tự. Lỗi nhập trả 422, ngoại lệ thoát khỏi dịch vụ trả 500. Làm rõ và thiếu chứng cứ là trạng thái nghiệp vụ trong phản hồi HTTP thành công. |
| Phiên | `ChatbotService.ask` lấy tối đa hai lượt gần nhất, `SessionResolver.resolve` trả `ResolvedQuestion(text, clarification, bindings, required_mention)`. Khóa bao trùm cả đọc, xử lý và ghi phiên. `service.py:21–49`, `contracts.py:225–258`, `session.py:61–123` | Khớp tham chiếu theo loại, số lượng và mức đầy đủ của lượt trước. Có thể thay tên hoặc mốc thời gian. Tham chiếu chưa rõ được hỏi lại. Câu đã giải tham chiếu là đầu vào cho lượt mới. |
| Chuẩn bị và hiểu câu | Khi khởi tạo, `GraphRAGOrchestrator` nạp schema đã xuất, danh mục tên/bí danh và adapter. `run` kiểm tra tràn ngữ cảnh bắt buộc. `QuestionUnderstanding.interpret` chọn từ vựng, tạo lớp Pydantic động, gọi Qwen rồi chuẩn hóa thành `Interpretation`. `orchestrator.py:69–108`, `understanding.py:74–137,191–247,248–365` | Qwen đề xuất intent, mentions, nhãn đích, hints, số bước, thời gian, phép tổng hợp, xếp hạng, giới hạn và yêu cầu làm rõ. Luật có thể thay các trường này. Trống hoặc còn đại từ chưa giải trả làm rõ trước suy luận. JSON hoặc trường không hợp lệ có thể thành `InterpretationError → stage_error`. Nhánh phân loại phạm vi bổ sung ở dòng 350–362 chỉ có thể từ chối. |
| Liên kết | `link_mentions` → `qualify_mentions` mở rộng span tới tên đầy đủ xuất hiện trong câu → `EntityLinker.link` trả `Link` với ứng viên và ID. Không gọi Qwen. `query_planning.py:105–107`, `entity_linking.py:40–116` | Không tìm thấy hoặc nhiều ID hợp lệ dẫn tới làm rõ. `orchestrator.py:109–115` đối chiếu lại ID/tên cần giữ từ phiên. Không lấy ID do mô hình tự tạo. |
| Lập kế hoạch | `QueryPlanner.plan_linked(Interpretation, links, question) → QueryPlan` gồm state, template, ID, bước có chiều, mẫu schema, độ sâu, số hàng, đơn vị đếm. Planner xác định đọc lại câu gốc đã giải tham chiếu. `query_planning.py:15–36,109–230` | Kiểm tra tên, schema, giới hạn, số đầu mút, số diễn giải đường hợp lệ. Có thể trả `clarification` hoặc `insufficient_data`. `ready` vẫn phải qua compiler. Intent analytics có template riêng nhưng chat hiện trả `deferred_analytics`. API analytics đọc kết quả qua tuyến riêng. |
| Biên dịch và truy xuất | `ControlledCypher.compile` tái xác thực kế hoạch, chọn template cố định, tạo `Compiled(statement, parameters)`. `execute_detailed` mới gọi `GraphConnection._read`, rồi `_collect` trả `Execution/Retrieval`, ID nút, cạnh gốc, đường, số đếm hoặc ứng viên chưa chắc thời gian. `cypher.py:24–89,148–318,322–364`, `database.py:29–31` | Kiểm tra loại cạnh, nhãn, hướng lưu, chuỗi đầu mút, bindings, phép đếm, độ sâu, số hàng. Có `invalid_plan`, `unsupported_operation`, `resource_limit`, `database_error`, `empty`, `insufficient_temporal_evidence`. Kế hoạch bị từ chối có `compiled=None`. Thiếu chứng cứ cho câu hỏi có/không trả trạng thái chưa biết. |
| Chứng cứ và thời gian | `GraphEvidenceManager.bundle` đọc chứng cứ gắn với cạnh vừa lấy, xác thực ID/nguồn, khử trùng, xếp hạng. `ObservationTime.evaluate` đánh giá từng quan sát. Kết quả là `EvidenceBundle` gồm liên kết bản sửa đổi, trạng thái thời gian từng đường, vấn đề và giới hạn. `database.py:39–50`, `evidence.py:39–152,154–205,221–299`, `temporal_evidence.py:28–95` | Kiểm tra hướng, cạnh sở hữu evidence ID, bản ghi thiếu hoặc xung đột. Giới hạn 32 cạnh, 64 tham chiếu/cạnh, 12 quan sát được chọn. Trạng thái hiện tại của chức vụ cần chứng cứ hiệu lực. Từ trùng với câu hỏi chỉ góp vào xếp hạng sau thời gian và độ đầy đủ nguồn. |
| Đóng gói và sinh câu | `BoundedContextManager.prepare → AnswerContext.messages()` gồm system và user. Giữ trọn đường cùng dẫn nguồn từng bước, ưu tiên các đầu mút khác nhau của danh sách. `HybridAnswerGenerator` tạo claim có hướng và lựa chọn diễn đạt. Qwen có thể chọn một diễn đạt hợp lệ cho từng bước của một nhóm được đóng gói. `context_budget.py:74–209,216–350`, `contracts.py:144–158`, `answers.py:59–78,93–129,142–204,223–328` | Native tokenizer đúng model/template hoặc dự toán byte bảo thủ. Đếm chính xác từ Neo4j và nhiều hồi đáp trạng thái dùng nhánh xác định. Sai token, JSON, trích dẫn hay câu ngoài tập lựa chọn thì dùng diễn đạt đã gắn chứng cứ. Thiếu chứng cứ, chưa rõ chủ thể, thời gian, đường bị bỏ được thể hiện ở trạng thái hoặc chú thích. |
| Trả kết quả và ghi nhớ | `RetrievalGraphSerializer.project` chuyển chính lần truy xuất hiện tại thành `GraphView`. `ChatResponse` giữ câu gốc, câu đã giải, `GroundedAnswer`, đồ thị. `capture_turn` lưu intent, tên/ID và điều kiện thời gian để tra cứu mới. `graph_view.py:5–34`, `service.py:10–18,39–44`, `session.py:10–58` | Giữ chiều gốc của cạnh, đường chưa chắc chắn, nguồn và mức bao phủ. Phiên mặc định giới hạn 64 phiên × 6 lượt, tối đa 12 thực thể và 24 ID cạnh cho mỗi lượt. Câu trả lời sinh trước không làm bằng chứng cho lượt sau. |

## 3. Kiểm kê quy tắc ảnh hưởng đến khả năng hiểu cách diễn đạt mới

Phân loại **1** là bất biến an toàn hoặc tính đúng, **2** là phân giải xác định có ích, **3** là hạn chế từ vựng nên xem lại, **4** là hành vi trùng lặp hoặc xung đột. Cột cuối xác định phần cụ thể nên giữ hoặc thay đổi.

| Loại | Tệp, symbol và dòng | Tác động |
|---|---|---|
| 3 | `understanding.py:20–41,214–227`, `_CUES`, `_METRICS`, `interpret` | Giao giữa regex và schema quyết định cả từ vựng trong prompt lẫn enum JSON. Khi không khớp cue, kiểu phần tử vẫn là chuỗi nhưng `maxItems=0`. “điều hành”, “trực thuộc” không mở được quan hệ bằng nghĩa. Giữ allowlist trên toàn schema đang hoạt động. |
| 2, 4 | `understanding.py:24–32,278–294`, `interpret` | Phân biệt CEO/phó CEO, mua công ty/mua cổ phần có giá trị. Nhưng một cue duy nhất ghi đè lựa chọn rỗng của mô hình trong direct/count. Từ chức danh trong tên riêng cũng có thể tạo cue trước bước nhận diện tên. |
| 1, 2, 3 | `understanding.py:161–169,275–290`, `_source_span`; `entity_linking.py:57–113`, `qualify_mentions/link` | Giữ tên nguyên văn, phần định danh dài hơn, bí danh, phân biệt ID và xác nhận khi gần hòa. Danh sách từ chung/chức danh/năm có thể xóa tên trước linking. Ngoặc kép cứu được một số từ chung nhưng không cứu span khớp `role_or_date`. Linker chỉ mở rộng mentions đã được đề xuất và lọc nhãn trước khi xét khớp chính xác. |
| 2, 3 | `understanding.py:275–277,297–304,346–349`, `interpret` | Bỏ nhãn đích ở một số intent. “Ai…” ép Person, “tổ chức nào…” ép Organization khi đứng đầu câu. Câu cùng nghĩa đổi trật tự có thể giữ nhãn khác. Giữ phân biệt nhãn của tên đầu vào và nhãn kết quả. Giữ điều kiện hai đầu mút của phép kiểm tra tồn tại. |
| 2, 4 | `question_forms.py:122–136`, `identity_subject`; `understanding.py:248–259,317–345`, `interpret` | Nhận diện đúng câu định danh giúp bỏ traversal thừa. Những nhánh identity, count, parent+role, shared, discovery và path thay tập trường khác nhau. Chuyển sang `multi_hop` ở dòng 319 vẫn giữ `aggregation` cũ, có hậu quả quan sát được ở U04. |
| 1, 2 | `question_forms.py:11–45,67–75`, `population/names_company_owner/ownership_count_role`; `query_planning.py:118–131,185–194`, `plan_linked` | Giữ toàn bộ điều kiện trước khi coi là đếm toàn cục. “Doanh nghiệp khác” khác với một tên hoặc một đối tượng theo phiên. Tránh mở phạm vi khi linker thiếu tên. Toàn bộ ngữ pháp hiện có là đường nhận diện tốt cho các mẫu đã xác nhận. |
| 2, 3 | `query_planning.py:39–89,201–217`, `_count_target/_verb_direction/plan_linked` | Vai trò mẹ/con và thể chủ động/bị động quyết định hướng và đầu được đếm. Khi hai đầu cùng nhãn Organization, schema riêng lẻ không định hướng được. Dùng dấu hiệu bề mặt làm gợi ý, lưu vai trò neo và đầu cần tìm vào hợp đồng. |
| 3, 4 | `understanding.py:291–293,317–319`; `query_planning.py:115–116,195–230`, `plan_linked` | `sorted(set(...))` làm mất thứ tự và quan hệ lặp. Planner thử hoán vị các loại phân biệt và cả hai chiều rồi yêu cầu nghiệm duy nhất. Chuỗi lặp cùng loại không biểu đạt được bằng danh sách hints thông thường. Trường `shared` là trường hợp chuyên biệt. Giữ kiểm tra liên thông của từng bước. |
| 1, 3 | `question_forms.py:78–119,152–171`, `shared_question/discovery_depth/connection_question/supported_path_count`; `query_planning.py:160–184` | Cụm hỏi hai tên chung, khám phá một đầu và đếm đường dựa nhiều vào khớp trọn câu. Giữ số đầu mút, độ sâu và yêu cầu làm rõ chiều/độ dài chính xác chưa hỗ trợ. Không giản lược câu có bộ lọc thành tìm đường tự do. |
| 1, 2, 3 | `understanding.py:172–188,320,333–334`, `_temporal`; `question_forms.py:139–149`, `has_unparsed_past_time`; `cypher.py:101–140`, `_temporal` | Ưu tiên khoảng/năm rõ ràng, giữ “từng” cho sự kiện, chặn mất mốc hẹp hơn. Draft về thời gian ngoài mẫu phải qua bộ lọc từ chỉ thời gian, nếu không có thể trở lại `unspecified`. Đề nghị giữ nguyên span và trạng thái chưa hiểu. Giữ logic ba giá trị và kiểm chứng nguồn theo thời gian. |
| 1, 2, 4 | `understanding.py:37–71,260–274,294–316,339–345`, `_analytics_request/interpret`; `query_planning.py:39–75,152–157` | Lexicon metric, từ chỉ phạm vi, top/thứ tự và giới hạn có thể thay intent, ranking và analytics. Kiểm tra một con số có mặt trong câu chưa chứng minh nó là giới hạn. Giữ đơn vị đếm, vai trò source/target, tên neo, năm, sort và limit tách biệt. Giữ trạng thái trì hoãn analytics của tuyến chat. |
| 1, 2, 3 | `question_forms.py:48–64`, `references`; `session.py:62–123`, `resolve`; `orchestrator.py:100–115` | Từ điển đại từ, số ít/nhiều, mẫu “còn… thì sao?”, thay một tên hoặc một mốc. Số nhiều hiện cần đúng hai ứng viên. Giữ cách ly phiên, xác nhận danh tính sau viết lại, từ chối khi kết quả trước bị cắt. Có thể mở rộng nhận diện tham chiếu độc lập với quyền chọn ID. |
| 1 | `understanding.py:74–137,202–213,350–365`, `Fields/Interpretation/interpret`; `cypher.py:148–198,218–318`, `compile` | Kiểu nghiêm ngặt, cấm trường ngoài schema, chặn kế hoạch sai, mẫu Cypher tham số hóa và các trần tài nguyên. Quan hệ hợp lệ trong schema vẫn cần phù hợp với câu hỏi. Bộ phân loại dự phòng về phạm vi không cấp quyền chạy truy vấn. |
| 1, 2 | `evidence.py:79–152,191–205`, `_read_edge/_quarantine_shared_ids`; `answers.py:142–204`, `_path_slots` | So từ trong trích đoạn để xếp hạng và nhận ra chủ thể chức vụ chưa rõ. Giữ ràng buộc quan sát–cạnh–chiều–revision và cảnh báo chủ thể. Đây là nhiệm vụ kiểm chứng sau truy xuất. |

## 4. Năm phát hiện quan trọng

| Mức | Phát hiện và tác động | Bằng chứng |
|---|---|---|
| Cao | Bộ lọc từ khóa loại bỏ quan hệ hợp lệ ngay trong schema đầu ra. Có thể mất câu trả lời dù tên và cạnh đều tồn tại. | Quan sát V1–V5. `QuestionUnderstanding.interpret`, understanding.py:214–227. |
| Cao | U04 mang phép đếm vào yêu cầu liệt kê. Planner vẫn đánh dấu ready, compiler chặn chính xác. | Quan sát U04-3. `Interpretation.consistent` chỉ kiểm tra một chiều ở understanding.py:122, nhánh sửa multi-hop ở 317–319. query_planning.py:229–230 và cypher.py:183. |
| Cao | Tập hints không thể phân biệt thứ tự, vai trò neo hoặc cùng một quan hệ dùng hai lần. Chỉ mở danh sách tên loại cạnh chưa giải quyết được chiều. | Đối chứng V2 chỉ thêm loại vẫn phải làm rõ. understanding.py:291, query_planning.py:197–228. |
| Vừa | Nhiều nguyên nhân làm rõ nhận cùng một câu trả lời chung. Người dùng không biết cần chọn công ty mẹ, tư cách thành viên hay chức vụ. | Cả năm câu có VinFast đều trả missing_constraints. query_planning.py:193–194, answers.py:237–246. |
| Vừa | Hai bước dùng model có cách kiểm soát ngân sách khác nhau. Mở rộng từ vựng có thể khiến bước hiểu câu chạm trần mà chẩn đoán của bước trả lời vẫn hợp lệ. | models.py:23–49,58–89. Hiểu câu dùng /api/generate, schema động, nhiệt độ cấu hình và num_ctx. Không đặt num_predict hoặc kiểm tra prompt_eval_count như /api/chat. Retry mạng có giới hạn, không sửa nghĩa của bản nháp. context_budget.py:216–258, answers.py:93–129. Rủi ro vượt ngân sách khi đổi thiết kế chưa được đo. |

## 5. Kết quả chẩn đoán và U04

Mỗi câu chạy bằng UTF-8 trong một phiên trống của ChatbotService. Quan sát viên ghi phản hồi JSON thật trước chuẩn hóa, interpretation, ứng viên liên kết, kế hoạch, trạng thái truy xuất, văn bản và nguồn cuối. Tất cả năm câu VinFast có raw intent direct_relationship, hops=1, anchor Organization đúng ID wp:en:58580928, không có mốc thời gian. Cả trước và sau chuẩn hóa, hints đều rỗng. Cả năm có plan clarification, không biên dịch và không có kết quả Neo4j hay dẫn nguồn. Câu cuối giống nhau: “Bạn có thể nêu rõ thực thể, quan hệ hoặc phạm vi cần tra cứu không?”

| Câu hỏi | Nhãn kết quả thực tế | Nhận định ngữ nghĩa |
|---|---|---|
| VinFast trực thuộc ai quản lý? | Organization | Pha trộn cấp tổ chức và người điều hành. Hỏi người dùng muốn công ty cấp trên hay chức vụ của một cá nhân. |
| VinFast trực thuộc công ty nào? | Organization | Cách đọc tự nhiên là tổ chức cấp trên trực tiếp. Trả công ty mẹ với tên quan hệ cụ thể khi có nguồn. |
| VinFast thuộc tập đoàn nào? | Organization | Đích là tổ chức. Quan hệ thành viên và công ty con có thể cùng dẫn đến một tập đoàn, nhưng hai phát biểu có nghĩa pháp lý khác nhau. Chỉ nêu đúng loại quan hệ có bằng chứng. |
| Ai quản lý VinFast? | Person | Chưa xác định quản trị, điều hành hay chức vụ cụ thể. Hỏi rõ vai trò. |
| Ai điều hành VinFast? | Person | Nghiêng về chức năng điều hành hơn câu trên. Không đủ để khẳng định duy nhất CEO đương nhiệm. Có thể hỏi người dùng muốn CEO hay ban điều hành, và ở thời điểm nào. |

Đối chứng Neo4j cho một cạnh SUBSIDIARY_OF từ VinFast đến Tập đoàn Vingroup và không có cạnh MEMBER_COMPANY_OF theo truy vấn hai loại ấy. Các chức vụ được kiểm tra ghi nhận 8 người CEO, 3 chủ tịch và 1 phó CEO. Đây là số người phân biệt theo từng loại trong snapshot, không xác nhận đương nhiệm. Đối chứng compiler V2 chỉ thêm SUBSIDIARY_OF vẫn có nhiều chiều phù hợp.

**U04 đã tái hiện.** Ở cả ba lượt, Qwen chỉ đề xuất SUBSIDIARY_OF, direct_relationship, một bước. Quy tắc tổ hợp phục hồi hai bước, SUBSIDIARY_OF đi xuôi rồi FOUNDED đi ngược đến Person. Hai lượt đầu có aggregation=none, trả đủ năm đường và sáu dẫn nguồn. Lượt thứ ba có aggregation=count, đi qua validation của Interpretation và lập cùng typed_path nhưng bị compiler trả **Aggregation mismatch**, không gọi Neo4j. Đối chứng ngoại tuyến giữ nguyên cách hiểu và liên kết của lượt lỗi, chỉ đổi count thành none thì biên dịch được. Hai báo cáo lịch sử chatbot_answers54_unseen và remediation_replay có U04 thành công. Không có raw draft của lần lỗi lịch sử để chứng minh hai lần cùng nguyên nhân. Ba lượt không ước lượng được tần suất. Lỗi vẫn mở.

## 6. Kiến trúc đích đề nghị

| Phương án | Đánh đổi |
|---|---|
| Thêm từ đồng nghĩa vào regex | Ít thay đổi, phù hợp sửa chính tả cục bộ. Vẫn mất chiều, thứ tự và quan hệ lặp, tốn công theo từng cách hỏi. |
| Một lần Qwen chọn các bước từ danh mục quan hệ ngắn | **Đề nghị.** Giao đúng việc hiểu câu cho Qwen, tận dụng linker, Step, QueryPlan, compiler và evidence hiện có. Dễ kiểm tra từng giao diện. |
| Hai lượt phân loại họ quan hệ rồi lập chuỗi chi tiết | Hữu ích nếu danh mục lớn đến mức không vừa cửa sổ. Tăng độ trễ và có thể loại nhầm loại cạnh ở lượt đầu. Chỉ cân nhắc sau phép đo. |

Tạo danh mục từ giao của mẫu có hướng thực tế trong `chatbot/schema.py:121–152` với định nghĩa tiếng Việt sẵn có ở `src/vnbizgraph/schema.py:2–52`. Gửi mã, nghĩa, loại hai đầu và tính đối xứng, không đưa thuộc tính dài hay dữ liệu hàng. Qwen đề xuất thao tác (danh sách/đếm/xếp hạng), tên trích nguyên văn, vai trò neo, các bước **có thứ tự**, chiều so với neo, loại đích, đơn vị đếm, giới hạn, span thời gian và lựa chọn cần làm rõ. Dấu hiệu từ khóa có thể ưu tiên nghĩa nhưng không thu hẹp enum xuống rỗng. Chỉ linker được cấp ID. Kiểm tra toàn bộ bước, số lượng, mốc thời gian, không tự bỏ điều kiện khi sửa draft.

Chỉ cho phép tối đa một lượt sửa cấu trúc nếu lỗi có thể mô tả ngắn và ngân sách còn đủ. Mơ hồ về nghĩa thực sự phải hỏi lại với lựa chọn có tên. Trước khi bật, tính ngân sách riêng cho prompt hiểu câu, schema, phần trả về và biên an toàn trong 4096 token, kiểm tra bằng số token runtime trên phần cứng hiện có. Không áp bộ đếm riêng của chat template cho /api/generate mà chưa xác nhận. QueryPlan cuối vẫn qua toàn bộ compiler. Bộ sinh câu chỉ được diễn đạt các claim đã được Neo4j và chứng cứ cho phép.

## 7. Ranh giới triển khai đề xuất

Thay đổi nội bộ ở schema ngữ nghĩa, adapter từ cách hiểu sang QueryPlan và chẩn đoán. Kiểm tra tương thích operation/aggregation/steps trước ready, giữ kiểm tra độc lập ở compiler. Ưu tiên đường direct và typed_path, bảo toàn đường cũ cho analytics, session, path count và shared khi chưa có phép đo tương ứng. Giữ API ChatResponse, giới hạn tài nguyên, chiều gốc, phân trang hiện hành theo giới hạn hàng, nguồn bản sửa đổi, model và snapshot. Không cấp quyền thực thi Cypher tự do.

## 8. Rủi ro hồi quy và điểm đối chứng

| Hành vi có thể đổi | Kiểm tra phải bảo toàn |
|---|---|
| Nới từ vựng có thể kéo quan hệ không liên quan vào câu định danh, tên riêng hoặc metrics. | tests/test_chatbot_understanding.py:34–97, test_chatbot_context_remediation.py:31–51. Khi thay schema động, tách kỳ vọng “loại ngoài schema” với “loại có thật nhưng không được câu hỏi hỗ trợ”. |
| Đảo hướng, mất bước hoặc đếm sai vai trò. | tests/test_chatbot_cypher.py:11–76, test_chatbot_remediation.py:38–80,118–137, test_chatbot_final_core.py:45–65. So ID cạnh có hướng và kết quả truy vấn độc lập. |
| Mở rộng toàn đồ thị do mất tên, mất năm hoặc lẫn giữa phiên. | tests/test_chatbot_answer_remediation.py:35–90, test_chatbot_service.py:35–113,136–202, test_chatbot_service_live.py:54–92. |
| Đủ đường nhưng thiếu trích dẫn, gán hiệu lực hiện nay hoặc âm thầm bỏ đầu mút. | tests/test_chatbot_evidence.py:73–174, test_chatbot_context.py:58–146, test_chatbot_answers.py:79–164, test_chatbot_answers_live.py:22–38. |
| Vượt ngân sách hoặc thay cấu trúc API. | tests/test_chatbot_adapters.py:34–71, test_chatbot_context_remediation.py:88, test_api.py:84–143,225. |

## 9. Yêu cầu benchmark cho Phase 8.1.2

Khóa nhóm ngữ nghĩa, phạm vi tên/ID, chiều, chuỗi, đơn vị, mốc thời gian, hành vi làm rõ và nguồn tham chiếu trước khi so sánh. Tách câu diễn đạt tương đương với cặp chỉ đổi nghĩa một yếu tố. Đánh giá riêng hiểu nghĩa, binding, plan, retrieval, grounding, trạng thái và tài nguyên. Chấp nhận các biểu diễn tương đương và kiểm tra cạnh gốc khi quan hệ đối xứng. Chạy hội thoại qua dịch vụ, có đối chứng phủ định, truy vấn độc lập và kiểm tra revision. Đăng ký trước U04 và các ca lặp, giữ mọi lượt lỗi, phân tầng lỗi hạ tầng. Holdout cần người khác lưu ngoài phạm vi tác nhân triển khai. Các câu VinFast đã lộ chỉ thích hợp cho phát triển/chẩn đoán.

## 10. Trình tự đề nghị

1. Khóa bộ đánh giá cùng tham chiếu và giao thức, sau đó đo baseline có raw draft và lý do compiler.
2. Kiểm tra operation/aggregation/steps trước ready, giữ nguyên bộ kiểm tra cuối. Chạy lại nhóm U04, liệt kê và đếm.
3. Thêm danh mục nghĩa ngắn và bước có chiều. Thử trước direct, quan hệ cùng loại hai đầu và chuỗi lặp. Đo ngân sách/độ trễ trước khi mở rộng.
4. Chỉ bật làm rõ hoặc sửa draft có giới hạn sau khi so sánh với baseline trên cùng tập. Đánh giá lại ràng buộc thời gian, đếm, phiên, nguồn và API trước nghiệm thu.
