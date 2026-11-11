# Mạng lưới doanh nhân – doanh nghiệp Việt Nam

Xây dựng **knowledge graph** về mạng lưới lãnh đạo các công ty Việt Nam bằng kỹ thuật
xử lý ngôn ngữ tự nhiên (NLP) trên dữ liệu **Wikipedia tiếng Việt và tiếng Anh**. Hệ thống
trích xuất các quan hệ giữa *Doanh nhân* và *Tập đoàn* — sáng lập, giữ chức vụ, sở hữu,
công ty con, mua bán – sáp nhập, thoái vốn, bổ nhiệm/miễn nhiệm — kèm bằng chứng truy vết
được, rồi lưu vào **Neo4j** và chạy các thuật toán phân tích mạng.

Toàn bộ pipeline có thể **chạy lại từ đầu** và **tái tạo đúng tập dữ liệu** đã bàn giao.

## Pipeline

```
Wikipedia → Thu thập (category/internal link/list) → Làm sạch → NER → Entity Linking
→ Trích xuất quan hệ (Infobox + câu văn + bảng) → Trích xuất thời gian
→ Kiểm tra bằng chứng → Chuẩn hóa & gộp trùng → Knowledge Graph → Neo4j → Phân tích mạng
```

- **Nguồn dữ liệu:** chỉ Wikipedia vi/en (MediaWiki API); không dùng Wikidata, báo chí
  hay nguồn ngoài.
- **NLP theo luật:** nhận dạng thực thể qua liên kết bài và từ điển alias, trích quan hệ
  bằng cú pháp cục bộ và mẫu vai trò (không dùng LLM trong trích xuất).
- **Bằng chứng:** mỗi cạnh lưu đoạn nguồn, locator, URL phiên bản, `pageid`, `revid`,
  phương pháp trích và các mốc thời gian.

## Cấu trúc repository

```
src/vnbizgraph/    Mã nguồn chính (collect, extract, entities, identity, tables,
                   text_nlp, events, listings, database, analysis, audit, evaluate…)
scripts/           Công cụ thu thập mở rộng, đóng gói, kiểm tra tái tạo, báo cáo
tests/             Kiểm thử hồi quy (131 test)
data/raw|cache|processed/   Dữ liệu thô, bộ đệm API, dữ liệu đã xử lý (git-ignored)
data/manifests/    Phạm vi khảo sát, snapshot, bản ghi phiên bản lịch sử
data/evaluation/   Bộ kiểm duyệt Precision (review.html, mẫu CSV)
results/           Thống kê, kiểm chứng Neo4j, phân tích mạng, biểu đồ
queries/           Truy vấn Cypher dùng trong Neo4j Browser
docs/              Tài liệu kỹ thuật (METHODS.md) và báo cáo
```

## Cài đặt

Yêu cầu: **Python 3.14**, **Neo4j Community 5.26.33**, **Java 21**. Môi trường thực nghiệm
đã dùng Windows/PowerShell; các bản Python khác chưa được kiểm chứng với
`requirements.lock.txt`.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.lock.txt
.\.venv\Scripts\python.exe -m pip install --no-deps -e .
.\.venv\Scripts\python.exe scripts\bootstrap_neo4j.py
```

`bootstrap_neo4j.py` tải Neo4j Community + JRE vào `.runtime/` (không cài service hệ thống),
chỉ lắng nghe loopback `bolt://127.0.0.1:17687` / Browser `http://127.0.0.1:17474`. Runtime
cục bộ này tắt xác thực, không dùng cho dịch vụ công khai. Thông tin bí mật đặt qua biến
môi trường (xem `.env.example`); chương trình không tự đọc tệp `.env`.

## Chạy lại đúng dữ liệu đã bàn giao

Giải nén `source-and-results.zip` và `wikipedia-data.zip` vào cùng thư mục, cài đặt rồi chạy:

```powershell
.\.venv\Scripts\python.exe -m pytest -q --basetemp=.pytest_cache\workspace-tmp --junitxml=results\tests.xml
.\.venv\Scripts\python.exe scripts\finalize_dataset.py --snapshot data\processed\input_snapshot.json
.\.venv\Scripts\python.exe -m vnbizgraph.audit
.\.venv\Scripts\python.exe -m vnbizgraph.evaluate
.\.venv\Scripts\python.exe -m vnbizgraph.database
.\.venv\Scripts\python.exe -m vnbizgraph.analysis
.\.venv\Scripts\python.exe scripts\build_report.py
```

Một lệnh trả mã lỗi đồng nghĩa đợt chạy không thành công. Để kiểm tra tái tạo trên cùng máy,
chạy `python scripts/verify_replay.py` (so sánh nút/cạnh/bằng chứng/ứng viên trên snapshot ở
seed băm khác; kết quả ở `results/replay_verification.json`). Đây không thay thế kiểm tra
độc lập trên máy khác.

## Thu thập mở rộng từ đầu

Bộ thu thập dùng hàng đợi thể loại + tìm kiếm có chủ đích, cache từng truy vấn, chờ giữa
request, retry lỗi HTTP/429 (Retry-After), và có thể chạy tiếp sau gián đoạn. Các lệnh chính:

```powershell
.\.venv\Scripts\python.exe -m vnbizgraph.collect pilot
.\.venv\Scripts\python.exe -m vnbizgraph.extract --pilot
.\.venv\Scripts\python.exe -m vnbizgraph.collect expand --depth 5 --limit 4000
.\.venv\Scripts\python.exe -m vnbizgraph.collect neighbors --limit 2000
.\.venv\Scripts\python.exe -m vnbizgraph.collect remainder
.\.venv\Scripts\python.exe scripts\target_expand.py categories --depth 5 --limit 4000
.\.venv\Scripts\python.exe scripts\target_expand.py search --per-query 150
.\.venv\Scripts\python.exe scripts\target_expand.py neighbors --limit 2500
.\.venv\Scripts\python.exe scripts\finalize_dataset.py --historical
.\.venv\Scripts\python.exe -m vnbizgraph.audit
.\.venv\Scripts\python.exe -m vnbizgraph.evaluate
.\.venv\Scripts\python.exe -m vnbizgraph.database
.\.venv\Scripts\python.exe -m vnbizgraph.analysis
.\.venv\Scripts\python.exe scripts\build_report.py
```

Có thể dùng `scripts/run_pipeline.ps1 -Collect -StartDatabase`. Chạy lại collector dùng
phản hồi cache (không mặc định lấy bản Wikipedia mới nhất); muốn đợt thu mới, sao lưu `data/`
trước. Số bài tìm thấy không suy tuyến tính thành số nút/cạnh cuối cùng; **không tự thêm dữ
liệu ngoài Wikipedia**.

## Đánh giá Precision

Mở `data/evaluation/review.html`, điền người kiểm tra, gán nhãn đúng/sai, bấm tải CSV, lưu
thành `data/evaluation/review_labels.csv` rồi tính:

```powershell
.\.venv\Scripts\python.exe -m vnbizgraph.evaluate --labels data\evaluation\review_labels.csv
```

Kết quả ghi vào `results/precision.json` (Precision tổng thể, theo loại, khoảng Wilson 95%).
**Chưa có nhãn người kiểm tra đồng nghĩa Precision chưa được xác nhận độc lập** — không lấy
điểm tự tin của mô hình hay kiểm tra tự động thay thế. Trang HTML không tự lưu khi đóng.

## Neo4j và phân tích mạng

Importer dùng constraint ID duy nhất + `MERGE`, nhập cùng snapshot hai lần để kiểm chứng
không sinh bản ghi trùng (kết quả ở `results/neo4j_verification.json`); chỉ cập nhật/prune
dữ liệu mang namespace `VNBusinessEntity`/`vnbizgraph`. Phân tích mạng (degree, thành phần
liên thông, cộng đồng Louvain, PageRank, đường đi) chạy bằng NetworkX trên dữ liệu đọc ngược
từ Neo4j; GDS là tùy chọn, không tuyên bố đã cài/chạy.

## Đóng gói & giấy phép

Mã nguồn và tài liệu dùng giấy phép **MIT**; văn bản Wikipedia giữ giấy phép nguồn (xem
`DATA_LICENSE.md`). `scripts/package_release.py` tạo ZIP dữ liệu + mã nguồn kèm SHA256;
`scripts/verify_release.py` kiểm tra lại gói trước khi bàn giao.

## Ghi chú về kết quả

Hệ thống hiện đạt **2.662 nút** và **20 loại quan hệ**, còn **cạnh ở 2.754/5.000**; Precision
được chấm hỗ trợ bởi AI và **chưa được kiểm duyệt độc lập**. Các chỉ tiêu chưa đạt không bị
che giấu — xem [`results/STATUS.md`](results/STATUS.md) để có đối chiếu đầy đủ từng yêu cầu.
