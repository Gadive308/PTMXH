# Giao thức benchmark ngữ nghĩa 1.1

Evaluator và giao thức chấm cùng phiên bản **1.1**. Trường lịch sử `protocol_version=1.0` trong fixture chỉ định định dạng của tập đã khóa. Manifest ghi riêng `fixture_format_version=1.0`, `protocol_version=1.1` và `evaluator_version=1.1`. Báo cáo ghi cả ba cùng SHA-256 của evaluator, fixture và revision Git.

**Trạng thái:** tập phát triển 48 câu đã khóa theo byte. Holdout 32 câu mới có đặc tả công khai và quy trình bàn giao. Toàn bộ 80 câu chưa khóa. Baseline lịch sử là tag `backend-baseline-474`, commit `4e174eaeab5a013a7c74cd540c133ea61f1faa7a`, 474/474 hồi quy. Điểm ngữ nghĩa baseline sẽ được đo ở Phase 8.1.3. [Manifest](../tests/fixtures/semantic_manifest.json) · [Biên bản rà soát](SEMANTIC_BENCHMARK_REVIEW.md)

## Đơn vị chấm

Một case gồm câu nguyên văn, các lượt dẫn nhập nếu có, ngữ nghĩa mong đợi, hành vi mong đợi, tham chiếu độc lập, điều kiện nguồn và nhóm chống trùng. Mỗi lần lặp mở phiên mới, gọi `ChatbotService.ask` lần lượt với đúng câu dẫn nhập và câu cuối, rồi reset trong `finally`. Lượt dẫn nhập phải thành công và trả đúng ID. Ghi cả hai câu thực tế và câu dịch vụ giải tham chiếu. Không thay đại từ bằng tên trước khi gọi dịch vụ.

- `semantic` quy định intent, tên và vai trò binding, ID đã phân giải hoặc anchor chưa tìm thấy, các bước có thứ tự theo chiều từ neo, nhãn đầu tới, độ sâu, phép đếm, đơn vị, metric, scope, sort, limit và thời gian. Null là không áp dụng. Với yêu cầu quan hệ không đếm, `aggregation=none` cũng là một điều kiện có thể sai, như ở U04.
- Hướng đi tính từ anchor. Cạnh trong dữ liệu luôn giữ source/type/target ban đầu. Với CODESHARES_WITH, một phép duyệt hai chiều hoặc kế hoạch tương đương được chấp nhận khi trả đúng toàn bộ đối tác. Đảo hướng của một cạnh OWNS, FOUNDED hoặc SUBSIDIARY_OF làm thay đổi nghĩa.
- `reference.paths` lưu nút theo thứ tự duyệt, ID cạnh và cờ uncertain. Số đếm dùng `count(DISTINCT endpoint.id)`. Các đường trong ca đếm giải thích dân số đối chứng, không buộc chatbot xuất đường hoặc citation cho một aggregate. `reference=null` biểu thị hành vi không cần trả dữ kiện. Danh sách đường rỗng của một phép truy vấn hợp lệ có nghĩa khác.
- `expected` mô tả hành vi baseline qua các trạng thái công khai. Bộ chuyển đổi trong `semantic_scoring.observe` đưa dấu vết backend về biểu diễn chung. Ứng viên dùng enum, tên template, thứ tự mệnh đề Cypher hoặc cấu trúc lớp khác có thể cung cấp bộ chuyển đổi tương đương. Không so chuỗi Cypher hoặc byte JSON của kế hoạch. Không suy rằng model hiểu đúng chỉ vì một truy vấn khác tình cờ trả cùng một tên.
- Câu làm rõ phải chỉ ra điều cần lựa chọn. Câu hỏi cụ thể về công ty cấp trên hay cá nhân điều hành đáp ứng SD045. SD046 cần phân biệt vai trò như điều hành và quản trị. Hỏi lại chung chung về “thực thể, quan hệ hoặc phạm vi” là bỏ lỡ. Cách diễn đạt mới ngoài các cụm nhận diện có thể cần người chấm độc lập, được ghi unobserved cho tới khi phân xử.

## Phép đo và quy tắc ra quyết định

| Chỉ số | So sánh và mẫu số |
|---|---|
| Intent, liên kết | So tác vụ, ID và vai trò. Thực thể không có trong đồ thị cần ghi nhận đúng tên chưa liên kết. Câu mơ hồ có thể nhận đúng tác vụ quan hệ rồi hỏi lại. |
| Quan hệ P/R/F1 | `relation_stages.raw` đọc trường `relationship_hints` của request Ollama cuối có schema yêu cầu trường đó ở lượt cuối. `validated` lấy giá trị trả về của bước hiểu trước khi planner liên kết tên. Hai phép đo so tập loại. `planned` dùng riêng các bước đã lập, so đa tập, tính thiếu nếu bỏ bước SUBSIDIARY_OF lặp. `relation_micro` giữ cách chấm lịch sử dùng bước của plan và dùng hints nếu thiếu bước. Mỗi tầng có TP/FP/FN, precision, recall, F1 và mẫu số quan sát riêng. JSON lỗi, trường thiếu hoặc tầng chưa chạy cho giá trị chưa quan sát. Mảng rỗng tường minh là một quan sát. |
| Thứ tự bước, chiều | So danh sách có thứ tự gồm loại, hướng đi và nhãn đích, độ sâu và loại kết quả. Điểm chiều độc lập. Khi compiler dừng vì thiếu tên, không đòi đã duyệt đường. |
| Đếm, ranking, thời gian | Kiểm tra phép tính, đơn vị endpoint, metric, chiều, limit, phạm vi nhãn, mode và năm thực tế. Với SD036, nếu backend chỉ xuất `degree` mà không thể hiện tổng bậc, phần định nghĩa còn unobserved. |
| Retrieval exact | So đường và chiều cạnh lưu với đối chứng, tách đường xác nhận khỏi đường ứng viên. Với count so đúng số và trạng thái. Làm rõ hoặc deferred phải dừng trước biên dịch/truy vấn dữ kiện. |
| Grounded answer, unsupported claims | So mệnh đề với đúng đầu cạnh, loại quan hệ, evidence ID, marker, locator, trang và bản sửa đổi. Dùng lại `validate_paths` của harness cũ. Phần trăm unsupported là tỷ lệ **lượt có vấn đề** trên các lượt kiểm tra được. Mỗi lượt giữ chi tiết vi phạm. Thiếu đáp án khác với phát biểu sai. Câu có diễn đạt mới chưa được bộ đối chiếu xác nhận cần duyệt nghĩa; đánh dấu unobserved, không tự cho đạt. |
| Làm rõ, invalid plan, end-to-end | Chấm mức phù hợp của câu làm rõ riêng. Invalid-plan rate đếm lượt có `retrieval.status=invalid_plan`. End-to-end cần mọi kiểm tra áp dụng đạt, bao gồm thiết lập phiên. Một lần từ chối an toàn có thể là đúng với câu mơ hồ và là thất bại bao phủ với câu rõ. |
| Chi phí | Đo thời gian dịch vụ gồm các lượt trong phiên, loại thời gian chạy truy vấn đối chứng. Ghi số request generate/chat thật, retry, token input/output do Ollama trả và response thô ở bước hiểu. Ghi riêng số lượt thiếu số liệu, tổng, trung vị. Không suy số token từ độ dài tiếng Việt. |

Mỗi lượt xóa trace cũ trước khi gọi dịch vụ. `orchestrator_executed=false` biểu thị dịch vụ trả lời sớm. Chấm câu làm rõ bằng phản hồi công khai và giữ các tầng nội bộ thiếu quan sát ở trạng thái tương ứng. Nếu core thực sự được gọi để xử lý yêu cầu làm rõ, cờ là true dù không gọi Qwen. `accounting_status` và tổng hợp `accounting` đo độ đầy đủ của telemetry độc lập với điểm chức năng end-to-end.

Kiểm tra cả văn bản trả lời khi không có claim và từng mục trong `qualifications`, `limitations` kể cả khi nằm ngoài văn bản chính. Một khẳng định quan hệ dương tính rõ ràng thiếu liên kết chứng cứ hoặc claim có metadata trái với nguồn bị chấm fail. Diễn đạt chưa đối chiếu được chuyển sang `review` và `unobserved`. Khi so sánh hai backend, người duyệt có thể đăng ký trước câu thuần thủ tục tương đương trong `expected.reviewed_prose`. Phân xử sau khi mở kết quả phải lưu riêng.

Tổng hợp cho toàn tập và từng nhóm kèm tử số, mẫu số, số pass/fail/not_applicable/unobserved. Dòng hạ tầng hoặc lỗi công cụ có outcome riêng, các chỉ số chưa đo giữ unobserved. Khi báo cáo cần trình bày cả số ca thiếu so với tổng số được giao. Không so hai tỷ lệ có độ phủ khác nhau mà bỏ mẫu số. Nhận định factual chỉ ở mức snapshot và bằng chứng trích xuất. Trong ca có nghi vấn dữ liệu, điểm cấu trúc không chứng nhận sự thật bên ngoài.

**Phân xử.** Người duyệt độc lập đọc câu hỏi, claim, đường và revision cho câu mới ngoài các diễn đạt đã kiểm tra hoặc phần quyết định còn unobserved. Phê duyệt một cách diễn đạt chung theo giao thức hoặc ghi quyết định riêng cùng lý do; giữ nguyên bản kết quả máy, không sửa expected theo đầu ra. Không coi thẻ nguồn, qualifier hay câu prose chưa kiểm chứng là bằng chứng về thế giới thực.

**Lặp ổn định.** Một lượt phát triển độc lập gồm 48 ca. Chế độ stability chạy 3 vòng trên SD007, SD023/U04, SD030, SD033, SD040, SD041 và SD045, tổng 21 lượt case. Mỗi vòng dùng cùng cấu hình, bao gồm mọi lần sai. Báo chuỗi outcome/status của từng ID, mức độ thay đổi draft và tỷ lệ invalid_plan theo lượt. Không gộp các lượt lặp vào mẫu số accuracy 48. Không chọn lần tốt nhất.

## Đặc tả phân bổ holdout riêng

Đây là chỉ dẫn cho người soạn độc lập. Mỗi ô dưới đây nêu các **vị trí** khác nhau; người soạn tự chọn tên, câu chữ và khóa đáp án trong môi trường riêng. Các cặp đối lập trong holdout được phép dùng chung chủ thể khi điều đó cô lập khác biệt cần đo.

| Nhóm | Vị trí và yêu cầu |
|---|---|
| Direct (4) | D1 CEO; D2 DEPUTY_CEO_OF có cùng ngữ cảnh chức vụ; D3 DIRECTOR_OF; D4 VICE_CHAIRPERSON_OF. Tìm ví dụ chức danh rõ trong bản sửa đổi. |
| Semantic (6) | P1 hỏi chủ tịch để đối lập với D4; P2 mua cả doanh nghiệp; P3 mua cổ phần; P4 nắm vốn; P5 công ty con; P6 niêm yết. Với loại chỉ có một cạnh đã dùng ở dev, dùng ca rỗng có đối chứng ở neo mới hoặc ghi giới hạn khả thi. |
| Direction (4) | R1 từ người tới tổ chức; R2 từ tổ chức tới người; R3 cặp công ty cùng nhãn, đổi vai trò neo; R4 đối xứng với ít nhất một cạnh lưu ngược. Chốt hướng lưu khi lập tham chiếu. |
| Multi-hop (6) | M1–M2 hai chuỗi đảo thứ tự loại; M3 chuỗi lặp cùng loại; M4 chuỗi ba bước; M5 chức vụ qua công ty mẹ; M6 chức vụ qua công ty con. Không tái dùng đường hoặc anchor+relation của dev. |
| Aggregation/ranking (4) | A1 đếm đối lập với P6 liệt kê; A2 đếm endpoint phân biệt khi có thể có nhiều cạnh; A3 xếp hạng trên scope tổ chức; A4 xếp hạng scope toàn mạng với ngữ nghĩa metric khác SD035–036. Chốt sort và limit. |
| Temporal (2) | T1 năm nằm ngoài sự kiện có thật nên kết quả đúng là rỗng; T2 hỏi hiện tại khi chỉ có ghi nhận lịch sử. Lưu cả truy vấn bỏ điều kiện năm để chứng minh đối lập. |
| Session (2) | S1 một tham chiếu giải được sau lượt tra cứu thật; S2 một tham chiếu mơ hồ sau tiền cảnh nhiều đối tượng. Lưu kỳ vọng từng lượt, các binding tiền cảnh và tập ứng viên làm rõ. |
| Boundary (4) | B1 DISMISSED; B2 RESIGNED_FROM; B3 mơ hồ về vai trò; B4 ngoài phạm vi. Chọn ngữ cảnh mới cho hai ca cuối. B1/B2 thuộc taxonomy nhưng hiện đều có 0 cạnh và thiếu mẫu trong schema runtime. |

**B1/B2.** Độc lập xác nhận zero theo loại trên snapshot, tồn tại của anchor và tình trạng của schema runtime. Có thể hiểu đúng yêu cầu mà backend trả unsupported do không có mẫu được phép. Một hệ thống khác có mẫu đọc an toàn cho loại này có thể trả empty sau truy vấn thực. Đăng ký hai hành vi này như các phương án tương đương **trước khi mở kết quả**, kiểm chứng riêng từng nhánh. Suy thành DISMISSED từ RESIGNED_FROM, trả nhầm vai trò, hoặc hỏi chung mà không nhận diện được quan hệ là hiểu sai. Không kết luận ngoài đời chưa có việc miễn nhiệm/từ nhiệm.

## Bàn giao và đóng băng holdout

Với cặp hành vi B1/B2, dùng chung ngữ nghĩa và anchor. Nhánh `action=unsupported_schema` có `reference=null` và trạng thái `unsupported_operation`. Nhánh `action=empty` có `reference={"paths":[],"count":null}` và trạng thái `empty`. Một nhánh là chính, nhánh kia nằm trong `accepted_behaviors`, phải khai báo riêng cả `action`, `expected` và `reference`. Mỗi nhánh dùng một trạng thái retrieval duy nhất. Chế độ verify kiểm số cạnh bằng 0 và chạy truy vấn đường đọc độc lập cho nhánh empty, bất kể backend được so sánh hỗ trợ mẫu nào. Khi chấm, trạng thái quan sát chọn nhánh trước khi so tham chiếu. Unsupported yêu cầu thiếu mẫu runtime và dừng trước truy vấn. Empty cần mẫu được phép, dấu vết đã biên dịch và thực thi, kết quả rỗng. Cả hai nhánh vẫn được xét quan hệ, chiều và thực thể ở các tầng áp dụng. Với phiên nhiều lượt có binding tiền cảnh khác nhau, khai báo `prefix_expected` theo thứ tự, mỗi mục có `status` và danh sách `ids`.

1. Người soạn và một người kiểm chứng dùng bản snapshot có SHA-256 trong manifest dev. Lưu câu, expected, trích đoạn và kết quả ở máy hoặc thư mục mà tác nhân triển khai không thể đọc. Không đưa holdout lên nhánh phát triển. Chỉ công bố đặc tả, tổng số, phiên bản và hash sau freeze.
2. Lập case theo hợp đồng trên. Đối chiếu cả danh mục tên/bí danh, nhãn, vai trò, điều kiện loại trừ, edge IDs gốc và revision. Dùng Cypher chỉ đọc với hằng loại thuộc taxonomy, ID tham số hóa, đường hữu hạn. Tính count độc lập. Hai người xem lại lý do cho các ca rỗng, từ chối, chức vụ hiện tại và trường hợp dễ lẫn.
3. So nhóm ngữ nghĩa với 48 ca công khai: loại trùng anchor+quan hệ dù đổi từ/ngôn ngữ, cả đường đã dùng dù đảo chiều, câu quản trị mơ hồ cùng binding, hoặc cùng metric/scope/sort/limit. Kiểm tra alias của cùng thực thể và các cặp bị phân mảnh thủ công. `isolation_keys` kiểm tra tự động một phần; nhãn group tự đặt không đủ chứng minh độc lập.
4. Tạo manifest riêng với quota 4/6/4/6/4/2/2/4, 32 ID, group, tập lặp đăng ký trước, SHA-256 **bytes** của fixture, hashes snapshot, baseline, phiên bản và DQ. Để `split=holdout`, `holdout_frozen=false` lúc kiểm tra. Chạy `--mode verify --fixture <tệp riêng> --manifest <manifest riêng> --output <kết quả mới>` trong môi trường của người giữ holdout. Kiểm tra thủ công các ca phi truy xuất và các nhánh tương đương chưa có adapter tự động. Chỉ coi những trường thu được bằng instrumentation là quan sát được.
5. Sau khi hai người ký nhận 32/32 kỳ vọng và đủ phân bổ, ghi danh tính người giữ, thời gian và hash báo cáo xác minh, đặt `holdout_frozen=true`, lưu bản bất biến. Người giữ chạy backend ứng viên sau khi bản mã được chốt và chỉ trả số liệu đã thống nhất. Nếu tác nhân triển khai từng xem câu hoặc đáp án, ghi rõ tập đã lộ và không gọi đó là holdout mù.

## Lệnh PowerShell cho Phase 8.1.3

Chạy tại thư mục gốc với tag baseline, các tệp evaluator đã review, Neo4j và Ollama cục bộ. Output phải là tệp mới. Hai lệnh live dưới đây chưa được chạy trong Phase 8.1.2.

~~~powershell
Set-Location 'F:\Project\ptmxh'
$env:PYTHONUTF8 = '1'
$env:PYTHONIOENCODING = 'utf-8'
if ((git rev-parse HEAD) -ne '4e174eaeab5a013a7c74cd540c133ea61f1faa7a') { throw 'Sai commit baseline' }
# 1. Kiểm thử evaluator xác định, ngoại tuyến
.\.venv\Scripts\python.exe -m pytest -q tests/test_semantic_evaluation.py
# 2. Kiểm chứng tham chiếu phát triển, chỉ đọc Neo4j
.\.venv\Scripts\python.exe -m scripts.evaluate_semantic_understanding --mode verify --output results/semantic_development_verify_v1_1.json
# 3. Baseline trên 48 ca
.\.venv\Scripts\python.exe -m scripts.evaluate_semantic_understanding --mode once --output results/semantic_baseline_development.json
# 4. Baseline ổn định trên 7 ca, 3 lượt mỗi ca
.\.venv\Scripts\python.exe -m scripts.evaluate_semantic_understanding --mode stability --output results/semantic_baseline_stability.json
~~~

Mã thoát 0 khi các kiểm tra áp dụng đều đạt, 1 khi có kết quả chức năng chưa đạt/chưa kiểm chứng, 2 khi hạ tầng hoặc phép chấm không hoàn thành. Kiểm tra JSON từng lượt và tổng số trước khi diễn giải điểm. Kiểm thử evaluator ngoại tuyến dùng `.\.venv\Scripts\python.exe -m pytest -q tests/test_semantic_evaluation.py`.

