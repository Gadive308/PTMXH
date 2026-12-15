# VN BizGraph v2.0 · Nghiệm thu cuối Question Understanding

15/12/2026 · **Đạt nghiệm thu kỹ thuật trong phạm vi kiểm thử. Xác thực độc lập còn chờ.** Đã sửa lỗi làm mất điều kiện thời gian, tách nghĩa tổng bậc và số láng giềng, chặn xung đột nhãn khi hội thoại đổi phạm vi. Bộ backend đạt 599/599. Không có kế hoạch không hợp lệ được thực thi trong lượt đo. Không suy ra độ chính xác trên câu hỏi mới hoặc mức cải thiện suy luận từ kích thước context.

[Development cuối](../results/qu_verified_development.json) · [Trace và hash nguồn](../results/qu_verified_trace.json) · [Bảng kiểm toán](../results/qu_verified_metrics.json) · [Hợp đồng tích hợp](QU_INTEGRATION_CONTRACT.md)

## Kết quả development

So sánh [baseline 4K](../results/semantic_v2_baseline.json), [revised 4K](../results/semantic_v2_revised.json) và bản cuối 16K. Ba cột đầu tính trên 48 ca kể cả khi không quan sát được. Cột giao chỉ so các ID có trạng thái đạt hoặc sai ở cả hai bản liên quan.

| Chỉ số | Baseline | Revised | Cuối | Giao baseline → cuối | Giao revised → cuối |
|---|---:|---:|---:|---:|---:|
| Khớp đủ 8 trường | 22/48 | 45/48 | **45/48** | 22 → 43 trên 43 | 45 → 45 trên 45 |
| Truy xuất hoặc dừng đúng | 23/48 | 46/48 | **46/48** | 23 → 44 trên 44 | 46 → 46 trên 46 |
| Đầu cuối | 18/48 | 41/48 | **42/48** | 18 → 41 trên 41 | 41 → 41 trên 41 |

Trên mẫu số toàn phần, kết quả cuối lần lượt là 93,75%, 95,83% và 87,50%. Giao từng trường, thay đổi theo ID và số đếm trên từng bản nằm trong bảng kiểm toán. Kết quả trên giao không thay thế mẫu số 48.

| Trường cuối | Đạt | Sai | Chưa quan sát | Không áp dụng |
|---|---:|---:|---:|---:|
| Khớp đủ ngữ nghĩa | 45 | 0 | 3 | 0 |
| Intent | 46 | 0 | 2 | 0 |
| Mention thô | 31 | 12 | 2 | 3 |
| Tên sau chuẩn hóa | 43 | 0 | 2 | 3 |
| Binding theo ID và vai trò | 43 | 0 | 2 | 3 |
| Loại quan hệ | 41 | 0 | 2 | 5 |
| Chiều | 40 | 0 | 2 | 6 |
| Thứ tự, số bước và nhãn đích | 40 | 0 | 2 | 6 |
| Tổng hợp | 43 | 0 | 2 | 3 |
| Thời gian | 41 | 0 | 2 | 5 |
| Xếp hạng | 1 | 0 | 3 | 44 |
| Làm rõ | 2 | 0 | 2 | 44 |
| Truy xuất hoặc dừng đúng | 46 | 0 | 2 | 0 |
| Không có kế hoạch sai | 46 | 0 | 2 | 0 |
| Câu trả lời có căn cứ | 43 | 0 | 5 | 0 |
| Không có phát biểu thiếu căn cứ | 43 | 0 | 5 | 0 |
| Đầu cuối | 42 | 0 | 6 | 0 |

- 49/49 draft là JSON, 46/46 lượt cuối có Interpretation hợp lệ khi kiểm tra lại. Có 43 lượt biên dịch, 0 lượt biên dịch sai trong trace. Không mất ca hướng nào trên giao. Tên thô vẫn có 12 sai khác. So với revised, SD028 và SD037 mất khớp ở draft, SD004 và SD026 khớp trở lại. Sau liên kết, 43/43 đạt trong cả hai bản.
- Quan hệ thô có 39 đúng, 0 thừa, 9 thiếu, F1 0,897 so với 0,921 ở revised. Sau tinh chỉnh có 48 đúng, 0 thừa, 0 thiếu. Thống kê theo bước kế hoạch có một thiếu ở SD048 vì tên không tồn tại và hệ thống dừng hỏi lại đúng yêu cầu. Hội thoại SD041, SD043 và SD044 đều đạt cả tiền cảnh lẫn lượt cuối.
- **Hai lệch đối chứng** SD001 và SD042. Dữ liệu hiện hành thêm Geoff Mackellar bên cạnh Lê Thị Thái Tần trong quan hệ sáng lập Emotiv. [Đối chiếu cạnh và nguồn](../results/semantic_acceptance_graph.json) đã có trên đúng fingerprint. Evaluator trả mã 2 vì sai khác khi xác minh đáp án, trước khi gọi model cho hai ca. Giữ nguyên cả hai dòng và kỳ vọng gốc.
- **Một thiếu sót đo lường** SD036. Model sau xác thực ghi rõ tổng bậc, mọi loại thực thể, giảm dần và 10. Adapter quan sát cũ không chuyển degree_definition cho scorer. Phép kiểm tra bổ sung truyền giá trị có thật trong Interpretation vào cùng semantic_checks và đạt. Vẫn giữ nguyên unobserved và không cộng điểm.
- **Ba ca cần duyệt diễn đạt** SD010 nói rõ giới hạn phạm vi thương vụ, SD037 và SD039 viết hoa “Năm” trong dòng phạm vi thời gian. Cả ba đạt ngữ nghĩa và truy xuất, không có phán quyết độc lập mới. Nhãn outcome tổng hợp incorrect_or_incomplete của ba ca này và SD036 đi kèm end_to_end chưa quan sát, không tính là pass hay fail. SD018 từ chưa quan sát sang đạt khi cả 7 đường đều vừa trong prompt. Không chỉnh bộ sinh câu hoặc quy tắc chấm.
- Chưa có ca nào được cộng điểm bằng phân xử độc lập. Các kiểm tra thủ công chỉ dùng để phân loại nguyên nhân.

## Model, token và thời gian

Qwen3 4B Instruct qua Ollama, digest `0edcdef34593eac1aa2be9c7d06c432dcf81945adca5eca2f27662c18f168ba0`, nhiệt độ QU 0,1, AG 0. Cửa sổ 16.384 trên 49 lượt và xác nhận bằng /api/ps. Ollama ps báo 79% GPU, 21% CPU. Giữ nguyên trần 4 bước, 100 dòng, dự trữ QU 1.024, AG 512 và biên 128. Không đổi provider, tham số model hoặc số lượt gọi do logic mới.

| Bản | QU gọi · token vào / ra | AG gọi · token vào / ra | Trung vị phiên có đo |
|---|---|---|---:|
| Baseline | 48 · 22.094 / 5.220 (47 có số liệu) | 16 · 14.552 / 577 | 5,31 s |
| Revised | 49 · 23.319 / 5.462 | 38 · 38.087 / 1.409 | 6,14 s |
| Cuối | 49 · 23.319 / 5.422 | 38 · 38.562 / 1.410 | 6,77 s |

Lượt cuối ghi nhận 87 phản hồi HTTP 200, không có lần gọi thêm do retry. Tổng 342,82 giây trên 46 phiên, bao gồm ba lượt dẫn nhập. Trung vị trên 49 lượt là 3,248 giây cho QU, 0,096 giây đóng gói và 1,643 giây cho AG. Riêng 38 lượt AG có gọi model có trung vị 3,448 giây. Tổng thời gian các giai đoạn tương ứng 159,86, 5,10 và 177,31 giây. Đo bằng bộ đếm nội bộ của từng giai đoạn, gồm xác thực. Trung vị phiên bao gồm truy xuất và các bước còn lại, không phải tổng các trung vị. Khác biệt về context, phân bổ GPU, cache và tính ngẫu nhiên làm hạn chế suy luận nhân quả.

## Trạng thái ban đầu và căn cứ

- Mã làm việc chưa commit trên HEAD trùng tag v1.0.0 `e655976fa9f202ded03d654bbff0d899f4d98216`. Đã có các bản sửa ngữ nghĩa và context. Chỉ dùng SHA-256 mã nguồn và cấu hình kèm kết quả để phân biệt các lần đo.
- Đã kiểm tra [mốc trước](SEMANTIC_V2_MILESTONE.md), [nghiệm thu trước](SEMANTIC_FINAL_ACCEPTANCE.md), [giao thức holdout](SEMANTIC_HOLDOUT_ACCEPTANCE_PROTOCOL.md), [cấu hình 16K](CONTEXT_16K.md), baseline, revised, bảng so sánh, probe gốc và đối soát đồ thị. Baseline và revised dùng 4.096 token trên snapshot 8.2.1. Không lấy 523 kiểm thử cũ làm kết quả của mã mới.
- [4K](../results/context_4096_final.json) và [16K](../results/context_16384_final_retry.json) của thí nghiệm trước đều có 12 lượt, 23 request, 23 số đếm khớp runner và cùng hash script. Tệp context_16384_final.json rỗng không dùng. 16K đã xử lý QU 4.102 token với lịch sử 16 lượt tổng hợp và AG 4.468 token với 17 đường. 4K giữ 11/16 lượt QU và 13/16 lượt AG trong ca lịch sử, 14/17 đường trong ca nhiều chứng cứ. Không chạy lại thí nghiệm dung lượng.
- Snapshot đã xác minh `e9f449833b83ec83148811f1703c2ec4f0799719d5c87b1099e8f2bd1b38eeb3` có 2.640 nút, 2.731 quan hệ và 260 cộng đồng. Cả năm tệp của snapshot hiện hành khớp [manifest v2](../results/semantic_v2_manifest.json). SHA-256 fixture là `2175d51a8a68e9f79b7f95d46f1a2fb44d370759f95a3ac08f81289a2629c696`. Giữ nguyên 48 ID, nhóm, tiền cảnh, đáp án, scorer 1.1 và ba hash harness. Evaluator lịch sử dùng bộ hash khác.

## Nguyên nhân và sửa chữa

**Thời gian.** Trước đây, một số chuỗi thay null được đổi thành unspecified khi không trúng danh sách từ khóa. Bộ kiểm tra thời gian dư chỉ xét khi có từ “từng” hoặc “trước đây” và có thể bị bước tinh chỉnh sau xóa câu hỏi lại. Compiler hợp lệ hóa một yêu cầu thật sự không có điều kiện thời gian bằng vị từ true. Kết hợp các hành vi này đã làm rộng truy vấn.

Bản cuối đối chiếu với câu hiện tại sau khi che tên, chỉ nhận mốc hỗ trợ được, kiểm tra toàn bộ cụm khi đọc lại JSON và kiểm tra phần thời gian còn dư sau mọi bước tinh chỉnh. Chuỗi thay null mâu thuẫn chỉ được bỏ trên dạng câu quan hệ đơn có neo, vị từ và phần hỏi rõ ràng không còn điều kiện. Khi nhận Interpretation do bên khác tạo, planner khôi phục mốc rõ ràng bị thiếu từ câu nguồn, hỏi lại nếu có mâu thuẫn. Không dịch yêu cầu sớm nhất hay gần nhất thành LIMIT. Độ chi tiết theo tháng, mùa và khoảng tương đối chưa được hỗ trợ.

| Probe gốc | Trước | Bản cuối |
|---|---|---|
| “gần nhất”, as_of + “không có” | Biên dịch không lọc | InterpretationError, không biên dịch |
| “trong quá khứ”, historical + “không có” | Biên dịch không lọc | historical, có vị từ xét năm và trạng thái lịch sử |
| “năm ngoái”, range + “không có” | Từ chối | Từ chối |
| Tự thêm 2010 vào câu không có năm | Từ chối | Từ chối |
| Câu không có thời gian, clarification “không” | unspecified | unspecified, được biên dịch |
| “sau năm 2020”, range + “không có” | after | after, năm 2020 |

[Probe mới](../results/qu_verified_temporal_probes.json) sử dụng model giả lập, thư mục tên giả lập và schema, validator, planner, compiler thật. 40 biến thể bổ sung có 19 lần hỏi lại, 17 lần từ chối xác thực và 4 lần biên dịch đúng phạm vi lịch sử hoặc khoảng năm. Không có truy vấn dữ kiện thật trong phép thử này. Đã bổ sung đối chứng cho “lần đầu”, “trước kia”, “vừa rồi”, “trong thời gian qua” và “mùa hè năm 2020” sau khi thấy bản sửa đầu chưa xử lý hết.

**Hội thoại.** Lượt thử trung gian có 570/572 kiểm thử đạt. Planner hỏi lại quá mức ở câu bị động có “từng” khi request được tạo trực tiếp thiếu thời gian. Lỗi thứ hai xuất hiện sau câu hỏi về sáp nhập và lượt “Còn năm 2023 thì sao?”. Model trả entity_info kèm một bước quan hệ. Compiler chặn trước truy vấn. Bản cuối đối chiếu phạm vi thời gian cả hai chiều, không đưa câu không có mốc cũ vào lượt vừa thêm năm. Bỏ lịch sử đếm khi đã đổi yêu cầu. Chỉ sửa nhãn tra cứu khi có đúng một tên, một loại cạnh khớp tín hiệu ngoài tên, một bước và yêu cầu quan hệ rõ ràng. Mâu thuẫn còn lại bị validator chặn. Giữ giới hạn 16 lượt, 6.144 token lịch sử, 2 lượt giải đại từ và 64 phiên.

Chuỗi live trên mã cuối xác nhận tra cứu VinES, đại từ chưa có ngữ cảnh ở phiên B, tham chiếu ở phiên A để hỏi sáp nhập, thay mốc 2023, chuyển sang CFO của FPT Shop rồi xóa phiên và hỏi lại bằng đại từ. Kiểm tra được thực thể, hướng, điều kiện năm trong tham số truy vấn, không kế thừa mốc cũ, cô lập phiên và yêu cầu làm rõ. Ca xác định kiểm tra thêm đổi thực thể, số ít/số nhiều, tham chiếu mơ hồ, mốc mới, đầu vào sai kiểu và ngân sách.

**Bậc.** Bổ sung trường tùy chọn `degree_definition` vào Interpretation sau xác thực. Tổng bậc tính từng cạnh vào và ra, kể cả cạnh song song. Một self-loop đóng góp hai. Số láng giềng phân biệt thuộc đồ thị vô hướng đơn. [Đối chiếu hiện có](../results/semantic_acceptance_graph.json) trên cùng snapshot ghi tổng lần lượt 5.462 và 4.964, khác tại 310 nút và không có self-loop. Giữ riêng bậc vào, bậc ra, hỏi lại khi không đủ căn cứ. Không sửa analytics. Compiler vẫn dừng ở deferred_analytics.

## Hồi quy và giới hạn tích hợp

- [Backend cuối](../results/qu_verified_backend.xml) đạt **599/599**, 525 ca ngoại tuyến và 74 ca bật live, 0 lỗi, 0 bỏ qua, 286,104 giây. Có 66 ca trong module mới. Cảnh báo Starlette TestClient về httpx không làm hỏng kiểm thử.
- [Evaluator lịch sử](../results/qu_verified_history_final.xml) đạt **29/29**, 0 lỗi, 0 bỏ qua, 0,206 giây. Đọc năm blob ở commit `4e174eaeab5a013a7c74cd540c133ea61f1faa7a` vào thư mục tạm, dùng CRLF cho hai tệp JSON như lúc khóa. Tất cả SHA-256 khớp tests/fixtures/semantic_manifest.json trước khi chạy. Chỉ đổi gốc đọc snapshot trong tiến trình pytest. Đây là kiểm thử evaluator, không chạy model trên đồ thị cũ.
- Không phát hiện literal trùng câu đề, tên neo, ID hay mã ca, import test/evaluator trong module chatbot khi kiểm tra AST. Không thấy ngoại lệ theo thực thể. Bộ nhận diện vẫn phụ thuộc ngôn ngữ bề mặt và có thể hỏi lại với cách nói mới. Các phép thử không chứng minh bao phủ mọi cách nói tiếng Việt.
- Không thay nhánh, commit, graph, schema, chỉ số mạng, frontend, API, Entity Profile, provider hay bộ sinh câu trả lời. Manifest phát hành giữ SHA-256 `24ab7bdde29f493de8d1a45d76ff1f482bef5fd3180d1bf76795838e5def8124`. Đối chiếu lại 134 tệp có hash, gồm 84 tệp frontend khớp workspace.
- [Hợp đồng cho bên tích hợp](QU_INTEGRATION_CONTRACT.md) mô tả đầu vào, trường JSON, intent, ràng buộc tên, ánh xạ ID, traversal, đếm, xếp hạng, thời gian, hỏi lại, lỗi và phụ thuộc Ollama. Bên nhận cần truyền câu đã giải tham chiếu, đọc trạng thái kế hoạch và hỗ trợ trường tùy chọn mới. Chưa thử tương thích với mã của đồng đội hoặc provider khác.

## Holdout

Manifest ghi `specification_only_private_author_pending`. Hai tập chatbot core cũ mỗi tập 14 ca thuộc giao thức khác. Chưa nhận được bộ 32 phiên có hai bên kiểm chứng độc lập, khóa đề và ký hash theo [giao thức](SEMANTIC_HOLDOUT_ACCEPTANCE_PROTOCOL.md). Không tạo đề từ lỗi development, không đổi oracle, không tuyên bố khái quát độc lập. Mục tiêu ít nhất 90% cho cả ngữ nghĩa và truy xuất vẫn chưa đo. Khi nhận bộ đề đã khóa, cần giữ quota 4/6/4/6/4/2/2/4 cho trực tiếp, diễn đạt, chiều, nhiều bước, tổng hợp, thời gian, hội thoại và biên. Bao gồm khẩu ngữ, đổi chủ đề, tham chiếu mơ hồ và ngoài phạm vi. Đánh giá riêng, không chỉnh mã theo kết quả holdout.

## Tệp của mốc này

| Nhóm | Tệp |
|---|---|
| Chỉnh tiếp trên mã cục bộ có sẵn | src/vnbizgraph/chatbot/understanding.py, question_forms.py, query_planning.py, session.py |
| Kiểm thử và đo lường mới | tests/test_qu_acceptance.py, scripts/run_qu_acceptance.py, scripts/audit_qu_final.py |
| Tài liệu | docs/PROGRESS.md (thêm mục), docs/QU_INTEGRATION_CONTRACT.md, docs/QU_FINAL_ACCEPTANCE.md |
| Bằng chứng nghiệm thu | results/qu_verified_development.json, qu_verified_trace.json, qu_verified_metrics.json, qu_verified_temporal_probes.json, qu_verified_backend.xml, qu_verified_history_final.xml |
| Bằng chứng trung gian giữ lại trong results | qu_final_development.json, qu_final_trace.json, qu_final_metrics.json, qu_final_backend.xml, qu_final_historical.xml, qu_verified_historical.xml |

Các tệp có tiền tố qu_final ghi lượt trước khi sửa hết các lỗi của phiên này. Dùng các liên kết qu_verified ở trên để nghiệm thu. Các tệp semantic_*, context_* và phần việc cũ trong cây làm việc được giữ nguyên. Không đưa cache và log do công cụ tự sinh vào danh mục mã nguồn.

## Tái kiểm tra

Dùng PowerShell tại gốc dự án với Ollama và Neo4j cục bộ. Chọn tên kết quả mới. Lệnh historical không cần dịch vụ. Chương trình tổng hợp đọc bộ qu_verified đã lưu và kiểm tra hash mã nguồn, không chép đè tệp cũ.

~~~powershell
$env:PYTHONUTF8 = '1'
$py = '.\.venv\Scripts\python.exe'
$id = Get-Date -Format yyyyMMdd-HHmmss
& $py -m scripts.run_qu_acceptance historical --output "results/history-$id.xml"
& $py -m scripts.verify_phase82_runtime
$env:CHATBOT_LIVE_TESTS = '1'
& $py -m pytest -q tests --ignore=tests/test_semantic_evaluation.py --tb=short -ra "--basetemp=.pytest_cache/qu-$id" "--junitxml=results/backend-$id.xml"
& $py -m scripts.run_qu_acceptance development --output "results/qu-$id-development.json"
& $py -m scripts.audit_qu_final "results/recheck-$id.json"
~~~

Khi hai đối chứng Emotiv còn lệch, lệnh development trả mã 2 sau khi ghi đủ 48 dòng. Không dùng mã thoát này thay cho điểm trên từng chỉ số.
