# Biên bản nghiệm thu live — Frontend

Tài liệu ghi lại kết quả kiểm thử live frontend với API thật. Điền vào trước khi mở PR.

## Môi trường kiểm thử

- Ngày:
- Commit backend (baseline):
- Commit frontend:
- Backend base URL:
- Trình duyệt:
- Ghi chú runtime (Neo4j/Ollama):

## Checklist nghiệm thu

| Ca kiểm thử | Tiêu chí đạt | Kết quả (pass/fail) | Ghi chú / screenshot |
| --- | --- | --- | --- |
| Health / analytics | `ready`; 2.662 node, 2.754 cạnh; node metrics 2.662; cùng snapshot | | |
| Chat trực tiếp | “Ai sáng lập BHD?” hiển thị câu trả lời, node/cạnh, citation; baseline 2 citations | | |
| Multi-hop | Alain Kittler và The Society Management qua Elite Model Management; highlight đúng, giữ chiều cạnh | | |
| Ngữ cảnh / reset | Hỏi VinFast rồi “Có bao nhiêu công ty mẹ của công ty đó?” trả count 1; phiên mới/reset không kế thừa VinFast | | |
| Search / explorer | VinFast đúng `wp:en:58580928`; default 15 node, 18 cạnh; lọc `CEO_OF` 8 cạnh; `limit=3` báo `has_more` | | |
| Evidence | Cạnh FOUNDED `edge:8500de399ecbc47acdb83762`; baseline 2 chứng cứ chọn; `limit=1` đúng giới hạn | | |
| Lỗi / UX | Request sai → 422; ID không tồn tại → 404; backend offline có trạng thái lỗi và retry | | |
| Build / test | `npm ci`, lint/typecheck/test/build thành công; không sửa backend | | |

## Lệnh chạy

```bash
cd frontend
npm ci
npm run lint
npm run typecheck
npm test
npm run build
```

## Hạn chế còn tồn tại

<!-- Ghi các giới hạn đã biết (ví dụ: SLM đôi khi chạy chậm, citation phụ thuộc dữ liệu
snapshot, ...). -->
