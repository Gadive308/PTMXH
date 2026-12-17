# 9.15 · Nghiệm thu tích hợp Entity Profile và hệ thống

**CONDITIONAL PASS · 17/12/2026.** Sẵn sàng bàn giao checkpoint cục bộ trên `integration/v2`. Không có hồi quy P0 mới. Chưa xác minh khả năng khái quát độc lập. Cần nêu giới hạn của tổng quan AI và câu hỏi xếp hạng khi dùng ứng dụng. Chưa phát hành v2.0.0.

[Bản ghi hệ thống](../results/integration_915_system.json) · [Đối chiếu yêu cầu](ACADEMIC_REQUIREMENT_MATRIX.md) · [Kiểm chứng hồ sơ](../results/integration_915_entity_profile.json) · [Hội thoại](../results/integration_915_chat.json)

## Quyết định theo mô-đun

| Hạng mục | Kết luận | Căn cứ |
|---|---|---|
| Chatbot | CONDITIONAL PASS | Luồng hỏi, nối lượt, làm rõ, đếm và từ chối hoạt động. Xếp hạng mặc định trả về deferred_analytics |
| Question Understanding | CONDITIONAL PASS | Giữ 45/48 semantic trên bộ phát triển, 43/43 liên kết. Có ca chưa đủ điều kiện chấm |
| Answer Generation | CONDITIONAL PASS | 7/7 nguồn thật trong 12 lượt thử mới, bảo toàn cơ chế 9.14. Chưa chấm mù ngôn ngữ |
| Multi-hop | PASS | 8/8 có thứ tự từ 9.14, kiểm tra thêm đường hai bước qua web và 40 đường mẫu Profile |
| Graph Explorer | PASS | Có tìm kiếm, lọc, chọn, kéo, mở lân cận, xem cạnh và nguồn, điều hướng sang hồ sơ |
| Network Analytics | PASS | Hai API khớp tệp gốc, trang hiển thị số theo đúng phép chiếu. Không có biểu đồ toàn mạng riêng theo loại quan hệ |
| Entity Profile | CONDITIONAL PASS | Mọi khối chính hoạt động. Cần thận trọng với năm và chủ thể trong tổng quan tự sinh |
| Frontend | PASS | 28/28, typecheck, build và thao tác trên trình duyệt thật |
| Backend | PASS | 788/788, 29/29 lịch sử. Hợp đồng 8 endpoint hiện có không đổi |
| Windows launcher | PASS | Khởi động, dùng lại, dừng riêng web, khởi động lại và phục hồi kết nối |
| Giới hạn học thuật | PASS local | Tổng 4.022.468.096 ≤ 9.000.000.000, policy bật và metadata được xác minh |
| Khái quát độc lập | PENDING | Không có bàn giao holdout riêng đã ký và khóa |

## Nguồn và cách tích hợp

Bắt đầu với working tree sạch. HEAD và tag có chú thích `backend-v2-answer-generation-final` cùng tại [9.14](MILESTONE_9_14_ACCEPTANCE.md), `c2f57c7e3cb6ac55a396d5b6fb7cffcf3f53e614`. Stash `cc60a8cc43876805c09401e937a1db0a3c0116db` và worktree thứ hai `F:\Project\ptmxh-frontend` trên `feature/frontend-alt` tại `2f8b435` được giữ nguyên. Không sửa bản sao lưu 9.14.

Sau `git fetch origin --no-tags --no-prune`, đầu nhánh `origin/feature/frontend` là `b2dac176c076b93222166b15077c79c15e9cff7b`, merge base `d1265e0924cd381de787a49902448ef96ec6f67d`. Các đầu nhánh khác gồm `feature/frontend-alt` 2f8b435, `feature/answer-generation` 3f3cbaf, `final` 52b7ab4 và `main` 4318444. Hai commit liên quan của **Trần Tùng** theo thứ tự lịch sử là

1. `f0030391e17d39b9bd8966732f329214653f9f71` thêm portrait, overview, giao diện và kiểm thử.
2. `b2dac176c076b93222166b15077c79c15e9cff7b` giới hạn mọi cạnh của đường ngắn nhất theo dataset vnbizgraph.

Đã dùng `git cherry-pick --no-commit` lần lượt, gộp thành một commit tích hợp có ghi công và hai SHA. Nhánh chung còn chứa 52b7ab4, 62c0629 và merge 873751f. Merge toàn nhánh có thể kéo theo thay đổi `results/precision.json`, README, công cụ báo cáo và frontend cũ. Explorer đã có ở bản nền, hai route portrait và panel chưa có. Không thay logic, thiết kế hoặc thêm tính năng.

**Xung đột duy nhất** ở `requirements.txt`. Giữ rapidfuzz 3.14.6 của nhánh đích thay cho đề xuất 3.14.7 vì khớp lock và bản cài, portrait không gọi rapidfuzz. python-dotenv 1.2.4 đã có. requirements không còn diff. Không cài thêm package. Git tự hợp nhất API, OpenAPI và TypeScript. Mọi route cũ và cả 36 schema cũ giữ nguyên. Bản chạy có 10 route và 51 schema, khớp hoàn toàn `docs/openapi.json`. Sửa số endpoint và đánh dấu biên bản cũ trong hợp đồng. Panel chỉ bỏ hai dòng trống cuối theo kiểm tra whitespace. Mã Python của Profile giống hệt đầu nhánh nguồn.

## Kiểm chứng Graph Explorer và Entity Profile

Dùng trình duyệt tích hợp 1.280 × 720 và ứng dụng production từ launcher. [Script chỉ đọc](../scripts/verify_integration_915.py) so API với Neo4j 5.26.33 và artifact có sẵn. Chọn người và tổ chức có nhiều cạnh, tổ chức có cả hai chiều, hồ sơ một cạnh không có bài riêng, tổ chức có sự kiện. Không đổi dữ liệu hoặc chạy lại pipeline phân tích mạng.

| Thực thể | Vào / ra | Hiện / tổng cạnh | Nhóm loại × chiều | Nút cách 1 / 2 / 3 bước | Cộng đồng / quy mô | Số sự kiện có năm |
|---|---:|---:|---:|---:|---:|---:|
| Phạm Nhật Vượng | 0 / 15 | 15 / 15 | 4 | 10 / 30 / 360 | 148 / 74 | 0 |
| Sở Giao dịch Chứng khoán Hà Nội | 430 / 0 | 200 / 430 | 3 | 430 / 46 / 498 | 254 / 405 | 0 |
| Vietnam Airlines | 68 / 36 | 104 / 104 | 9 | 78 / 10 / 768 | 124 / 99 | 0 |
| Tran Kinh Doanh | 1 / 0 | 1 / 1 | 1 | 1 / 11 / 356 | 92 / 48 | 1 |
| HSBC | 1 / 4 | 5 / 5 | 4 | 2 / 12 / 6 | 148 / 74 | 3 |

Mỗi hồ sơ đạt 12 nhóm kiểm tra. So 325 quan hệ trả về theo ID, nguồn, đích, láng giềng, loại, chiều, năm và số chứng cứ. Tổng và nhóm dùng toàn bộ quan hệ khớp, kể cả khi cắt danh sách. Kiểm tra thêm 1 cạnh, 1 bước. Phân bố dùng khoảng cách ngắn nhất tới từng nút phân biệt. 40 đường minh họa đối chiếu ID từng cạnh, thứ tự nút và hướng lưu. Đường minh họa có thể đi qua cùng nút với loại cạnh khác nhau. Lấy cạnh đầu mỗi hồ sơ để kiểm nguồn và URL revision qua API. Thiếu entity trả 404, hops=5 và limit=0 trả 422.

- Tìm không dấu “Pham Nhat Vuong”, 11 nút và 15 cạnh. Chọn FOUNDED còn 8 nút và 7 cạnh. Kéo nút, nhấp đúp cạnh WinMart, mở được bảng chứng cứ có revision 75510663. Điều chỉnh độ rộng bằng phím 520 → 496 px. Đã đóng và mở lại panel, chưa đo kéo thanh phân cách bằng chuột.
- Xem thẻ dữ liệu, cộng đồng, multi-hop và timeline của HSBC, chuyển qua thành viên VinFast và thấy hai nhóm đến, đi. Mở chứng cứ FOUNDED của HSBC (Việt Nam), có 5 nguồn, URL được chọn có revision 75688852. Chuyển qua nút liên quan, timeline trống có thông báo. Chỉ kiểm URL, không tải trang ngoài.
- Thấy trạng thái tải, tìm không ra kết quả, lỗi tìm, lỗi hồ sơ và lỗi tổng quan khi web tạm dừng. Sau khởi động lại, bấm kiểm tra kết nối và tìm lại Tim Evans. Hiển thị hồ sơ theo ngữ cảnh với một cạnh. Trạng thái lỗi cũ không tự biến thành dữ liệu mới.
- Tổng quan HSBC sinh thật bằng Qwen, 172 từ theo tách khoảng trắng. Lần đọc tiếp theo trả cached=true. Khớp hạng 126, vào 1, ra 4, k-core 1, cộng đồng 148 có 74 thành viên. Ngày tháng, phần trăm và giao dịch trong đoạn văn có thể bắt nguồn từ trích đoạn ngoài trường năm. Cần kiểm lại phạm vi chủ thể và chứng cứ. Cache theo snapshot và ID trong tiến trình. Thử model không khả dụng bằng kiểm thử giả lập.

![Timeline của HSBC](../results/integration_915_profile.jpg)

## Chatbot, dữ liệu và hiệu năng

[12 lượt API](../results/integration_915_chat.json) trên phiên riêng đều trả HTTP 200. Kiểm cả trạng thái nghiệp vụ. Truy vấn đến FPT Shop trả Phạm Hoàng Duy Nam. Sau câu định danh VinES, “Công ty đó” được giải thành VinES và trả VinFast năm 2023. Hỏi trực tiếp có năm cũng cho cùng kết quả. Truy vấn đếm trả 3 thành viên HĐQT Novaland. PNJ trả hai khả năng với cảnh báo chưa xác nhận hiện tại. Bí danh “Hãng hàng không Quốc gia Việt Nam” có hai ứng viên, hệ thống hỏi lại. Câu hỏi quản lý VinFast cần phân biệt CEO và chủ tịch. Thơ ngoài phạm vi bị từ chối, tên giả trả không tìm thấy. Xếp hạng PageRank trả `deferred_analytics` vì `snapshot_analytics_answers` mặc định tắt. Chỉ reset phiên của script.

Trên giao diện, câu hỏi công ty mẹ hai cấp trả Củ Chi → Tổng công ty Điện lực Thành phố Hồ Chí Minh → Tập đoàn Điện lực Việt Nam. Inspect có ba nút, hai cạnh SUBSIDIARY_OF, hai trích đoạn cùng revision 69470960. Đã bấm Copy và kiểm tra nội dung clipboard có tên đích và marker [2]. Cả 12 lượt API giữ danh sách trích dẫn giống giữa câu trả lời và graph. 7/7 marker khớp ID chứng cứ và provenance khi đọc lại API theo cạnh.

![Đường đi và trích dẫn](../results/integration_915_multihop.jpg)

**Dùng lại development 9.14.** 27/28 hash mã trong [trace](../results/ag914_trace.json) khớp nguyên tệp. Với `api.py`, SHA-256 phần có trước khối bổ sung là `654aaff4bb95466687bd8c6a1b26ea5d5d5fcd167f6f2b4f0bcc164b57705ef7`, trùng bản cũ. Chỉ thêm import portrait và hai GET ở cuối tệp. Không đổi prompt, QU, planner, temporal, AG, provider, schema ChatResponse, route chat, frontend chat, launcher hay mặc định cấu hình. Digest Ollama khớp trace. Không chạy lại 48 ca. Không coi đây là đo đồng thời chat với sinh overview.

| Chỉ số đã đo ở 9.14 | Kết quả sử dụng lại |
|---|---|
| Ngữ nghĩa, truy xuất, đầu cuối | 45/48, 46/48, 42/48 |
| Liên kết, chiều, nhiều bước, thời gian | 43/43, 40/40, 8/8, 41/41 |
| Nguồn, kế hoạch sai đã chạy | 60/60, 0 |
| Độ trễ trung vị và P95 trên 46 ca có lượt | 3,313 và 6,195 giây |

Hai đối chứng Emotiv SD001 và SD042 khóa một đường, snapshot có hai. SD036 thiếu trường chấm xếp hạng, SD010/037/039 còn thiếu phán quyết độc lập. Không thay tiêu chí hoặc sửa kết quả cũ.

## Network Analytics và toàn vẹn dữ liệu

Snapshot `e9f449833b83ec83148811f1703c2ec4f0799719d5c87b1099e8f2bd1b38eeb3`. 834 người, 1.806 tổ chức, 2.731 cạnh, 20 loại. So toàn bộ hai phản hồi analytics với `network_analysis.json` và `node_metrics.json`. Kiểm trình duyệt có 2.531 cạnh đơn có hướng, 2.482 kề vô hướng, 229 thành phần, 260 cộng đồng, LCC 1.562 nút, đường kính 13, trung bình LCC 4,704 so với 4,6835 trên cặp có đường, modularity 0,9128, k-core tối đa 3 và σ 2,0278 trong LCC. Hiển thị biểu đồ phân bố bậc, k-core, kích thước cộng đồng và thành phần, bảng PageRank theo loại và chỉ số nút. Hạng đầu tổ chức có 430 láng giềng. Phân bố quan hệ kiểm qua bộ lọc và nhóm ở hồ sơ. Đếm ba loại nhiều nhất trong Neo4j là LISTED_ON 778, SUBSIDIARY_OF 526 và CHAIRPERSON_OF 330.

Hash SHA-256 luồng thuộc tính nút và cạnh theo ID, gồm nhãn, hai đầu, loại và dữ liệu chứng cứ, khớp trước và sau kiểm thử hồ sơ, sau sinh overview và sau khi khởi động lại. Giữ nguyên hash hai artifact analytics. Chi tiết trong [kết quả Profile](../results/integration_915_entity_profile.json). Không cưỡng bức cập nhật snapshot hay tính lại metric.

![Tổng quan mạng](../results/integration_915_analytics.jpg)

## Hồi quy và vận hành

| Kiểm tra | Kết quả quan sát |
|---|---|
| Profile và API tập trung | 21/21, gồm ghép khối, cache overview, model không sẵn sàng, ID không tồn tại |
| [Backend live](../results/integration_915_backend.xml) | 788/788, 476,54 giây, không skip. So tên giữ đủ 784 ca 9.14, thêm bốn ca, 72 ca thuộc test_multi_provider |
| [Evaluator lịch sử](../results/integration_915_historical.xml) | 29/29 trùng tên suite nền, xác minh 5 hash. Hai XML 9.15 chỉ ẩn hostname |
| Frontend | Vitest 28/28 ở 6 tệp, tsc -b đạt, production build 3.307 module trong 14,62 giây |
| Dependency | Python 3.14.5, pip check đạt, các phiên bản pin khớp lock. Node 24.16.0, npm 11.13.0, npm ls --depth=0 đạt |
| Launcher | Neo4j 5.26.33, Ollama 0.40.22 có sẵn. Lần đầu web 7512, dừng đúng tiến trình, Run.ps1 khởi động web 15060. Chạy lần nữa dùng lại 15060. Health ready, truy cập lại API và trình duyệt được |
| Trạng thái cuối | Đã dừng riêng web thử nghiệm, cổng 8000 đóng. Neo4j 9524 và Ollama 18816 vẫn chạy như trước. Không chạy lại Setup hay thử trên máy sạch |
| Provider | Qwen3 4B Instruct local với 16.384 token, enforcement bật. Remote giữ trần 131.072, dùng test mock và [bằng chứng trước](MILESTONE_9_11_MODEL_COMPARISON.md). Không truy cập tệp khóa, không gọi model bên ngoài |

## Giới hạn và phân loại

- **P0 · Không có.** Không phát hiện hồi quy chặn đóng checkpoint trong phạm vi nghiệm thu.
- **P1 · Chất lượng dữ liệu và diễn giải.** Cạnh `edge:3c0b3b253495fe95445e5d31` có năm 2005 cho DIVESTED. Đoạn nguồn chứa cả mua năm 2005 và bán năm 2017. Có một cạnh DIVESTED năm 2017 riêng. Timeline hiển thị đúng trường đã lưu nhưng không đủ căn cứ coi đó là hai lần thoái vốn riêng. Tổng quan nói năm 1865/1995 về HSBC từ đoạn có ngữ cảnh chi nhánh. Tổng quan không xác thực từng claim hay gắn marker như chatbot. Cần đối chiếu nguồn trước khi dùng các phát biểu này. Đây là giới hạn của dữ liệu và chức năng gốc, không sửa dữ liệu hoặc logic của đồng đội.
- **P1 · Xếp hạng qua chat.** Tính năng mặc định chưa trả số cho SD035/036 như bản nền. Dùng trang Analytics để xem kết quả. Không bật cờ thay đổi hành vi.
- **P2 · Trải nghiệm và kiểm thử.** Nhãn dễ đè nhau trên canvas dày. Tiêu đề hồ sơ lỗi có thể còn “Đang tải…”. Giữ nguyên sáu ca chưa đủ phán quyết đầu cuối đã nêu và cảnh báo Starlette về httpx trong TestClient. Không tự nâng phiên bản.
- **P3 · Tùy chọn.** Kiểm tra thêm kích thước màn hình và thao tác kéo panel bằng chuột khi có đợt kiểm thử trải nghiệm tiếp theo.

## Bàn giao holdout độc lập

[Protocol](SEMANTIC_HOLDOUT_ACCEPTANCE_PROTOCOL.md) yêu cầu người soạn độc lập và người kiểm chứng thứ hai, bộ 32 câu riêng ngoài workspace. [Manifest](../results/semantic_v2_manifest.json) vẫn là development, `specification_only_private_author_pending`. Tên các tệp chatbot_core lịch sử không chứng minh có bộ này. Chưa có manifest riêng khóa, hash và biên bản ký được bàn giao. Đã chạy 0/32, không dùng lại câu đã công khai.

Giao commit được tag `v2-integration-accepted`, hash mã, prompt, schema, scorer và snapshot cho bên giữ đề. Bên đó xác minh cách ly, quota, đối chứng và hash khi chưa khóa, hai người kiểm đủ 32/32 rồi ký và khóa. Chạy evaluator 1.1 trên bản cố định với đường dẫn riêng bằng verify, once và stability theo đăng ký. Báo tất cả lỗi, mẫu số, ca chưa quan sát và phân xử mù. Không chuyển đề/log riêng cho bên tối ưu, không chỉnh mã theo kết quả.

## Danh mục tệp

| Nhóm | Đường dẫn |
|---|---|
| Backend và test | `src/vnbizgraph/api.py`, `src/vnbizgraph/portrait.py`, `tests/test_api.py`, `tests/test_graph_portrait.py` |
| Hợp đồng | `docs/API_CONTRACT.md`, `docs/openapi.json`, `frontend/src/api/endpoints.ts`, `frontend/src/api/schema.d.ts`, `frontend/src/api/types.ts` |
| Giao diện | `frontend/src/app/sidebar/ExplorerSidebar.tsx`, `frontend/src/features/explorer/ExplorerPage.tsx`, `frontend/src/features/explorer/NodePortraitPanel.tsx`, `frontend/src/index.css` |
| Kiểm chứng và tài liệu | `scripts/verify_integration_915.py`, `docs/MILESTONE_9_15_FINAL_ACCEPTANCE.md`, `docs/ACADEMIC_REQUIREMENT_MATRIX.md`, `docs/PROGRESS.md` |
| Kết quả trong results/ với tiền tố integration_915_ | `backend.xml`, `historical.xml`, `chat.json`, `entity_profile.json`, `system.json`, `analytics.jpg`, `profile.jpg`, `multihop.jpg` |

## Tái lập

PowerShell từ gốc repo. Phần lệnh ghi kết quả dùng trong bản thử riêng, các tên đầu ra phải còn trống. Không ghi đè bản nghiệm thu. `system.json` là bản tổng hợp quan sát của đợt này. Các ảnh chụp qua trình duyệt thật. Phép thử Profile và chat yêu cầu launcher đang chạy.

~~~powershell
$py = '.\.venv\Scripts\python.exe'
$env:PYTHONUTF8 = '1'
$env:PYTHONPATH = 'src;.'
$env:VNBIZGRAPH_IGNORE_DOTENV = '1'
$env:VNBIZGRAPH_CONFIG_FILE = $null
& $py -m pip check
& $py -m pytest -q tests/test_graph_portrait.py tests/test_api.py --tb=short --basetemp=.pytest_cache/integration915-focus
npm.cmd --prefix frontend ls --depth=0
npm.cmd --prefix frontend run typecheck
npm.cmd --prefix frontend test -- --maxWorkers=1
npm.cmd --prefix frontend run build
$env:CHATBOT_LIVE_TESTS = '1'
& $py -m scripts.run_qu_acceptance historical --output results/integration_915_historical.xml
& $py -m pytest -q tests --ignore=tests/test_semantic_evaluation.py --tb=short -ra --basetemp=.pytest_cache/integration915-full --junitxml=results/integration_915_backend.xml
& $py -m scripts.launcher run --no-browser
Invoke-RestMethod 'http://127.0.0.1:8000/api/health'
& $py -m scripts.verify_integration_915
& $py -m scripts.verify_integration_915 chat
~~~

Kiểm tra thủ công tại [Chatbot](http://127.0.0.1:8000/chat), [Graph](http://127.0.0.1:8000/explorer) và [Analytics](http://127.0.0.1:8000/analytics) theo các bước trên. Khi thử offline, chỉ dừng đúng web do phiên này tạo. Ghi PID web từ lần khởi động mới. Nếu launcher dùng lại web đã có từ trước thì bỏ qua phép thử dừng. Kiểm quyền sở hữu và mã instance trước khi dừng, không tác động Neo4j hoặc Ollama.

~~~powershell
$env:TEST_WEB_PID = Read-Host 'PID web vừa khởi tạo'
@'
from scripts.launcher import *
with exclusive():
    state = json.loads((STATE / 'services.json').read_text(encoding='utf8'))
    web = state['web']
    if owned(web) and web['pid'] == int(os.environ['TEST_WEB_PID']) and get(URL + '/_launcher')['instance'] == web['instance']:
        stop(state, ['web'])
'@ | & $py -
.\Run.ps1 -NoBrowser
& $py -m scripts.launcher run --no-browser
git diff --name-only backend-v2-answer-generation-final HEAD -- src/vnbizgraph/chatbot frontend/src/features/chat scripts/launcher.py
git show --no-patch v2-integration-accepted
git bundle verify F:\Project\backups\VN-BizGraph-v2-Integration-Accepted.bundle
~~~

Mốc 9.15 dừng ở checkpoint cục bộ. Không push hoặc hợp nhất vào main.
