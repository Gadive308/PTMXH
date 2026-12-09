# VN BizGraph — Frontend

Giao diện web tiếng Việt cho **VN BizGraph**: hỏi đáp GraphRAG bằng SLM, khám phá đồ thị
tri thức doanh nhân/doanh nghiệp và phân tích mạng xã hội.

Frontend này chỉ gọi REST/JSON API của backend FastAPI (`docs/API_CONTRACT.md`,
`docs/openapi.json`). Không gọi LLM trực tiếp từ trình duyệt, không truy cập Neo4j, không
sửa backend.

## Yêu cầu

- Node.js 20+ (đã kiểm tra trên Node 26).
- Backend FastAPI đang chạy ở `http://127.0.0.1:8000` (xem `README.md` ở thư mục gốc).

## Cài đặt

```bash
cd frontend
npm ci
```

## Cấu hình

Copy `.env.example` thành `.env.local` và chỉnh nếu cần:

| Biến | Mặc định | Ý nghĩa |
| --- | --- | --- |
| `VITE_API_BASE_URL` | `http://127.0.0.1:8000` | Base URL của backend |
| `VITE_CHAT_TIMEOUT_MS` | `180000` | Timeout cho `POST /api/chat` (SLM chạy chậm) |
| `VITE_DEFAULT_TIMEOUT_MS` | `20000` | Timeout cho các request còn lại |

Không đưa secret vào `.env`; API chỉ dành cho demo local.

## Chạy

```bash
npm run dev          # dev server tại http://localhost:5173 (strictPort)
```

CORS của backend cho phép origin `http://localhost:5173` và `http://127.0.0.1:5173`.

## Build và kiểm tra

```bash
npm run lint         # oxlint
npm run typecheck    # tsc -b
npm test             # vitest run
npm run build        # tsc -b && vite build
npm run preview      # chạy bản build tại http://localhost:5173
```

## Các màn hình

- **`/chat`** — Chatbot GraphRAG: hỏi đáp, hỏi tiếp theo ngữ cảnh phiên, citation,
  cảnh báo, đồ thị câu trả lời với highlight đường suy luận multi-hop và đường không
  chắc chắn.
- **`/analytics`** — Dashboard phân tích mạng: node/cạnh, thành phần liên thông,
  community, PageRank, k-core, small-world.
- **`/explorer`** — Khám phá đồ thị: tìm kiếm thực thể, mở rộng 1-hop, lọc loại quan
  hệ, xem chứng cứ của từng cạnh. Dùng chung `GraphViewport` với cửa sổ inspect: dot grid
  bám pan/zoom, thanh zoom 25–200%, nhãn quan hệ, chú thích. Click chỉ highlight node/cạnh
  (không dim phần còn lại); nhấp đúp node để mở rộng, nhấp đúp cạnh để mở chứng cứ.

## Giao diện

- **Sidebar trái dùng chung** cho cả 3 màn hình:
  - Đầu sidebar: logo + tên VN BizGraph (trái) và nút ẩn/hiện (phải).
  - 3 mục **Chatbot / Analytics / Graph** xếp dọc để đổi mode.
  - Nội dung dưới card đổi theo mode:
    - `/chat`: danh sách hội thoại và nút tạo hội thoại mới.
    - `/analytics`: mục lục điều hướng nhanh tới các phần dashboard.
    - `/explorer`: ô tìm kiếm thực thể và kết quả.
- Nút toggle ẩn/hiện dùng animation Framer Motion; khi thu gọn còn rail 56px,
  ẩn logo và icon tín hiệu, chỉ giữ toggle, icon mode và gear.
- Phần chân sidebar (ngăn bằng đường kẻ mỏng): bên trái là chấm tròn tín hiệu kết nối +
  phiên bản (`v1.0`), bên phải là icon cài đặt.
- Popover cài đặt chỉ gồm `Backend` + tên model và `Hiển thị` + một icon đổi chế độ
  màu mỗi lần bấm (**Sáng sứ → Tối graphite → Tự động**), có animation fade.
- Hai giao diện cơ bản: **Porcelain (sáng sứ)** và **Graphite (tối graphite)**; không còn
  tuỳ chọn 7 màu nhấn. Cả hai dùng chung một thang neutral (zinc) cho text/border, màu nhấn
  đơn sắc (graphite ở nền sáng, porcelain ở nền tối) và focus ring 2px theo màu nhấn.
- `Tự động` theo `prefers-color-scheme`; lựa chọn lưu trong `localStorage` khóa
  `vnbizgraph.theme` và áp dụng trước khi React mount để tránh nháy màu.
- Đồ thị Cytoscape và biểu đồ Recharts đổi màu theo chế độ đang chọn.
- **Chat**:
  - Phía trên bubble bot là dòng `Tên model - phương pháp` (ví dụ `qwen3:4b-instruct - hybrid`).
  - Bubble phản hồi chỉ chứa câu trả lời chính; không còn dòng metadata mờ bên dưới.
  - Dưới bubble, căn trái là 3 nút icon: **Pop out**, **Trả lời lại** (tạo lại câu trả lời tại chỗ)
    và **Copy** câu trả lời (icon đổi thành dấu check trong ~1.5s).
  - Bấm **Pop out** mở cửa sổ inspect dạng popup ngay trong vùng chat: chat phía sau được
    làm mờ nhẹ + tối đi; popup có nút X ở góc trên phải, đóng bằng X/`Esc`/bấm nền.
    Trên mobile (< 1024px) popup mở fullscreen.
  - Popup là cửa sổ **4:3 nằm ngang** (tối đa 1320px), luôn nằm trong vùng chat; header góc
    trái hiển thị đầy đủ tiếng Việt: trạng thái, `Đường truy xuất`, `Đường được hỗ trợ`,
    `Ngữ cảnh mô hình`, thời gian `ms`; nút X ở bên phải. Hai ngăn cạnh nhau từ 1024px với
    độ rộng cố định; ngăn trái là đồ thị + dropdown đường truy xuất, ngăn phải là câu hỏi,
    câu trả lời, dẫn nguồn, lưu ý, giới hạn, cảnh báo chứng cứ. Mobile (<1024px) fullscreen
    và xếp dọc.
- **Bảng đồ thị trong cửa sổ Inspect**:
  - Không còn thanh tiêu đề riêng; ngăn trái gồm hộp đồ thị (tự giãn hết chiều cao, gap dày
    hơn) và **dropdown chọn đường truy xuất** ở dưới; không có khối nguồn/đường đang chọn.
  - Hộp đồ thị có nền xám pha màu accent và **dot grid bám theo pan/zoom**; checkbox
    **Nhãn quan hệ** trơn ở góc trên trái; thanh ngang góc dưới phải là một list có
    separator: **sắp xếp · chú thích · phóng to · % zoom · thu nhỏ**.
  - Toàn bộ zoom dùng chung một thang %: mốc 100% tương ứng cỡ hiển thị trước đây của
    150%, mặc định mở ở 100%. Nút +/- nhảy giữa các mức **25 · 50 · 75 · 100 · 125 · 150 ·
    175 · 200%**; lăn chuột đổi đúng **±10 điểm %** mỗi nấc và chặn trong 25–200%. Cả hai
    đều animate mượt (~180ms), nút zoom quanh tâm còn chuột zoom quanh con trỏ.
  - Nút **sắp xếp** giữ nguyên % zoom hiện tại và cache layout: lần đầu tính vị trí, các
    lần bấm sau áp lại đúng layout đó thay vì sắp xếp lại liên tục. Nút chú thích mở
    popover legend.
  - Node/edge render theo phong cách Obsidian; click node chỉ làm nổi node đó, click edge chỉ
    làm dày edge đó; chọn một đường trong dropdown sẽ làm nổi toàn bộ node/edge của đường.
    Các phần tử còn lại giữ nguyên, không bị làm mờ.
  - Chỉ nút **sắp xếp lại** mới chạy lại layout node; đổi kích thước/đổi độ rộng hai ngăn chỉ fit khung.
- **Responsive** (`< 1024px`):
  - Sidebar trái thành drawer trượt từ mép trái với nền mờ; thanh trên cùng có nút
    mở menu. Chọn mode / hội thoại / kết quả tìm kiếm / mục lục analytics tự đóng drawer.
  - Cửa sổ Inspect mở **fullscreen** trên mobile và **popup trong vùng chat** trên desktop;
    bảng chứng cứ của Explorer vẫn mở overlay toàn màn hình.
  - Dashboard analytics chuyển lưới 2 cột, bảng cuộn ngang trong khung; explorer giữ
    toolbar và bộ lọc tự xuống dòng, canvas co giãn theo vùng còn lại.

## Kiểm thử

- Test dùng Vitest + React Testing Library + MSW.
- Fixture phân tích được cắt từ kết quả thật Phase 6 bằng:

  ```bash
  node scripts/capture-fixtures.mjs
  ```

- Sinh type từ hợp đồng API:

  ```bash
  npm run gen:api
  ```

- Biên bản nghiệm thu live: `docs/ACCEPTANCE.md`.

## Ghi chú dữ liệu

- `answer.status` quyết định thành công, không phải HTTP 200.
- `has_more` nghĩa là kết quả bị giới hạn; không có offset pagination.
- `accepted_rule_unreviewed` là chưa thẩm định độc lập.
- PageRank là tầm quan trọng cấu trúc, không phải sức mạnh kinh tế.
- Small-world chỉ áp dụng cho thành phần liên thông lớn nhất (LCC).
