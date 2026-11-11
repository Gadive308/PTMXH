# Hệ thống thực nghiệm mạng doanh nhân – doanh nghiệp

Mã nguồn, bộ thu thập Wikipedia vi/en, NLP theo luật, Neo4j, đánh giá và phân tích
mạng có thể chạy lại. **Đọc số liệu thực chạy và các yêu cầu chưa đạt trong
[results/STATUS.md](results/STATUS.md). Không mặc định đã đạt quy mô hoặc Precision.**

## Các đầu ra

- `data/raw/{vi,en}/`: bài gốc với mã trang, phiên bản, thời gian, SHA256.
- `data/cache/`: phản hồi API để chạy tiếp không tải lại; `data/manifests/`: phạm vi khảo sát.
- `data/processed/{nodes,edges,evidence}.jsonl` và CSV: dữ liệu đã chấp nhận theo luật.
- `data/processed/candidates.jsonl`: tất cả đề xuất, gồm cả trạng thái chờ kiểm tra.
- `data/processed/entity_merges.json`: từng phép nối bài vi/en và nguồn chứng minh.
- `data/processed/mention_identity_audit.json`: hợp nhất/cách ly tên không có bài riêng.
- `data/processed/input_snapshot.json` và `data/raw_revisions/`: tập phiên bản cố định để chạy lại trên máy khác.
- `data/evaluation/review.html`: bộ kiểm duyệt mở trực tiếp bằng trình duyệt.
- `results/`: thống kê, kiểm tra Neo4j, thuật toán, biểu đồ, bảng đối chiếu yêu cầu.
- `docs/METHODS.md`: phạm vi, schema, cách đếm, đánh giá và giới hạn NLP.
- `queries/analysis.cypher`: truy vấn có thể dùng trong Neo4j Browser.

## Cài đặt trên Windows / PowerShell

Đã dùng Python 3.14, Neo4j Community 5.26.33 và Java 21 trong lần thực nghiệm.
Dùng Python 3.14 để khớp `requirements.lock.txt`; các bản Python khác chưa được
kiểm chứng với bộ khóa phụ thuộc này. Cần mạng tới Wikipedia, kho gói Python và nhà phân phối
Neo4j/Java; dữ liệu nghiên cứu vẫn chỉ lấy từ Wikipedia.

Mở PowerShell tại thư mục chứa `pyproject.toml` sau khi giải nén hai gói.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.lock.txt
.\.venv\Scripts\python.exe -m pip install --no-deps -e .
.\.venv\Scripts\python.exe scripts\bootstrap_neo4j.py
```

Bootstrap tải bản Community và JRE vào `.runtime/`, kiểm checksum Java, lưu hash
và URL phần mềm. Không cài service hệ thống. Neo4j chỉ lắng nghe loopback:
`bolt://127.0.0.1:17687`, Browser `http://127.0.0.1:17474`. Runtime thử nghiệm này
tắt xác thực và không dùng cho dịch vụ công khai. Thông tin bí mật không nằm trong
mã nguồn. Khi dùng server khác, đặt biến môi trường theo `.env.example`; chương
trình đọc biến môi trường, không tự đọc tệp `.env`.

## Chạy lại đúng bản dữ liệu đã bàn giao

Giải nén `source-and-results.zip` và `wikipedia-data.zip` vào cùng thư mục dự án,
cài đặt như trên, rồi chạy:

```powershell
.\.venv\Scripts\python.exe -m pytest -q --basetemp=.pytest_cache\workspace-tmp --junitxml=results\tests.xml
.\.venv\Scripts\python.exe scripts\finalize_dataset.py --snapshot data\processed\input_snapshot.json
.\.venv\Scripts\python.exe -m vnbizgraph.audit
.\.venv\Scripts\python.exe -m vnbizgraph.evaluate
.\.venv\Scripts\python.exe -m vnbizgraph.database
.\.venv\Scripts\python.exe -m vnbizgraph.analysis
.\.venv\Scripts\python.exe scripts\build_report.py
```

Không coi việc chạy hết các lệnh là thành công nếu một lệnh trả mã lỗi. Script
PowerShell dừng ngay khi lỗi; đóng gói cũng yêu cầu test/audit đạt và số liệu
Neo4j, phân tích, trích xuất khớp nhau. Bộ thu thập ghi riêng tiêu đề không hợp
lệ/không tồn tại; phản hồi API thiếu `pageid` không làm dừng cả đợt.

Để kiểm tra tái tạo sau khi cố định mã và manifest phát triển, chạy
`python scripts/verify_replay.py` bằng Python trong `.venv`. Script chạy lại đúng
snapshot ở tiến trình có seed băm khác, so sánh nút, cạnh, bằng chứng, ứng viên và
thống kê sau khi chuẩn hóa thứ tự danh sách; kết quả nằm trong
`results/replay_verification.json`. Đây là kiểm tra trên cùng máy, không thay thế
kiểm tra độc lập trên máy khác. Sau đó chạy lại audit/import/analysis để đồng bộ.

## Thu thập mới từ đầu

Đợt mở rộng độ phủ có panel phát triển 160 trang tại
`data/manifests/coverage-trial.json` và kết quả trước/sau trong
`results/coverage_trial/`. Có thể thu thêm các phiên bản Wikipedia cũ bằng
`scripts/historical_expand.py --limit 120` từ môi trường Python của dự án.
Sau khi thu xong, thêm `--historical` vào lệnh `scripts/finalize_dataset.py`
để gộp bằng chứng theo phiên bản. Snapshot xuất ra lưu danh sách phiên bản
đã dùng. Khi tái chạy chính snapshot ấy, chỉ cần `--snapshot`.

```powershell
.\.venv\Scripts\python.exe -m vnbizgraph.collect pilot
.\.venv\Scripts\python.exe -m vnbizgraph.extract --pilot
.\.venv\Scripts\python.exe -m vnbizgraph.collect neighbors --limit 1000
.\.venv\Scripts\python.exe -m vnbizgraph.extract --pilot
.\.venv\Scripts\python.exe -m vnbizgraph.collect expand --depth 3 --limit 1500
.\.venv\Scripts\python.exe -m vnbizgraph.extract
.\.venv\Scripts\python.exe -m vnbizgraph.collect neighbors --limit 1500
.\.venv\Scripts\python.exe -m vnbizgraph.collect remainder
.\.venv\Scripts\python.exe scripts\target_expand.py categories --depth 5 --limit 4000
.\.venv\Scripts\python.exe scripts\target_expand.py search --per-query 150
.\.venv\Scripts\python.exe scripts\target_expand.py neighbors --limit 2500
.\.venv\Scripts\python.exe scripts\finalize_dataset.py
.\.venv\Scripts\python.exe -m pytest -q --basetemp=.pytest_cache\workspace-tmp --junitxml=results\tests.xml
.\.venv\Scripts\python.exe -m vnbizgraph.audit
.\.venv\Scripts\python.exe -m vnbizgraph.evaluate
.\.venv\Scripts\python.exe -m vnbizgraph.database
.\.venv\Scripts\python.exe -m vnbizgraph.analysis
.\.venv\Scripts\python.exe scripts\build_report.py
```

Hoặc dùng `scripts/run_pipeline.ps1 -Collect -StartDatabase`. Để chạy lại với dữ
liệu đã tải, bỏ `-Collect`; để giữ đúng tập phiên bản, thêm `-Snapshot data\processed\input_snapshot.json`.
Chạy lại collector dùng phản hồi cache; không mặc định
lấy bản Wikipedia mới nhất. Muốn làm đợt thu thập mới, sao lưu toàn bộ `data/`
rồi dùng thư mục dự án mới hoặc di chuyển cache có chủ đích. Không trộn kết quả
từ nhiều phiên bản mà không chạy lại extractor và audit.

Bộ thu thập dùng hàng đợi thể loại, cache từng truy vấn, chờ giữa request, retry
HTTP lỗi/429 có Retry-After. Khi gián đoạn, chạy lại cùng lệnh; truy vấn đã hoàn
thành được đọc từ đĩa. Có thể tăng `--depth`, `--limit`; số bài tìm thấy không phải
ước lượng tuyến tính số nút/cạnh cuối cùng. Không tự thêm dữ liệu ngoài Wikipedia.

## Chấm và tính Precision

Mở `data/evaluation/review.html`, điền người kiểm tra, nhãn đúng/sai, lý do và
nhãn sửa; bấm tải CSV. Lưu CSV tải về vào `data/evaluation/review_labels.csv`:

```powershell
.\.venv\Scripts\python.exe -m vnbizgraph.evaluate --labels data\evaluation\review_labels.csv
```

Khi chưa có nhãn người kiểm tra: **chưa xác nhận Precision độc lập**. Công cụ
không chấp nhận ID lạ, ID trùng, nhãn ngoài 0/1 hoặc sửa nội dung mẫu. Chạy lại
lệnh tạo mẫu sẽ đặt lại kết quả Precision chưa chấm; cần giữ CSV nhãn đã tải.
Trang HTML không tự lưu khi đóng trình duyệt; tải CSV trước khi đóng.

## Neo4j và kiểm chứng nhập lặp

Importer dùng constraint ID duy nhất và MERGE. Mỗi lần chạy nhập cùng snapshot
hai lần, so sánh số nút/cạnh/phân bố loại với JSONL rồi ghi
`results/neo4j_verification.json`. Nó chỉ cập nhật/prune dữ liệu mang namespace
`VNBusinessEntity`/`vnbizgraph`, không xóa đồ thị không liên quan.
Thuật toán NetworkX chạy trên dữ liệu đọc ngược từ Neo4j; GDS là tùy chọn, không
được tuyên bố là đã cài hoặc đã chạy. Degree và đường đi được chạy bằng Cypher.

## Chuẩn bị GitHub

Mã nguồn và tài liệu dùng MIT; văn bản Wikipedia giữ giấy phép nguồn, xem
`DATA_LICENSE.md`. `.gitignore` loại venv, runtime, cache, dữ liệu lớn và nhãn
người kiểm tra. `scripts/package_release.py` tạo ZIP dữ liệu và mã nguồn kèm
SHA256 để gắn GitHub Release. Không có thao tác tạo repository hoặc push từ xa.
Khi công bố, kèm `STATUS.md` để không che các chỉ tiêu chưa đạt.

Sau khi chạy lại cùng snapshot, kiểm toán và nhập Neo4j, dùng hai lệnh dưới đây
để đóng gói và kiểm tra bản bàn giao. Lệnh kiểm tra đọc lại hai ZIP, đối chiếu
SHA256, CRC, mã nguồn đã chạy, danh sách phiên bản và đồ thị đã nhập.

```powershell
.\.venv\Scripts\python.exe scripts\package_release.py
.\.venv\Scripts\python.exe scripts\verify_release.py
```

`release/package_verification.json` ghi kết quả kiểm tra gói.
