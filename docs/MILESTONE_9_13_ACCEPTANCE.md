# Milestone 9.13 · Nghiệm thu ngữ nghĩa và phân tích mạng

Ngày 16/12/2026, nhánh `integration/v2`. Trước sửa, cây làm việc sạch, HEAD và tag `backend-v2-pre-remediation` cùng trỏ tới `e2af30c`. Các thay đổi trong lần đo chưa commit. Hash mã thực chạy nằm trong [trace 16K](../results/remediation_913_trace.json). [Đối chiếu](../results/remediation_913_comparison.json) và [chẩn đoán](../results/remediation_913_diagnostics.json) tách lượt thật khỏi phát lại.

**CONDITIONAL PASS.** Đạt các ngưỡng đúng đã yêu cầu, không có ca nào mất điểm sau QU. Trung vị đầu cuối tăng 40,4%, chưa xác định nguyên nhân vận hành. Hai đối chứng lệch snapshot và bốn ca còn thiếu phán quyết trên tập có lượt vẫn giữ nguyên. Chưa đánh giá holdout.

| Khu vực | Kết luận trong phạm vi đã thử |
|---|---|
| A · Đường đi | PASS. Ba biến thể P1 khớp trên graph, hai ca âm dừng, kiểm thêm Qwen live |
| B · Analytics | PASS. P2 hoạt động trên snapshot khi bật cờ, phân biệt độ dài LCC và số thành phần, từ chối phạm vi không hỗ trợ |
| C · Nhãn đích | PASS. Sửa P3 khi phát lại, không mất kết quả Qwen, giữ điều kiện thời gian và chiều |
| D · Truy vết | PASS. Theo dõi được trường thay đổi, trạng thái kiểm tra và kế hoạch hiệu lực, không thêm request model |

## Development khóa, một lượt Qwen 4B 16K

[Baseline 9.8](../results/ag98_final_development.json) và [lượt 9.13](../results/remediation_913_development.json) khớp cấu hình, digest model, thứ tự 48 ID, hash fixture và scorer. 46 ca có lượt ở cả hai bản. Snapshot Neo4j trước và sau giống nhau. Runner ghi mã 2 do hai reference Emotiv, không chạy lại. Không có lỗi hạ tầng. Bảng dưới giữ số lượng trên toàn tập ở các hàng chính, kèm số ca có thể phán quyết.

| Chỉ tiêu | 9.8 | 9.13 | Có phán quyết ở cả hai |
|---|---:|---:|---:|
| Khớp ngữ nghĩa exact | 45/48 | 45/48 | 45 |
| Truy xuất hoặc dừng đúng | 46/48 | 46/48 | 46 |
| Câu trả lời có căn cứ đã xác nhận | 43/48 | 43/48 | 43 |
| Đầu cuối | 42/48 | 42/48 | 42 |
| Intent | 46/46 | 46/46 | 46 |
| Loại quan hệ | 41/41 | 41/41 | 41 |
| Liên kết thực thể | 43/43 | 43/43 | 43 |
| Chiều và kế hoạch có thứ tự, từng chỉ số | 40/40 | 40/40 | 40 |
| Multi-hop | 8/8 | 8/8 | 8 |
| Thời gian | 41/41 | 41/41 | 41 |
| Tổng hợp và đơn vị theo scorer | 43/43 | 43/43 | 43 |
| Ranking | 1/1 | 1/1 | 1, thiếu 1 |
| Làm rõ | 2/2 | 2/2 | 2 |
| Trích dẫn khớp claim và nguồn | 60/60 | 60/60 | 60 trích dẫn |
| Kế hoạch sai đã chạy | 0/43 | 0/43 | 43 lượt biên dịch |

Hai bên có 49 lượt gồm tiền cảnh, 43 lượt biên dịch, 40 lượt biên dịch là câu cuối. Scorer ghi 0 lỗi invalid_plan trên 46 ca có lượt. Cả 52 đường gồm 50 chắc chắn và 2 chưa đủ căn cứ thời gian giữ nguyên. Đối chiếu từng ca không đổi observed, checks, plan đã lưu, đường, kết quả đếm, văn bản đáp án hoặc trích dẫn. SD010 còn lưu ý phạm vi thương vụ, SD037 và SD039 còn chờ duyệt cách ghi năm. Ba ca này cùng SD036 và hai lỗi Emotiv chưa được công nhận đạt đầu cuối.

### Mười trường chẩn đoán

Mỗi ô là số khớp draft → sau QU và chuẩn hóa tên, mẫu 46 lượt cuối. So tập loại cạnh, không suy thứ tự hoặc số lần lặp từ draft. Số liệu Luna dùng bản lưu, không chấm lại đầu cuối.

| Trường | Qwen 9.8 | Qwen 9.13 live | Luna 9.11 | Luna phát lại 9.13 |
|---|---:|---:|---:|---:|
| Intent | 36 → 46 | 36 → 46 | 44 → 46 | 44 → 46 |
| Chuỗi tên | 35 → 46 | 36 → 46 | 43 → 46 | 43 → 46 |
| Loại cạnh | 41 → 46 | 39 → 46 | 46 → 46 | 46 → 46 |
| Số bước | 37 → 46 | 37 → 46 | 43 → 46 | 43 → 46 |
| Đích | 43 → 46 | 43 → 46 | 36 → 45 | 36 → 46 |
| Tổng hợp | 44 → 46 | 44 → 46 | 46 → 46 | 46 → 46 |
| Chiều xếp hạng | 46 → 46 | 46 → 46 | 46 → 46 | 46 → 46 |
| Giới hạn | 46 → 46 | 46 → 46 | 46 → 46 | 46 → 46 |
| Metric | 46 → 46 | 46 → 46 | 46 → 46 | 46 → 46 |
| Thời gian | 41 → 46 | 41 → 46 | 45 → 46 | 45 → 46 |

Không thấy trường đúng bị sửa thành sai trong 46 lượt mới. Giữa hai lần đo Qwen, draft khớp tên thêm SD021 và SD028, mất SD038 do đưa “doanh nghiệp” vào mentions. SD025 và SD026 trả hints rỗng. Chuẩn hóa loại danh từ chung và phục hồi quan hệ chức vụ cùng SUBSIDIARY_OF. Số khớp ở mười trường bao gồm mặc định và không thay thế exact của evaluator.

### Độ trễ và chi phí token

| Đo trên 46 ca có lượt | 9.8 | 9.13 | Chênh lệch |
|---|---:|---:|---:|
| Trung vị đầu cuối (giây) | 5,487 | 7,703 | +2,216 |
| Tổng thời gian (giây) | 265,773 | 358,969 | +93,196 |
| Tổng giai đoạn QU (giây) | 173,364 | 163,271 | −10,093 |
| Tổng giai đoạn AG (giây) | 86,342 | 187,906 | +101,564 |
| Lời gọi QU / AG | 49 / 38 | 49 / 38 | 0 / 0 |
| Token vào QU / AG | 23.319 / 38.562 | 23.319 / 38.562 | 0 / 0 |
| Token ra QU / AG | 5.439 / 1.665 | 5.456 / 1.664 | +17 / −1 |
| Tổng token vào / ra | 61.881 / 7.104 | 61.881 / 7.120 | 0 / +16 |

Không thêm HTTP request. Chênh lệch tập trung ở giai đoạn AG, hai ca chậm nhất là SD018 và SD025. Tổng thời gian planner 0,057 → 0,043 giây. AG không đổi mã. Một lượt đo không tách được nguyên nhân về tải máy, runtime hoặc model. Cần theo dõi riêng.

**Đề xuất 9.14** là đo độ ổn định và phân rã độ trễ AG trên môi trường kiểm soát, xử lý có phiên bản phần quan sát degree_definition và đối chứng lệch snapshot. Giữ nguyên bản lịch sử. Chưa có kết luận khái quát hóa độc lập. Dừng ở nghiệm thu 9.13.

## Phạm vi và bằng chứng hồi quy

Cùng 49 ca đầu trong [test_remediation_913.py](../tests/test_remediation_913.py) được chạy trước và sau sửa. Kiểm lại bằng cách đọc năm module cũ qua `git show e2af30c:<path>` vào thư mục tạm, ưu tiên thư mục đó trong đường dẫn package của riêng tiến trình kiểm thử. Không đổi checkout. Các ca mới gồm kiểm tra hợp đồng trường bổ sung nên số lỗi ban đầu không phải tỷ lệ sai trên người dùng.

| Nhóm | Đạt trước | Đạt sau | Nội dung kiểm |
|---|---:|---:|---|
| A | 5/19 | 19/19 | Hai đầu, giới hạn, phần dư, đếm, chuỗi mẹ/con lặp |
| B | 6/20 | 20/20 | JSON Schema, metric duy nhất, phạm vi, đại lượng kép |
| C | 2/10 | 10/10 | Bổ ngữ, chiều, nhãn sau biên dịch, mâu thuẫn |
| Tổng | 13/49 | 49/49 | 36 lỗi tái hiện trên mã gốc |

Sau đó bổ sung 18 ca cho cờ snapshot, thiếu số liệu, projection, nhãn, truy vết và tích hợp. Kiểm tra tập trung ngoại tuyến đạt 276, 11 ca live tắt ở lượt này. Năm kiểm thử Neo4j riêng đạt 5/5 gồm kiểm tra mới bằng draft cố định cùng bốn ca compiler. Chúng được tính một lần trong suite đầy đủ.

### A · Đường đi

Lỗi có hai phía. Bỏ cụm độ sâu để lại “qua” khiến câu hợp lệ bị hỏi lại. Ngược lại, chỉ cần từ “đường” có thể mở truy vấn dù còn bộ lọc. `path_form` đọc hai tên đã che, thao tác và một giới hạn trên. Planner kiểm lại câu, ID phân biệt, số bước, phép đếm và chiều. Không nhận trung gian bắt buộc có tên hoặc bất kỳ, độ dài chính xác, hướng bắt buộc hay đường ngắn nhất dưới dạng đường tự do. Cụm “qua tối đa” không buộc có trung gian. Chuỗi sở hữu đọc từ trong ra ngoài, kể cả “doanh nghiệp mẹ” và “công ty con”. Quan hệ bị động có tác nhân nghi vấn xen giữa được nhận diện ở planner.

P1 trên Neo4j cho một đường hai cạnh như nhau ở cả ba biến thể. So ID cạnh với truy vấn đọc độc lập giới hạn 1–2 bước. Kiểm riêng tham số, hai chiều và đoạn độ sâu trong Cypher. Giữ lưu ý 9.10 về liên kết wiki của công ty mẹ có tên hiển thị khác đích. Không diễn giải kết quả thành xác nhận pháp lý.

### B · Metric và phạm vi

Cụm LCC trước đây có thể khiến schema cấm metric hoặc tự thêm components. Nay tách bổ ngữ phạm vi trước khi chốt enum và maxItems, giữ hai metric nếu có hai đại lượng thật. Không có draft gốc của lỗi 9.10 để phân biệt chính xác hai nhánh cũ. Với P2, draft rỗng hoặc đúng một metric đều đến average_path_length. Khi bật cờ, đối chiếu số liệu lưu sẵn cho 1.562 nút, xấp xỉ 4,704 bước. Khi tắt hoặc thiếu số liệu, hệ thống hoãn.

| Đại lượng | Hợp đồng snapshot |
|---|---|
| PageRank | Xếp hạng có hướng theo chiều lưu, không trọng số, có giới hạn và lọc loại nút |
| Bậc | Chỉ xếp hạng số láng giềng phân biệt. Không thay bậc vào, ra hay tổng số quan hệ bằng degree vô hướng đơn |
| Components, clustering | Số thành phần và kích thước lớn nhất, hệ số phân cụm trung bình toàn mạng vô hướng đơn |
| Louvain, k-core | Tổng hợp cộng đồng, lõi cao nhất hoặc xếp hạng core_number. Không trả tổng hợp thay cho tư cách thành viên của một nút |
| Độ dài, đường kính, thế giới nhỏ | LCC vô hướng đơn. Dùng average_shortest_path_lcc, diameter_lcc và so sánh có sẵn. Nêu rõ LCC kể cả khi chỉ hỏi chung về mạng |
| Toàn mạng tường minh cho độ dài, phạm vi con tùy ý, chiều trái projection, lọc năm, nhiều metric | Hỏi lại hoặc hoãn. Không dùng trung bình các cặp tới được để thay cho toàn mạng |
| Mật độ, betweenness, closeness | Không có nhánh trả số liệu xác minh. Không quy đổi thành PageRank hay tự tính |

### C · Đích và vai trò

Bộ nhận dạng cũ đòi danh từ đứng ngay trước “nào”. Quy tắc mới xét cụm nghi vấn có bổ ngữ ngắn ngoài tên. Khi cần, sử dụng loại neo và các đầu hợp lệ theo schema, kiểm lại chiều và nhãn đích ở planner. Trường hợp xung đột chưa giải được dừng trước khi đọc dữ kiện. Khi thử nghiệm, một phiên bản trung gian bỏ suy luận ở chuỗi công ty một bước làm lệch SD032 của Luna. Đã sửa và thêm kiểm thử đối chứng.

Sáu draft P3 cho Organization, bao gồm năm 2023 ở SD038. SD011 giữ MERGED_INTO outgoing, tham số expected đổi từ VNBusinessEntity thành Organization ở Luna. Truy vấn đối chứng chỉ đọc xác nhận tập ID đích. SD036 giữ nghĩa mọi loại. P9 giữ cả bước lặp và thứ tự. Không suy ra thứ tự riêng từ tập hints.

### D · Truy vết

Dùng [hợp đồng nội bộ](QU_INTEGRATION_CONTRACT.md) và `capture_semantics` theo ngữ cảnh gọi. Mỗi bước có hình chiếu trường và danh sách thay đổi, lỗi có tầng và loại, lỗi Pydantic có vị trí đã lọc. Bản kế hoạch bổ sung chiều, nhãn lưu, đích, thời gian, mức sâu, giới hạn, đơn vị đếm, ranking và scope. Không ghi tên, prompt, ID, cấu hình hay giá trị thô không hợp lệ. Các bản ghi “draft” phản ánh dữ liệu đã qua schema. Không thể phục hồi JSON lỗi bị adapter loại bỏ. Không tự sinh lời giải thích về suy nghĩ của model.

## Phát lại ngoại tuyến

Lấy lượt cuối đã giải tham chiếu và raw_draft từ [9.11](../results/mp911_comparison.json). Dùng danh mục giả từ binding đã khóa để kiểm tra QU, planner và compiler mà không gọi model, Neo4j hoặc AG. Không đánh giá lại độ chính xác liên kết độc lập, truy xuất hay đáp án bằng phép thử này. Khớp lại cách so mười trường trên toàn bộ raw và validated gốc trước khi tổng hợp.

| Model | Có draft | Exact cũ → phát lại | Thay đổi diễn giải |
|---|---:|---:|---|
| Qwen | 46/48 | 45 → 45 | Không |
| Luna | 46/48 | 44 → 45 | Chỉ expected_label ở SD011 |

Mỗi bên có 1/46 chưa đủ trường để chấm exact. Sau phát lại, từng trường trong mười trường chẩn đoán đều khớp 46/46 ở cả hai model. SD036 vẫn thiếu degree_definition ở adapter scorer. Không đưa trường này vào phép chấm. Luna là bản lưu thử nghiệm, chưa xác minh tổng tham số ≤9B. Không có kết quả live Luna mới.


## Kiểm chứng live ngoài mẫu 48

[Hai phép thử](../results/remediation_913_diagnostics.json) dùng câu P1 và P2 của 9.10 với Qwen local, bật trả từ snapshot. P1 có draft direct_relationship và hai bước. Sau QU là path_search, planner chọn bounded_path, hai đầu, both, max_hops 2. Truy xuất và đáp án success, một đường, hai trích dẫn. P2 đề xuất đúng một average_path_length. Compiler hoãn analytics theo hợp đồng, không chạy Cypher cho metric. Câu trả lời từ snapshot thành công và ghi rõ 4,704 bước trên thành phần liên thông lớn nhất gồm 1.562 nút. Không suy ra hành vi Luna live từ hai phép thử này.

## Hồi quy

- [Backend](../results/remediation_913_backend.xml) đạt 765/765 trong 519,96 giây, không skip. Đối chiếu tên test giữ đủ 691 ca ở 9.8, thêm bảy ca multi-provider đã có và 67 ca 9.13. Bật CHATBOT_LIVE_TESTS, chỉ dùng dịch vụ local và mock cho remote. Một cảnh báo StarletteDeprecationWarning về httpx trong TestClient, không thay dependency.
- [Evaluator lịch sử](../results/remediation_913_historical.xml) đạt 29/29 riêng trên năm tệp khớp SHA-256. Không dùng snapshot lịch sử để sửa hoặc thay kết quả development.
- Đã đọc lại Neo4j, 2.640 nút và 2.731 cạnh, snapshot `e9f449833b83ec83148811f1703c2ec4f0799719d5c87b1099e8f2bd1b38eeb3`. Kiểm tra từng đối chứng Emotiv bằng graph_reference, cả hai thu được Geoff Mackellar và Lê Thị Thái Tần.
- **SD001** là câu trực tiếp hỏi người sáng lập Emotiv. Đối chứng khóa một cạnh FOUNDED, graph có hai. Dừng trước QU.
- **SD042** là lượt tiếp lời hỏi ai sáng lập tổ chức vừa nhắc tới. Cùng lệch một so với hai cạnh FOUNDED. Dừng trước cả tiền cảnh. Không tính sai lệch này là bằng chứng hiểu sai đại từ.

## Tệp thay đổi

| Nhóm | Đường dẫn |
|---|---|
| Sửa production | `src/vnbizgraph/chatbot/question_forms.py`, `src/vnbizgraph/chatbot/understanding.py`, `src/vnbizgraph/chatbot/query_planning.py`, `src/vnbizgraph/chatbot/analytics.py`, `src/vnbizgraph/chatbot/orchestrator.py` |
| Thêm production | `src/vnbizgraph/chatbot/semantic_trace.py` |
| Thêm kiểm chứng | `tests/test_remediation_913.py`, `scripts/verify_remediation_913.py` |
| Sửa tài liệu | `docs/QU_INTEGRATION_CONTRACT.md`, `docs/PROGRESS.md` |
| Thêm tài liệu | `docs/MILESTONE_9_13_ACCEPTANCE.md` |
| Thêm kết quả | `results/remediation_913_backend.xml`, `results/remediation_913_historical.xml`, `results/remediation_913_diagnostics.json`, `results/remediation_913_comparison.json`, `results/remediation_913_development.json`, `results/remediation_913_trace.json` |

Đọc diff và rà 246 dòng thêm ở sáu tệp production, không tìm thấy mẫu SD kèm ba số, tiền tố wp:vi, wp:en, edge:, ev:, các tên VinES, VinFast, Emotiv, Alain Kittler, Society Management, giá trị 4,704/1562 hay tên fixture và bản chạy ag98/mp911. Nhánh quyết định dùng cấu trúc câu, nhãn, schema và phạm vi metric. Tên đối chứng cụ thể chỉ dùng khi kiểm thử. Đây là bằng chứng trong phạm vi thay đổi đã rà. Không sửa prompt, provider, context mặc định, chính sách tham số, compiler, AG, dữ liệu, evaluator, fixture hay phiên bản lịch sử.

## Lệnh kiểm tra

Chạy tại gốc dự án. Hai lệnh đầu sau thiết lập chỉ xử lý dữ liệu đã lưu. Lệnh --probes giữ kết quả live nếu đã có. Các lệnh kiểm thử tạo tên tệp mới. Không cần đo development lại để tạo bảng so sánh.

~~~powershell
$env:PYTHONUTF8 = '1'
$env:PYTHONPATH = 'src;.'
$env:VNBIZGRAPH_IGNORE_DOTENV = '1'
$env:VNBIZGRAPH_CONFIG_FILE = $null
$py = '.\.venv\Scripts\python.exe'
& $py -m scripts.verify_remediation_913
& $py -m scripts.verify_remediation_913 --compare
$env:CHATBOT_LIVE_TESTS = '1'
& $py -m pytest -q tests/test_remediation_913.py --tb=short
& $py -m scripts.verify_remediation_913 --probes
$id = Get-Date -Format yyyyMMdd-HHmmss
& $py -m scripts.run_qu_acceptance historical --output "results/history-$id.xml"
& $py -m pytest -q tests --ignore=tests/test_semantic_evaluation.py --tb=short -ra "--basetemp=.pytest_cache/remediation-$id" "--junitxml=results/backend-$id.xml"
~~~

Lệnh đo development đã chạy một lần là `& $py -m scripts.run_qu_acceptance development --output results/remediation_913_development.json`. Harness từ chối ghi đè tệp có sẵn.
