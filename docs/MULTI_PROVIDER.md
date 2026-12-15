# VN BizGraph 9.6 · Cấu hình và xác minh provider

## Chạy local

Mặc định trong [.env.example](../.env.example) dùng Ollama loopback, `qwen3:4b-instruct`, context 16384, QU 1024, AG 512, phụ 1024, biên 128, memory 6144 và 16 lượt. Hỗ trợ cấu hình 4096. Giữ chế độ học thuật và ngưỡng 9 tỷ. `Run.ps1` kiểm tra Neo4j và Ollama cục bộ. Khi thay provider, dừng backend do launcher quản lý bằng `Stop.ps1` trước khi khởi động lại. Đổi cấu hình làm mất phiên trong RAM.

## Chuẩn bị cấu hình remote

Chỉ thực hiện thử nghiệm thật sau khi chủ dự án cho phép. Dùng tệp cấu hình riêng ngoài repository với quyền đọc giới hạn. Giữ nguyên cấu hình local. `VNBIZGRAPH_CONFIG_FILE` trỏ tới tệp UTF-8 dạng dotenv, thay thế tệp mặc định. Không nạp tự động tệp văn bản bất kỳ, không thực thi lệnh hoặc nội suy biến trong tệp. Nếu nguồn OpenCode có định dạng khác, cần đối chiếu và ánh xạ các trường khi được cấp quyền. Không giả định cấu trúc của nguồn đó.

```dotenv
MODEL_PROVIDER=openai-compatible
MODEL_NAME=<exact-model-id>
OPENAI_BASE_URL=<verified-api-root>
OPENAI_API_KEY=<secret>
OPENAI_CAPABILITY_PROFILE=<absolute-path-to-reviewed-profile.json>
ENFORCE_PARAMETER_LIMIT=false
MAX_MODEL_PARAMETERS=9000000000
MODEL_CONTEXT_LENGTH=16384
UNDERSTANDING_OUTPUT_RESERVE=1024
ANSWER_OUTPUT_RESERVE=512
AUXILIARY_OUTPUT_RESERVE=1024
CONTEXT_SAFETY_MARGIN=128
MEMORY_BUDGET_TOKENS=6144
SESSION_HISTORY_TURNS=16
MODEL_TEMPERATURE=0.1
MODEL_TIMEOUT_SECONDS=120
MODEL_HEALTH_TIMEOUT_SECONDS=3
MODEL_MAX_RETRIES=1
```

Chỉ lưu giá trị thật ở nguồn secret được bảo vệ. Không dán khóa vào dòng lệnh, URL, log, tài liệu, fixture hay artifact. Tên provider còn nhận `openai`, `openai_compatible`, `openai_compat`, `compatible`. Alias `MODEL_BASE_URL` và `MODEL_API_KEY` được chuẩn hóa riêng trong mỗi nguồn. Hai tên cùng nguồn mâu thuẫn sẽ bị từ chối. Biến tiến trình thắng tệp, tệp thắng mặc định. Kiểm tra xung đột cấu hình kế thừa trước khi chạy. `VNBIZGRAPH_IGNORE_DOTENV=1` bỏ qua tệp mặc định khi không chọn tệp riêng.

Root phải chứa cả version path nếu cần. Client chỉ nối `/models` và `/chat/completions`. Yêu cầu HTTPS ngoài loopback. Không chấp nhận userinfo, query, fragment hoặc chuyển hướng. Không dùng proxy hay netrc từ môi trường cho remote. Chỉ hỗ trợ Bearer, hoặc không xác thực khi profile khai báo rõ cho loopback. Nếu endpoint không cung cấp danh sách model, chưa tương thích với adapter này.

## Hồ sơ năng lực

`OPENAI_CAPABILITY_PROFILE` trỏ đến JSON do người vận hành kiểm chứng và quản lý quyền sửa. Đường dẫn tương đối tính từ gốc dự án. Mỗi hồ sơ gắn với đúng API root không có dấu / cuối và đúng model ID. Tệp không chứa khóa. Cấu trúc minh họa bên dưới cố ý dùng chỗ trống, cần thay bằng dữ liệu có bằng chứng. Không dùng giá trị giả để vượt kiểm tra.

```json
{
  "base_url": "<verified-api-root>",
  "model_id": "<exact-model-id>",
  "verification_reference": "<reference-to-reviewed-deployment-and-token-tests>",
  "advertised_context": null,
  "verified_context": null,
  "max_output": null,
  "total_parameters": null,
  "trust_total_metadata": false,
  "auth": "bearer",
  "structured_mode": "json_schema",
  "output_parameter": "max_tokens",
  "temperature_supported": true,
  "reasoning": false,
  "tokens_per_byte": null,
  "framing_tokens": null
}
```

- Thay các giá trị `null` bằng số nguyên dương đã xác minh, ngoại trừ `total_parameters` có thể để trống. Kiểm chứng lại khi alias, phiên bản, tài khoản hoặc giới hạn thay đổi. Hồ sơ là xác nhận của người vận hành. Health không tự đo dung lượng máy chủ.
- `advertised_context` là mức model công bố. `verified_context` là giới hạn tổng input và output đã kiểm tra trên đúng endpoint. `max_output` là trần sinh riêng. Chỉ đặt `MODEL_CONTEXT_LENGTH=131072` khi cả hai trần context và ngân sách endpoint đã được xác minh ở mức đó. Nếu thấp hơn, cấu hình bị từ chối. Không tự hạ hoặc chuyển provider.
- `total_parameters` ghi tổng tham số đã kiểm chứng, kể cả với MoE. Chỉ bật `trust_total_metadata` nếu các trường parameter_count của endpoint được xác nhận biểu thị tổng. Metadata có kiểu sai, không dương hoặc mâu thuẫn đều bị chặn. Tên model và tham số kích hoạt không phải bằng chứng.
- Khi bật enforcement, chỉ dùng tổng đã xác minh và không vượt `MAX_MODEL_PARAMETERS`. Tắt enforcement cho phép số lớn hoặc chưa biết. `academic_compliant` độc lập với ngưỡng cấu hình, trả true nếu tổng đã xác minh không vượt 9 tỷ, false nếu vượt, null nếu chưa rõ.
- `structured_mode` chọn `json_schema` strict hoặc `json_object` có schema trong chỉ dẫn. Chế độ thứ hai chỉ dùng khi đã kiểm thử riêng. Cả hai vẫn bắt buộc Pydantic strict, validator ngữ nghĩa và enum AG. Không tự hạ chế độ. Chọn `max_tokens` hoặc `max_completion_tokens` theo endpoint. Tắt `temperature_supported` nếu tham số không được phép. Bật `reasoning` chỉ khi có final content tách riêng và tổng completion đã gồm reasoning.
- `tokens_per_byte` và `framing_tokens` là cận trên đã kiểm chứng cho số token mỗi byte của JSON gửi đi và phần template ẩn. Không xác lập được cận an toàn thì chưa bật provider. Đếm cả schema, định dạng, system, user, lịch sử và chứng cứ. Đây là ước lượng, tách khỏi usage thực. Tokenizer native chỉ được dùng trên Ollama có binding hợp lệ.

## Ngân sách và điều kiện nhận phản hồi

`UNDERSTANDING_INPUT_BUDGET`, `ANSWER_INPUT_BUDGET`, `AUXILIARY_INPUT_BUDGET` là trần input tùy chọn. Để trống nếu dùng hết phần khả dụng. Mỗi lượt giới hạn tổng bằng giá trị nhỏ hơn giữa context đã xác minh và trần request. Trừ output dự trữ và biên, sau đó áp trần riêng từng bước. Thu gọn theo lượt và đường hoàn chỉnh, ưu tiên chứng cứ. Kiểm tra lại schema enum AG cuối cùng trước khi gửi. Nếu không vừa, dùng kết xuất xác định. Không tăng giới hạn truy vấn hoặc số nguồn khi tăng context.

Chỉ nhận một choice hoàn tất bằng `stop`, có final content và usage hợp lệ. Phản hồi thiếu usage, bị cắt, từ chối hoặc sai schema làm QU dừng an toàn hoặc AG quay về kết xuất có dẫn nguồn. Không cộng lại reasoning hoặc cached tokens. `last_usage` và `usage_by_stage` lưu số đo gần nhất tại adapter, không lưu nội dung hay khóa. `logical_calls` đếm lượt sinh, `http_attempts` đếm cả kiểm tra metadata và retry của adapter, không tính tokenizer. Remote chỉ retry GET tạm thời. POST sinh tối đa một lần. Health dùng timeout riêng, không retry.

## Smoke test dành cho milestone được cấp phép

1. Xác nhận quyền gửi câu hỏi, lịch sử và trích đoạn chứng cứ ra ngoài. Xác minh model ID, endpoint, phương thức xác thực, schema, giới hạn và cận ước lượng bằng tài liệu cùng phép thử có giới hạn đã được duyệt. Chỉ tạo hồ sơ khi có căn cứ.
2. Trong PowerShell riêng, chọn cấu hình remote bên ngoài bằng `$env:VNBIZGRAPH_CONFIG_FILE = '<path-to-private-config>'`. Khởi động bằng `.\Run.ps1`. Không chạy benchmark trả phí.
3. Kiểm tra `Invoke-RestMethod http://127.0.0.1:8000/api/health`. Đối chiếu provider, model, trạng thái policy, context 16384 và năng lực. HTTP 503 hoặc thiếu model thì dừng. Trường cũ `ollama_model_available` chỉ nói về Ollama, luôn false ở remote.
4. Gửi một câu thử không nhạy cảm về một quan hệ đã biết. Kiểm tra QU, hướng, nguồn AG, trạng thái fallback, usage và số lần gửi. Không lấy kết quả fallback làm bằng chứng model đã sinh thành công. Dừng nếu có lỗi hay vượt ngân sách. Không ghi raw HTTP.
5. Dừng backend thử nghiệm, đóng PowerShell riêng và mở lại cấu hình local. Xác minh lại health. Thử 128K là bước riêng sau khi kiểm chứng dung lượng, không thêm dữ liệu đệm vào prompt sản phẩm.
