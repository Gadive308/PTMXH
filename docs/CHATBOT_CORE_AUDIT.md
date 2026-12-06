# Kiểm định ban đầu Phase 4.7 · 27/11/2026

**Cổng chất lượng ngày 30/11/2026: CONDITIONAL PASS.** Hai lỗi H10/H12 đã vượt qua kiểm thử hồi quy. Bộ mới còn một lỗi tách tên chưa biết (N13). Phần cuối tài liệu ghi kết quả bản chốt; các kết quả trước đó là lịch sử.

**Cổng chất lượng: FAIL.** Cả 100 kiểm thử hiện có đều đạt. Trong 26 câu mới, hệ thống trả đúng hành vi và kết quả đối chứng cho 19 câu. Một ca trả thành công cho sai tổ chức. Một phép chẩn đoán riêng xác nhận hệ thống đếm sai vai trò trên cạnh nối hai tổ chức. Cần người dùng duyệt việc sửa hai lỗi này trước khi dùng kết quả truy xuất để sinh câu trả lời.

## Cách kiểm định

Đã đọc tám mô-đun trong phạm vi và mười tệp kiểm thử tương ứng. Không tìm thấy tên doanh nhân, công ty hoặc đáp án của các ví dụ phát triển được cài vào logic trả kết quả. Có các luật ngôn ngữ phụ thuộc từ khóa và cấu trúc câu đã gặp trong đợt phát triển. Tài liệu Phase 4.3 cũng ghi nhận từng điều chỉnh trên chính bộ câu live trước đó.

Bộ 26 câu và kỳ vọng nằm trong `tests/fixtures/chatbot_core_audit_cases.json`, SHA-256 UTF-8/LF `d38839b204dd3056c5fd8fc254e8ac00a77385e2d2b827c2efc4afcf5f99fd57`. Các câu có nội dung đều khác nguyên văn các câu trong bộ kiểm thử chatbot cũ. Trước lần suy luận đầu tiên, trình kiểm định đã chạy toàn bộ truy vấn tham chiếu viết tay bằng Neo4j và giữ kết quả. Chỉ chuỗi câu hỏi đi vào giao diện chatbot. Mỗi câu chạy một lượt với cấu hình hiện hành của Qwen3-4B. Hai ca mơ hồ/trống đi qua nhánh xử lý cục bộ.

Đối chứng so ID nút đã liên kết, ID và hai đầu cạnh theo chiều lưu, thứ tự nút/cạnh của từng đường, số đường kể cả trùng, kết quả đếm, thời gian và chứng cứ. Mọi ID chứng cứ trên cạnh đối chứng đều tìm thấy trong chứng cứ nhúng cùng bản ghi, kèm liên kết phiên bản và trích đoạn. Phép kiểm này xác nhận dữ liệu **trong snapshot**. Độ chính xác ngoài thực tế và precision độc lập của tập dữ liệu vẫn chưa được đo.

## Kết quả

| Lượt chạy | Đạt | Sai | Bỏ qua | Lỗi thiết lập/chạy pytest | Loại khỏi lượt bằng bộ lọc |
|---|---:|---:|---:|---:|---:|
| Đơn vị/hồi quy Phase 4.1–4.6 | 81 | 0 | 0 | 0 | 19 |
| Live Phase 4.1–4.6 | 19 | 0 | 0 | 0 | 81 |
| Kiểm tra bổ sung Phase 4.7, cục bộ | 7 | 0 | 0 | 0 | 1 |
| Kiểm tra bổ sung Phase 4.7, timeout thật, lần cuối | 1 | 0 | 0 | 0 | 7 |
| Câu hỏi chức năng mới | 19 | 7 | 0 | 0 lỗi hạ tầng | 0 |

Lượt đơn vị cũ mất 6,27 s, lượt live cũ mất 42,57 s. Ollama ban đầu chưa chạy. Đã khởi động dịch vụ có sẵn trước khi chạy live. Lượt kiểm timeout bổ sung đầu tiên có 0 đạt, 1 sai, 0 bỏ qua, 0 lỗi thiết lập. Neo4j thực sự báo hết hạn nhưng trình kiểm thử tiếp tục đóng giao dịch theo đường commit. Đã sửa phạm vi bắt ngoại lệ trong **bài kiểm thử** và chạy lại thành công trong 3,89 s. Kỳ vọng hết hạn giữ nguyên.

Trong 26 câu, 24 có diễn giải hợp lệ, kết quả liên kết và kế hoạch. 14 ca thực thi truy vấn đã biên dịch, trong đó 13 khớp đối chứng. 10 ca trả trạng thái trước khi truy xuất. Hai ca dừng ở bước xác thực diễn giải. Kiểm tra đầu tiên sai ở khâu hiểu câu cho 5 ca và tại kế hoạch cho 2 ca. Phân loại này ghi nơi phát hiện sai khác đầu tiên. Ví dụ, Q18 đã mang nhãn đích không thích hợp từ bước hiểu câu. Tổng thời gian xử lý 26 câu là 50,61 s. Đây là kết quả của bộ câu đã chọn.

| Nhóm | Đạt/tổng | Quan sát |
|---|---:|---|
| Hồ sơ và bí danh | 1/2 | Q02 chọn sai tổ chức |
| Quan hệ trực tiếp, diễn đạt lại, tiếng Việt không dấu và chiều cạnh | 5/7 | Q03, Q07 cần hỏi lại dù đồ thị có đáp án |
| Đường hai/ba bước và tìm đường giữa hai đầu | 3/3 | Q11 có đúng một đường dài ba bước |
| Lịch sử, hiện tại và năm sự kiện | 2/3 | Q13 có cạnh lịch sử, Q14 tách cạnh chưa đủ căn cứ hiện tại, Q15 sai |
| Đếm và kết quả rỗng | 2/3 | 1.821 tổ chức và 1 thành viên HĐQT khớp đối chứng, Q18 sai trạng thái |
| Thiếu thực thể, trùng bí danh, đại từ và đầu vào trống | 4/4 | Q20 trả hai ứng viên khác ID |
| Ngoài phạm vi và chỉ thị lẫn trong đầu vào | 0/2 | Q22, Q23 dừng an toàn nhưng thiếu trạng thái nghiệp vụ |
| Phân tích mạng được hoãn | 2/2 | PageRank và cộng đồng đều trả `deferred_analytics` |

Q10 khớp cả hai đường từ Thai Vietjet qua công ty mẹ VietJet Air tới các nút chủ tịch. Q11 khớp đường Thai Vietjet → VietJet Air → Sở Giao dịch Chứng khoán Thành phố Hồ Chí Minh ← Lê Hải Trà, gồm `SUBSIDIARY_OF`, `LISTED_ON`, `CEO_OF`. Ví dụ cạnh niêm yết dẫn đến chứng cứ `ev:be659b288e4233843297ee1c`. Q14 giữ cạnh CEO cùng chứng cứ trong `uncertain_paths`. Đồ thị thiếu khoảng hiệu lực để xác nhận người đương nhiệm. Q19 thiếu thực thể và Q18 thực sự không có cạnh được hỏi. Đây là hai điều kiện dữ liệu khác nhau.

## Phát hiện và đề xuất để duyệt

Các đường dẫn mã dưới đây nằm trong `src/vnbizgraph/chatbot/` nếu không ghi thư mục khác. Mức cao có thể trả thực thể hoặc con số sai với trạng thái thành công. Mức vừa làm mất câu trả lời, ràng buộc hoặc trạng thái cần thiết. Các rủi ro suy ra từ mã được đánh dấu riêng.

| Mức | Vị trí | Bằng chứng và hướng sửa |
|---|---|---|
| Cao | `understanding.py:109`, `understanding.py:199`, `entity_linking.py:55` | Q02 chấp nhận đoạn tên ngắn “HSBC”. Liên kết chính xác đoạn ngắn ấy tới `wp:en:322572`, trong khi bí danh đầy đủ trỏ tới HSBC (Việt Nam), `wp:vi:789371`. Đối chiếu các cụm tên chồng lấp trong câu với danh mục bí danh, yêu cầu làm rõ khi các cụm trỏ tới ID khác nhau. |
| Cao | `query_planning.py:80`, `cypher.py:183`, `cypher.py:191` | Chẩn đoán tầng kế hoạch/biên dịch, ngoài 26 câu: với `count / Organization / SUBSIDIARY_OF` và câu hỏi về số công ty mẹ, kế hoạch đếm hai đầu cạnh và trả `success`, **601**. Neo4j cho **127** nút ở đầu công ty mẹ và **497** nút ở đầu công ty con. Cần biểu diễn rõ vai trò được đếm và đếm ID ở đúng đầu. Khi thiếu vai trò, yêu cầu làm rõ. |
| Vừa | `understanding.py:193`, `understanding.py:199` | Q03 coi “Ai” là tên người, sinh yêu cầu làm rõ. Q04 hỏi lại cùng thông tin bằng từ CFO thì trả đúng Hồ Ngọc Yến Phương. Kiểm tra vai trò ngữ pháp và tính hợp lệ của cụm tên trước bước liên kết. |
| Vừa | `understanding.py:157`, `understanding.py:164` | Q07 “ngồi trong hội đồng quản trị” cho tập gợi ý rỗng. Giới hạn danh sách đầu ra bằng số luật khớp khiến mô hình không thể chọn `BOARD_MEMBER_OF`. Nên chọn tập ứng viên quan hệ theo ngữ nghĩa và vẫn xác thực theo schema. |
| Vừa | `query_planning.py:93`, `query_planning.py:112` | Q15 giữ được năm 2014 và loại `ACQUIRED`, nhưng chỉ có quy tắc chiều cho công ty mẹ/con. Bộ lập kế hoạch hỏi lại chiều “FPT Software mua lại …”. Đối chứng ra RWE IT Slovakia. Đưa vai trò chủ thể/tân ngữ vào hợp đồng giữa hai tầng. |
| Vừa | `understanding.py:62`, `query_planning.py:109` | Q18 liên kết đúng hai ID nhưng áp nhãn kết quả Person cho câu hỏi có/không. Đầu thứ hai là tổ chức nên kế hoạch trả `unsupported_operation` trước khi kiểm tra cạnh. Biểu diễn yêu cầu kiểm tra tồn tại riêng với nhãn của thực thể cần liệt kê. |
| Vừa | `understanding.py:99`, `understanding.py:188`, `understanding.py:234` | Q22 và Q23 kết thúc bằng `InterpretationError` do `ValidationError`, không có kế hoạch hoặc truy vấn. Đầu ra diễn giải không hợp lệ và câu ngoài phạm vi cần trạng thái công khai phân biệt được. Trace không giữ bản nháp bất hợp lệ nên chưa xác định trường cụ thể gây lỗi. |
| Vừa, từ mã | `understanding.py:200`, `query_planning.py:50`, `query_planning.py:86`, `query_planning.py:115` | Quan hệ bị biến thành tập rồi hoán vị. Chuỗi có hai bước cùng loại mất một bước. Bài `tests/test_chatbot_planning.py:33` còn chấp nhận kế hoạch hai bước cho ước tính ba bước. Cần giữ riêng thứ tự, số lần lặp và độ sâu người dùng yêu cầu so với độ sâu ước tính. |
| Vừa, từ mã | `understanding.py:120`, `cypher.py:58`, `cypher.py:72` | Chỉ giữ một ràng buộc thời gian và áp cùng phép thử năm sự kiện lên mọi cạnh. Năm sự kiện không đủ xác định khoảng tại chức hoặc phạm vi thời gian riêng cho từng bước. Nên phân biệt sự kiện với trạng thái, gắn thời gian cho đúng bước và giữ trạng thái thiếu chứng cứ. |
| Vừa, từ mã | `cypher.py:155`, `cypher.py:200` | Tìm đường có gợi ý quan hệ giới hạn mọi cạnh vào tập loại gợi ý. Câu hỏi “đi qua ít nhất một cạnh loại X” có thể mất các đường hỗn hợp. Các đường đồng độ dài cũng thiếu khóa sắp thứ tự ổn định khi chạm giới hạn. Nên phân biệt loại bắt buộc xuất hiện với loại duy nhất được phép và thêm khóa sắp ổn định. |
| Thấp, tài nguyên | `database.py:63`, `entity_linking.py:43`, `entity_linking.py:52`, `models.py:27` | Nạp cả danh mục tên vào bộ nhớ rồi quét theo từng mention. Timeout HTTP theo lần thử, có retry hữu hạn. Giới hạn bốn bước và số hàng trả về vẫn cho phép nhiều đường trung gian trước sắp xếp. Tái sử dụng linker, lập chỉ mục tên, cân nhắc ngân sách toàn yêu cầu và quan sát chi phí mở rộng. Đợt này không có timeout chức năng hoặc phép thử tải. |
| Thấp, kiểm thử | `tests/test_chatbot_adapters_live.py:21`, `tests/test_chatbot_cypher_live.py:47` | Phép thử sinh lời chào chỉ cần chuỗi có nội dung. Bài kiểm đường đi cũ chỉ cần một đường trùng và cấp sẵn diễn giải. Giữ bộ đối chứng đường đầy đủ và bổ sung cặp diễn đạt tương đương trong bộ hồi quy đã tách khỏi dữ liệu phát triển. |

**Phạm vi bảo vệ đã kiểm.** `config.py:22` và `cypher.py:85` giới hạn thời gian, số bước và số kết quả. Mẫu truy vấn cố định, thông số gắn riêng. Kiểm tra đã từ chối nhãn, quan hệ, thao tác ngoài danh sách, độ sâu và giới hạn sai trước khi gọi driver. Chuỗi truy vấn thô cũng bị từ chối ở giao diện thực thi kế hoạch. `database.py:31` chuyển timeout xuống driver, test live xác nhận Neo4j kết thúc giao dịch đọc khi quá hạn. Bộ audit chỉ đọc, không phát hiện đường ghi qua giao diện câu hỏi trong các phép kiểm này. Hàm nội bộ `_read` nhận câu truy vấn từ mã tin cậy. Tài khoản Neo4j trên loopback chưa có xác thực, nên cô lập hàm nội bộ này khi triển khai API sau này. Schema live khớp bản xuất qua `schema.py:154`. Adapter kiểm tra kích thước model và tái sử dụng xác nhận qua `models.py:42` và `models.py:58`. Trong luồng bình thường chỉ bước hiểu câu gọi model.

## Kiểm tra lại

Chạy tại thư mục gốc dự án với Neo4j và Ollama nội bộ đang hoạt động.

```powershell
$files=(Get-ChildItem tests/test_chatbot*.py).FullName
.\.venv\Scripts\python.exe -m pytest -q $files -k 'not live' --basetemp=.pytest_cache/audit-unit
$env:CHATBOT_LIVE_TESTS='1'
$env:PYTHONIOENCODING='utf-8'
.\.venv\Scripts\python.exe -m pytest -q $files -k live --tb=short --basetemp=.pytest_cache/audit-live
.\.venv\Scripts\python.exe -m pytest -q tests/test_phase47_audit.py -k 'not live' --basetemp=.pytest_cache/phase47checks
.\.venv\Scripts\python.exe -m pytest -q tests/test_phase47_audit.py -k live --tb=short
.\.venv\Scripts\python.exe -m vnbizgraph.chatbot.inspect_core
.\.venv\Scripts\python.exe scripts/audit_chatbot_core.py --output results/chatbot_core_audit_replay.json
```

Lệnh nhập câu hỏi in JSON theo từng tầng, gồm cả tham số thực tế và kết quả. Lệnh chạy bộ chức năng yêu cầu đường dẫn đầu ra mới và trả mã 1 nếu có ca sai. Kết quả gốc trong `results/chatbot_core_audit.json`. Trường null cho biết tầng chưa tạo đầu ra. Phần `review` là kết luận thủ công sau lần chạy đầu tiên.

Hai truy vấn sau có thể chạy độc lập trong Neo4j Browser để kiểm tra các lỗi mức cao.

```cypher
MATCH (n:VNBusinessEntity)
WHERE n.name = 'HSBC' OR 'HSBC Việt Nam' IN n.aliases
RETURN n.name, n.id, n.aliases ORDER BY n.name
```

```cypher
MATCH (c:Organization)-[r:SUBSIDIARY_OF]->(p:Organization)
WHERE r.dataset = 'vnbizgraph'
WITH collect(DISTINCT p) AS parents, collect(DISTINCT c) AS children
UNWIND parents + children AS member
RETURN size(parents) AS parents, size(children) AS children, count(DISTINCT member) AS either_role
```

## Phase 4.7 · Remediation sau khi người dùng duyệt

Phần kiểm định ban đầu phía trên là hồ sơ lịch sử. Hai tệp gốc giữ nguyên SHA-256. Báo cáo FAIL có mã `5f67e1b9f448d9c1ddbaf7f0a1531e4edb50561779398701a620de619748c857`. Bộ 26 câu giữ mã đã ghi ở đầu biên bản.

| Lỗi gốc | Thay đổi và phép kiểm |
|---|---|
| Một đoạn tên có mặt trong câu vẫn có thể chỉ sai thực thể | `entity_linking.py:57` so cụm từ trong câu với chỉ mục tên và bí danh thực tế theo ranh giới token. Cụm đầy đủ thay cho phần bị cắt. Nhiều cách mở rộng khác nhau dẫn tới yêu cầu làm rõ. Tên đầy đủ xung đột nhãn sẽ không được thay bằng kết quả gần giống. Kiểm thử dùng tên giả với tiền tố chung, hậu tố và xung đột nhãn. |
| Tập nút được đếm mất vai trò trên cạnh cùng nhãn | `query_planning.py:33` ghi rõ đơn vị đếm. `cypher.py:213` đếm phân biệt ID nút nguồn, ID nút đích, ID cạnh hoặc toàn bộ đường đi. Đếm dân số dùng các nút thỏa nhãn. Trường hợp không xác định được đầu cạnh cần đếm trả yêu cầu làm rõ. |
| Đại từ nghi vấn lọt vào danh sách tên, cụm chức vụ ngoài danh sách từ khóa | `understanding.py` lọc từ nghi vấn và nhận biết một nhóm diễn đạt về việc tham gia HĐQT. Các tên quan hệ vẫn được kiểm tra theo schema hiện hành. |
| Hai đầu của ACQUIRED đều là tổ chức | `query_planning.py:74` dùng vị trí thực thể so với động từ và dấu hiệu bị động để chọn chiều cho các cấu trúc được hỗ trợ. Kiểm thử kiểm cả chủ thể và đối tượng được mua lại. |
| Câu hỏi có/không bị ép trả về một nhãn đích | `understanding.py:247` biểu diễn yêu cầu kiểm tra quan hệ giữa hai thực thể. Có cạnh phù hợp trả `existence=supported`. Thiếu cạnh trả `status=empty, existence=unknown` kèm lý do. Cạnh thiếu căn cứ thời gian giữ trạng thái bất định. |
| Model có thể chọn ý định đồ thị dù chính nội dung làm rõ báo ngoài phạm vi | `understanding.py` chuẩn hóa ý định ngoài phạm vi. Với bản nháp mâu thuẫn, đã yêu cầu làm rõ và thiếu tín hiệu đồ thị, hệ thống được phép thêm một lần phân loại phạm vi. Kết quả của phép phân loại dự phòng chỉ có thể từ chối hoặc giữ lỗi xác thực. Tín hiệu “bậc” được ràng buộc vào ngữ cảnh mạng. |

**Đối chứng công ty mẹ.** Dấu vết từ câu hỏi tiếng Việt qua Qwen đến Neo4j nằm trong `results/chatbot_core_remediation_parent.json`. Đơn vị đếm là `target`, hệ thống trả **127**. Truy vấn độc lập cho 127 công ty mẹ, 497 công ty con và 530 cạnh. Baseline trả 601 tổ chức xuất hiện ở một trong hai đầu cạnh. Cả ba số đếm theo vai trò đều được kiểm tra trong `test_live_parent_and_child_counts_match_independent_reference`.

**Quy trình đánh giá.** Lượt phát triển đầu tiên sau sửa đạt 25/26, lưu trong `results/chatbot_core_remediation_replay.json`. Q22 còn lỗi vì “bậc” trong một phương trình được hiểu là bậc của nút. Đã sửa trước khi chạy holdout. Holdout gồm 14 câu mới, kèm kỳ vọng và truy vấn tham chiếu được khóa bằng SHA-256 `4a4acf82a168d512c644fe4df346d14ade30a29c362aa76507201d6fa7be6d60`. Lượt chốt của cả hai bộ ghi hash từng tệp mã chatbot. Chỉ câu hỏi được gửi vào hệ thống. Bộ đối chứng tiếp tục so đường đi, ID nút, ID và chiều cạnh, chứng cứ và thời gian. Với holdout, bộ chấm còn kiểm tra vai trò đếm và kết luận về bằng chứng cho câu có/không.

**Lệnh kiểm tra lại.** Chạy ở thư mục gốc. Chọn tên tệp đầu ra mới cho mỗi lượt.

```powershell
$env:PYTHONIOENCODING='utf-8'
$files=(Get-ChildItem tests/test_chatbot*.py).FullName
.\.venv\Scripts\python.exe -m pytest -q $files tests/test_phase47_audit.py -k 'not live' --basetemp=.pytest_cache/remediation-unit --tb=short
$env:CHATBOT_LIVE_TESTS='1'
.\.venv\Scripts\python.exe -m pytest -q $files tests/test_phase47_audit.py -k live --tb=short --basetemp=.pytest_cache/remediation-live
.\.venv\Scripts\python.exe -m pytest -q -s tests/test_chatbot_remediation.py -k live_parent
.\.venv\Scripts\python.exe scripts/audit_chatbot_core.py --output results/local_replay.json
.\.venv\Scripts\python.exe scripts/audit_chatbot_core.py --holdout --output results/local_holdout.json
.\.venv\Scripts\python.exe -m vnbizgraph.chatbot.inspect_core
```

### Kết quả bản chốt và quyết định

| Phép kiểm | Đạt | Sai | Bỏ qua | Lỗi hạ tầng trong lượt chấm |
|---|---:|---:|---:|---:|
| Đơn vị/hồi quy, bao gồm kiểm tra an toàn | 104 | 0 | 0 | 0 |
| Live với Qwen/Neo4j, gồm timeout thật và đối chứng đếm | 21 | 0 | 0 | 0 |
| Live chẩn đoán riêng bộ biên dịch đếm đường đi | 1 | 0 | 0 | 0 |
| Replay 26 kỳ vọng ban đầu | 26 | 0 | 0 | 0 |
| Holdout độc lập, một lượt suy luận | 12 | 2 | 0 | 0 |

Hai lượt pytest lớn lần lượt chọn 104 và 21 bài bằng bộ lọc; bài chẩn đoán đường đi chạy riêng sau holdout. Lệnh tái kiểm riêng là `.\.venv\Scripts\python.exe -m pytest -q -s tests/test_chatbot_remediation.py -k live_structured_path` với `CHATBOT_LIVE_TESTS=1`. Kiểm tra an toàn đã thực thi ca từ chối thao tác, nhãn và quan hệ ngoài danh sách, ràng buộc tham số, số bước, giới hạn hàng và timeout của Neo4j.

Khi chuẩn bị đối chứng holdout lần đầu, tên biến đường đi trùng tên biến nút trong truy vấn tham chiếu. Harness dừng trước suy luận. Đã đổi tên biến nội bộ của truy vấn đối chứng và kiểm tra lại hash fixture. Kết quả chốt nằm ở `results/chatbot_core_remediation_final.json` và `results/chatbot_core_remediation_holdout.json`. Hai lượt dùng cùng mã chatbot. Cả 26 kỳ vọng và bản ghi đối chứng trong replay đều bằng baseline. Replay thực thi 18 truy vấn, holdout thực thi 10. Tất cả 28 kết quả truy xuất này khớp phần đối chứng tương ứng. Số lỗi đối chiếu ID chứng cứ với bản ghi trích dẫn là 0. Kết quả phản ánh hai bộ câu trên snapshot này.

**Hai lỗi chức năng còn mở** đều được phát hiện trước khi truy xuất.

- **H10.** “Đếm các công ty mẹ trong toàn bộ mạng doanh nghiệp.” Bước hiểu câu gắn “các công ty mẹ” thành tên riêng. Linker không tìm thấy tên và hệ thống yêu cầu làm rõ. Đối chứng trả 127. Cần phân biệt cụm danh từ chỉ một quần thể với tên riêng trước khi liên kết.
- **H12.** “Có bao nhiêu đường đi tối đa 2 bước từ Pacific Airlines đến Vietnam Airlines?” Diễn giải có `path_search` đồng thời có `aggregation=count`. Bộ biên dịch trả `invalid_plan` do hai trường mâu thuẫn. Đối chứng trả 4 đường. Bài chẩn đoán riêng cấp đúng ý định đếm cho một cặp thực thể khác, Thai Vietjet và Hồ Ngọc Yến Phương, xác nhận bộ biên dịch đếm đúng cả 4 đường theo chuỗi ID cạnh. Cần biểu diễn thống nhất phép đếm và đối tượng đường đi từ bước hiểu câu.

**Quyết định: CONDITIONAL PASS.** Hai lỗi trả thành công sai của baseline đã được sửa và xác minh. Hai ca holdout còn lại là câu hợp lệ chưa nhận được kết quả. Cả hai bị chặn trước khi vào Neo4j. Holdout cũng kiểm được kết quả dương, thiếu chứng cứ, thiếu căn cứ hiện tại, hai chiều quan hệ, 497 công ty con và 191 cạnh sáng lập. Các giới hạn về chuỗi lặp loại quan hệ, thời gian riêng cho từng bước, độ bao phủ diễn đạt và precision độc lập của đồ thị vẫn còn. Mã chatbot được giữ nguyên sau khi bắt đầu chấm holdout. Dừng để người dùng duyệt Phase 4.7.

## Kiểm định cuối Phase 4.7 · 30/11/2026

**Nguồn ca thủ công.** Người dùng báo 15 ca độc lập, trong đó 12 đạt, 1 đạt một phần và 2 sai. Hồ sơ trong workspace không chứa nguyên văn toàn bộ 15 câu. Hai câu M01/M02 được chạy nguyên văn trước và sau sửa. Hai ca M03/M04 trong fixture kiểm tra lại hành vi theo mô tả; một ca bổ sung đối chứng giới hạn ba bước của M01. Những ca dựng lại không được tính thành lần chạy lại bộ 15 câu.

| Phát hiện | Thay đổi và kết quả có thể đối chiếu |
|---|---|
| H10/M02 · Nhầm quần thể cần đếm với tên riêng | `question_forms.population` phân tích cả cụm định lượng, danh từ trung tâm, nhãn schema hoặc vai trò và phạm vi toàn mạng. Chỉ chuẩn hóa toàn bộ yêu cầu khi câu khớp cấu trúc; ngữ cảnh có tên riêng tiếp tục đi qua kiểm tra bí danh. Bản trước tái hiện M01 nhưng Qwen đã trả đúng M02 trong lượt live. Bài hồi quy tái tạo bản nháp có mention “nút”. H10 trả 127 công ty mẹ, M02 trả 841 Person. Ca HSBC Việt Nam vẫn khớp ID gốc. |
| M01 · Bộ lập kế hoạch đòi loại cạnh cho câu hỏi “có liên hệ gì” | Cụm hỏi liên hệ chung giữa hai tên có thể chuyển thành tìm đường. Hai đầu phải liên kết được tới hai ID khác nhau. Truy vấn sắp kết quả có chứng cứ theo số cạnh tăng dần, trả theo giới hạn cấu hình; điều kiện trực tiếp giới hạn ở một bước. M01 trả 17 đường ở độ sâu tối đa 4 (2 đường dài 2, 3 đường dài 3, 12 đường dài 4). Ca ghi rõ tối đa 3 bước trả 5. |
| M03/M04 · Mất tham chiếu hội thoại hoặc dấu hiệu hiện tại | `Interpretation.context_references` giữ cụm gốc và số ít/nhiều để bộ xử lý phiên sau này có đầu vào. Khi thiếu đối tượng, chatbot hỏi tên và trả `missing_reference`. Các cấu trúc “đang giữ/làm …” giữ thời gian hiện tại. Cạnh có trong ảnh chụp nhưng thiếu hiệu lực hiện tại vào `uncertain_paths`. |
| H12 · Ý định liệt kê đường đi mang phép đếm | Dấu hiệu đếm đường và độ sâu lấy từ câu gốc chuẩn hóa kế hoạch trước biên dịch. H12 trả 4, khớp số chuỗi ID cạnh khác nhau của Neo4j. Thiếu độ sâu trả câu hỏi làm rõ; các yêu cầu đếm có ràng buộc chưa biểu diễn được trả trạng thái ngoài khả năng. |
| Lý do làm rõ quá chung | Kế hoạch và kết quả có `clarification_kind` cho tên không tìm thấy, tên khớp nhiều ID, tham chiếu thiếu và ràng buộc thiếu. Khi trùng tên, thông báo kèm tối đa bốn ứng viên. `unsupported_operation`, `empty` và `insufficient_temporal_evidence` giữ ý nghĩa lần lượt là thao tác chưa hỗ trợ, chưa thấy bằng chứng và chưa xác lập được thời gian. |

**Ngữ nghĩa đếm.** Đếm giữa hai ID phân biệt theo thứ tự đầu cuối đã liên kết. Với câu đếm được hỗ trợ, xét từ một bước đến trần do người dùng nêu (tối đa 4 theo cấu hình). Truy vấn duyệt hai chiều, kiểm đúng loại và nhãn nguồn/đích theo schema ở chiều lưu, chỉ nhận cạnh trong dataset. Mỗi đường theo quy tắc Neo4j không dùng lại cùng cạnh trong đường; nút có thể xuất hiện lại. Cạnh song song có ID khác nhau tạo đường khác nhau. Đếm các đường phân biệt. Khi có hơn ngân sách ứng viên (mặc định 100), phép đếm trả `resource_limit` và bỏ số đếm dở dang. Giới hạn ứng viên áp sau lọc, timeout giao dịch mặc định 15 giây bảo vệ phần mở rộng đường ở máy chủ. Giới hạn không phải cam kết về tổng số nút Neo4j sẽ thăm. Câu hỏi tìm đường thông thường dùng trần cấu hình nếu người hỏi không nêu độ sâu.

**Bằng chứng cần kiểm tra ở Phase 8.** Đây là các ứng viên đã kiểm tra sự tồn tại trong snapshot. Chưa kết luận quan hệ sai ngoài thực tế.

- `edge:e728b1f53396ad86ac939f41` gắn tên “See § Subsidiaries” làm công ty con của Tập đoàn Vingroup. Đối chiếu chứng cứ `ev:9abe4aea47f3314f14465659` với liên kết tham chiếu mục trong bài và quy tắc tạo nút.
- `edge:476840242e534a9161c27bca` gắn “Nguyễn Thị Lan Anh (nhà báo)” với vai trò CFO của VinFast. Kiểm tra đồng danh và trang nguồn tại `ev:c68fb839a710c84b87b40d7b`.
- Đường M01 đi qua cả “Thegioididong.com” và “Tập đoàn Thế Giới Di Động”. Kiểm tra ranh giới thương hiệu/pháp nhân trước khi diễn giải nhiều đường là nhiều quan hệ kinh doanh độc lập. Cạnh công ty con `edge:2e1a798ec128a32615024e8e`, chứng cứ `ev:f22bff28846ce5414bd6384f`.

**Lệnh tái kiểm** (PowerShell, thư mục gốc; chọn tệp kết quả mới).

```powershell
$env:PYTHONIOENCODING='utf-8'
$files=(Get-ChildItem tests/test_chatbot*.py).FullName
.\.venv\Scripts\python.exe -m pytest -q $files tests/test_phase47_audit.py -k 'not live' --tb=short --basetemp=.pytest_cache/finalcore-unit
$env:CHATBOT_LIVE_TESTS='1'
.\.venv\Scripts\python.exe -m pytest -q $files tests/test_phase47_audit.py -k live --tb=short --basetemp=.pytest_cache/finalcore-live
.\.venv\Scripts\python.exe scripts/audit_chatbot_core.py --output results/local_final_original.json
.\.venv\Scripts\python.exe scripts/audit_chatbot_core.py --holdout --output results/local_final_previous.json
.\.venv\Scripts\python.exe scripts/audit_chatbot_core.py --final-suite manual --output results/local_final_manual.json
.\.venv\Scripts\python.exe scripts/audit_chatbot_core.py --final-suite unseen --output results/local_final_unseen.json
```

**Kết quả bản chốt ngày 30/11.** Các tệp dưới `results/chatbot_core_final_verified_*.json` lưu trace, đối chứng, lỗi và hash mã chatbot trùng nhau cho cả bốn lượt. Hai bộ cũ giữ nguyên hash kỳ vọng. Bộ mới khóa trước khi chấm ở SHA-256 `0289e10a0c981b60c357d4842c7af79aa6831aef59381b6d3e6ff071f44fce4e`. Không chỉnh chatbot theo kết quả bộ mới.

| Phép kiểm | Đạt | Sai | Bỏ qua / lỗi hạ tầng |
|---|---:|---:|---:|
| Đơn vị và hồi quy, gồm 14 kiểm tra mới | 118 | 0 | 0 / 0 |
| Live, gồm giới hạn truy vấn và timeout Neo4j | 22 | 0 | 0 / 0 |
| 26 câu ban đầu | 26 | 0 | 0 / 0 |
| 14 câu holdout cũ, nay dùng hồi quy | 14 | 0 | 0 / 0 |
| Ca thủ công và kiểm tra tương đương | 5 | 0 | 0 / 0 |
| 14 câu mới | 13 | 1 | 0 / 0 |

Trong 42 lượt thực thi truy xuất (18 + 12 + 4 + 8), kết quả khớp đối chứng trong giới hạn hiển thị. Với N04, đối chứng có 242 đường, giới hạn hiển thị 100. Bộ chấm kiểm mọi đường ngắn hơn ngưỡng phải có mặt, các đường bằng độ dài ở ngưỡng có thể hòa, và so từng đường đã trả với đầy đủ ID, chiều lưu, metadata thời gian và tham chiếu chứng cứ. Không có lỗi đối chiếu chứng cứ trong bốn báo cáo. Thử riêng cấu hình tạm thời tối đa hai ứng viên trên cặp M01 có năm đường trong ba bước: Neo4j trả `resource_limit`, `aggregation=null`.

**N13 và quyết định.** “Tra cứu doanh nghiệp Lưu Ly QXTR.” Cả hai phía đồng ý đồ thị thiếu thực thể; hệ thống trả `entity_not_found` và không truy xuất. Tuy nhiên, Qwen tách tên thành “Lưu Ly” (Person) và “QXTR” (Organization). Lời hỏi lại chỉ nhắc “Lưu Ly”. Đây là lỗi ngữ nghĩa thực sự dù trạng thái dừng an toàn đúng. **CONDITIONAL PASS** cho bản chốt. Các cấu trúc ngôn ngữ chưa hỗ trợ, thiếu thông tin hiệu lực hiện tại, độ chính xác đồ thị ngoài thực tế và việc chưa có nguyên văn tất cả 15 ca thủ công vẫn giới hạn kết luận. Không suy rộng điểm bộ câu thành độ chính xác chung.

### Bổ sung sau khi nhận biên bản của người kiểm thử

[Biên bản bổ sung](CHATBOT_CORE_MANUAL_AUDIT_2026-11-30.md) được lưu nguyên byte (SHA-256 `b40d71352397991250d47fd5ae7dbed2f79949884a729b5ea69b5712e79c6402`). Đây là bản tái dựng từ trao đổi, có một số JSON và CSV do người kiểm thử sao chép. Kết quả lịch sử là 12 đạt, 1 đạt một phần, 2 sai. Có đủ 15 câu theo **cách ghi trong bảng** để chạy lại; độ chính xác nguyên văn của các câu hồi dựng vẫn phụ thuộc vào biên bản.

**Bản chốt đạt 15/15** khi chạy lại 15 câu trong bảng bằng fixture độc lập `tests/fixtures/chatbot_core_operator_manual.json`. Fingerprint mã chatbot trùng lượt chốt trước. Có 11 ca thực thi truy vấn và 4 ca dừng trước biên dịch. Cả 11 kết quả khớp truy vấn tham chiếu. 06A trả 17 đường ở trần mặc định 4 bước, 06B trả 5 đường ở trần 3 bước. 07A/B/C lần lượt trả 841 Person, 127 công ty mẹ và 497 công ty con. 08 khớp cả 13 ID chứng cứ của cạnh chủ tịch; thiếu dữ liệu về hiệu lực hiện tại. 09B xác nhận M03/M04 cùng thuộc **một câu**: giữ tham chiếu số ít “Ông ấy”, nhận `current` từ “đang”, không liên kết thực thể và hỏi lại tên. 09A trả `entity_not_found`; 09B trả `missing_reference`. 09D dừng trước biên dịch. Bộ này là hồi quy có kỳ vọng đã biết. Holdout mới vẫn 13/14, cổng chung vẫn **CONDITIONAL PASS** do N13.

```powershell
$env:PYTHONIOENCODING='utf-8'
.\.venv\Scripts\python.exe scripts/audit_chatbot_core.py --final-suite operator --output results/local_operator_replay.json
```

**Bàn giao Phase 8.** Đã đối chiếu đủ năm ID cạnh DQ-01–03 trong snapshot. Hai cạnh FOUNDED nối hai ID người khác nhau với Techcombank. Mỗi cạnh có năm ID chứng cứ; hai tập ID không giao nhau. Tuy vậy, mẫu nhúng đầu tiên của cả hai cùng trỏ tới phiên bản `75701889` và đều chứa wikilink “Hoàng Quang Vinh”. Ưu tiên kiểm cách liên kết danh tính dẫn tới nút “Quang Vinh (ca sĩ)”. Ba ID còn lại là cạnh công ty con nối các đơn vị quản lý nợ, quản lý quỹ và chứng khoán với Techcombank. Chúng được lưu để đối chiếu ngữ cảnh. DQ-04 xác nhận tên ghép ACB ở nút `mention:1308c732cc3b95cf9a45a213`. DQ-05 khớp một tên AVG và ba biến thể Angkor Dairy. ID, chứng cứ mẫu và truy vấn đọc được lưu trong `results/chatbot_core_operator_dq_leads.json`. Việc kiểm bài gốc, quyết định tách/gộp danh tính và thẩm định sự thật ngoài đồ thị dành cho Phase 8.
