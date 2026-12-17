# Technical Architecture

## System Flow

Wikipedia text
-> Existing entity and relation extraction
-> Existing graph processing
-> Neo4j Knowledge Graph
-> Graph retrieval and network analytics
-> GraphRAG context
-> Small Language Model
-> Chatbot and interactive visualization

## Repository Boundaries

Preserve the existing data pipeline.

Preferred chatbot location:
src/vnbizgraph/chatbot/

Proposed module boundaries:
- config
- models
- database
- schema
- understanding
- entity_linking
- query_planning
- retrieval
- reasoning
- evidence
- answer_generation
- conversation
- service

Adapt to existing repository conventions.
Do not create unnecessary abstractions.

## Model Layer

Default provider: Ollama.
Default model: qwen3:4b-instruct.

Suggested default settings:
MODEL_CONTEXT_LENGTH=16384
UNDERSTANDING_OUTPUT_RESERVE=1024
ANSWER_OUTPUT_RESERVE=512
CONTEXT_SAFETY_MARGIN=128
MEMORY_BUDGET_TOKENS=6144
SESSION_HISTORY_TURNS=16
MODEL_TEMPERATURE=0.1
MODEL_TIMEOUT_SECONDS=120
MAX_HOPS=4
MAX_QUERY_RESULTS=100
QUERY_TIMEOUT_SECONDS=15

The SLM must have <= 9B parameters.

The SLM handles:
- Question understanding.
- Structured query planning.
- Evidence-grounded answer generation.

Neo4j handles:
- Graph retrieval.
- Relationship traversal.
- Graph queries.

NetworkX or existing analysis modules handle:
- Network metrics.
- PageRank.
- Community detection.
- Network cores.

Model-specific configuration must remain
outside business logic.

## Graph Schema

Reference: results/chatbot_schema.json.

Node labels:
- VNBusinessEntity
- Person
- Organization

Example relationship directions:
Person -[:FOUNDED]-> Organization
Subsidiary -[:SUBSIDIARY_OF]-> ParentOrganization

Use actual graph schema, not invented labels.

Important node properties:
id, name, aliases, pages_json.

Important relationship properties:
id, evidence_json, evidence_ids,
temporal_status, review_status.

Inspect actual evidence structure before implementing
source extraction.

## GraphRAG Request Flow

1. Receive question.
2. Interpret intent and entity mentions.
3. Resolve entity IDs.
4. Create a structured query plan.
5. Execute controlled read-only retrieval.
6. Retrieve relevant graph paths.
7. Collect evidence and temporal status.
8. Add network analytics when relevant.
9. Generate grounded answers.
10. Return answer, graph and sources.

Return insufficient-data responses when appropriate.

Never send the entire graph to the model.

## Database Safety

Neo4j currently has authentication disabled.

Use predefined parameterized queries.
Use bounded hops, timeouts and result limits.
Do not execute arbitrary LLM-generated Cypher.
READ routing alone is not a security boundary.

Prefer compiling validated structured plans
into controlled Cypher.

Do not expose the database or unauthenticated
development services to external networks.

## Network Analytics

Reuse existing analysis code when correct.

Document:
- Graph direction.
- Edge filtering.
- Weighting.
- Connected components.
- Algorithm parameters.
- Snapshot and random seed.

Do not overwrite the original graph during analysis.

Cache or export computed analytics.
Do not recompute the entire graph for each request.

## Application Layer

Preferred backend: FastAPI.
Initial frontend option: Streamlit.
Graph visualization: PyVis or suitable equivalent.

The frontend choice is provisional.
Prioritize usability, visual quality and rubric coverage.

Required interface components:
- Chat interface.
- Interactive graph explorer.
- Network analytics dashboard.
- Evidence and source display.

Graph responses include:
- Stable node IDs.
- Directed edges.
- Paths and hop counts.
- Available evidence references.
- Uncertainty and truncation indicators.

## Validation

Separate unit tests from live integration tests.

Use targeted tests during development.
Expand test coverage before final handover.

Use Context7 for unfamiliar or version-sensitive APIs.
Verify against installed dependencies.

Do not send private data or credentials to MCP servers.

## Phase 5.1 retrieval entry point

`GraphRAGOrchestrator(graph, settings).run(question)` returns a `GraphRAGResult`. The caller owns the open `GraphConnection`. Reuse one orchestrator for a frozen snapshot to amortize loading the schema and indexing names and aliases. Initialization requires a reachable database. Each question gets a new result and timing record.

| Stage | Implementation and boundary |
| --- | --- |
| Understanding | `QuestionUnderstanding` uses the configured `LanguageModel` adapter, or resolves a clarification locally. Its model input contains the question and relevant schema vocabulary. |
| Linking | `QueryPlanner.link_mentions` delegates full-name qualification and candidate selection to the existing `EntityLinker`. The result keeps the mention, candidates and resolved ID. |
| Planning | `QueryPlanner.plan_linked` takes these bindings and preserves explicit path bounds, direction, temporal constraints, count target and clarification reason. |
| Compilation | `ControlledCypher.execute_detailed` revalidates the plan and selects the existing parameterized read template. Rejected plans finish here. |
| Retrieval | The same call executes the validated statement once via `GraphConnection`, under the configured server timeout. It returns the bounded projection and diagnostic statement/parameters. The operator inspector renders its existing trace from this result. |

The top-level `status` mirrors the core retrieval status. An interpretation or other pre-execution stage failure carries a typed `error`. A database read failure carries `database_error`. The `latency_ms` mapping uses a monotonic clock and includes attempted stages only. Retrieval timing includes projection of returned records. One-time startup is outside these measurements.

Use `retrieval.paths` for confirmed ordered node and edge IDs. Each edge retains its stored source and target even when traversed backwards. Event year, temporal status, review status and evidence IDs travel with the edge. Candidate paths lacking temporal support keep their own complete projections in `uncertain_paths`, including when confirmed paths also exist. An empty existence check yields `unknown`.

Use `plan.count_target` to interpret a successful aggregation. Exact path counts require two distinct resolved endpoints, an explicit supported hop bound and the existing path budget. A budget overflow or indeterminate temporal count has no aggregation value. For displayed projections, `at_row_limit` signals that additional rows may exist. It cannot establish how many were omitted.

### Interfaces reserved for subsequent components

The protocols in `chatbot/contracts.py` define these handoffs. Phase 5.1 registers no implementations.

| Protocol | Input and output |
| --- | --- |
| EvidenceManager | Bounded retrieval and selection limit → evidence items with evidence ID, relationship ID, source and excerpt |
| TemporalEvidenceEvaluator | Temporal constraint, evidence item and edge → supported, excluded or uncertain assessment |
| ContextBudgetManager | Result, selected evidence, assessments and token budget → answer context with token count, allowed citations and truncation flag |
| AnswerGenerator | Budgeted answer context → answer text and cited evidence IDs |
| SessionMemory | Session ID and bounded history request → structured turns with entity IDs, relationship IDs and temporal context |
| ConversationalContextResolver | Interpretation and prior turns → interpreted request for subsequent linking |
| GraphSerializer | Structured result → directed graph projection with confirmed and uncertain paths and row-limit indicator |

Retrieval makes no model call with returned graph rows, full evidence records or audit diagnostics. See [the context audit](CONTEXT_16K.md) for runtime configuration and measurements.

## Phase 5.2 evidence and time

After graph retrieval, `GraphRAGOrchestrator.run` attaches an `EvidenceBundle` at `result.evidence`. `GraphEvidenceManager.select` implements the original selected-record interface. Its `bundle` method adds a citation catalogue, anomalies and per-path coverage. `ObservationTime` implements the temporal evaluator interface. These stages use local data and deterministic rules. Neither calls the language model.

### Evidence storage and lookup

The importer embeds processed Wikipedia observations in each relationship's `evidence_json`. The relationship has a stable ID, stored source and target IDs, type, review status and an `evidence_ids` list. A processed evidence record carries its own ID, language, page ID, title, article URL, revision ID and URL, collection time, extraction method, locator, raw excerpt, visible text and observation attributes. The evidence record obtains its edge association from the processed edge and the corresponding graph relationship. It has no separate endpoint fields.

The manager issues one predefined, parameterized Neo4j read for a batch of stored source-node/relationship IDs and checks the returned type and both endpoints. It joins embedded records to requested IDs on each edge and checks source and revision fields, URL host/language agreement and revision URL/ID agreement. Missing IDs, malformed records, contradictory bindings, extra records and incomplete provenance carry separate diagnostics. Repeated identical occurrences carry counts. Different payloads sharing one ID are quarantined. Review status travels verbatim from the edge. In this snapshot `accepted_rule_unreviewed` denotes automatic rule acceptance. The integrity checks assess correspondence with stored source material. Independent manual factual review is a separate task.

The evidence query reuses the Neo4j read timeout. Each question admits up to 32 edges, 64 references and 131072 embedded JSON characters per admitted edge, and 12 full selected records. Oversized edges retain a limit diagnostic. The association table lists unresolved IDs within the inspection cap and counts further references available in the original graph result. No request scans the JSONL corpus. The inspector exposes the complete structured bundle for local inspection. A later context manager must budget any text sent to Qwen.

Observation IDs incorporate the original source, relationship type and target. If the same available observation is bound to distinct relationships in the inspected batch, both bindings are marked inconsistent. Their provenance remains in the catalogue and the observation is withheld from all affected paths. The check is local to the bounded retrieval.

### Selection and traceability

1. Prioritize complete paths for presentation, then graph-confirmed paths, shorter paths and stable edge-ID sequences. For each round, take at most one additional source per edge. This covers successive hops before spending the remaining budget on additional articles.
2. Within an edge, sort lexicographically by temporal suitability (supported, uncertain, excluded), fewer missing provenance fields, more distinct normalized words shared with the question, then presence of a locator. Break ties by ascending original evidence ID. Review status is recorded at edge level and cannot distinguish observations of that edge. The scores are ordering signals.
3. Exact duplicates share provenance, original text, visible text and attributes. Retain one representative. Group other revisions or passages of the same language/page ID as potentially redundant for presentation. Use the article URL as fallback and group unknown article identities conservatively. Catalogue every validated observation examined, with its original ID, edge, provenance, temporal assessment, score and selection disposition. A representative pointer and source locator allow excluded records to be revisited.

The bundle reports graph status separately from evidence availability. `empty` reflects an empty graph read. `not_applicable` covers requests without returned relationships, including exact aggregates. A graph success can have unavailable or partial evidence. Each returned path keeps ordered node and relationship IDs and its original graph uncertainty. Structural completeness, temporal support and coverage by the selected presentation records are separate fields.

### Temporal interpretation

| Input | Meaning and use |
| --- | --- |
| `attributes.event_year` | Observation-specific event occurrence year. A disagreement with the stored event year raises an issue. |
| `attributes.term_text` | A parsed closed term supports overlap at calendar-year resolution. An open “present” term establishes its stated start. Later years need further evidence. |
| `attributes.temporal_status` | An explicit historical marker supports a historical question. Current-as-reported and archived-revision markers alone leave present validity uncertain. |
| `attributes.as_of_revision_timestamp` | Timestamp of an archived Wikipedia revision when supplied by the extractor. An ordinary record can lack this field. |
| `retrieved_at` | Collection time. Retained as provenance. |
| Source publication time | No dedicated field in the inspected evidence schema. Left unknown. |
| `evaluated_at` | UTC time captured once per bundle. Supplies the comparison year for historical occurrences. |

The supported constraints are unspecified, current, historical, as-of year, before, after, since, until and inclusive range. Before/after are strict. Since/until include the boundary year. An unspecified question imposes no time test. A dated event or term can support a year window. An excluded observation describes only that observation. Incidental years in text, collection time and revision dates cannot establish a tenure. No freshness threshold applies.

Divergent event years or different closed end years for the same term start make the path's temporal assessment uncertain. Distinct tenures can coexist. Any required hop with missing or invalid evidence prevents full path support. Evidence evaluation covers only the candidates returned by Phase 5.1 and leaves retrieval and aggregates intact. The snapshot provides no authoritative present-day validity intervals.

## Phase 5.3 context budget

`GraphRAGOrchestrator.run` returns the original retrieval and evidence bundle alongside `result.context`. `BoundedContextManager.prepare` can repack that same result with a smaller budget. Repacking performs no model call or database read.

### Envelope and accounting

The sendable contract is `AnswerContext.messages()`, one system message and one user message containing deterministic compact JSON. Both are plain text. The envelope has no tools or previous assistant messages. Optional caller-supplied instructions extend the system message. Optional conversation context is a single quoted data field inside the user message, selected after evidence.

The local Ollama adapter used by question understanding sends `/api/generate`, with structured output and relevant schema vocabulary. The prepared answer envelope uses the two-message `/api/chat` format. Any later consumer must use those exact messages, the same model/template, `num_ctx=MODEL_CONTEXT_LENGTH` and `num_predict` no greater than the recorded reservation. Appending instructions, tools or messages requires repacking.

On the installed model, `/api/show` reports GPT-2-style byte BPE, the Qwen2 pre-tokenizer, no added BOS, and Qwen role markers. The fallback estimator charges one token per UTF-8 byte of both message contents and the complete literal no-tools role framing, plus one sequence-start allowance. JSON escaping, whitespace and the assistant prefix are included. Byte merges and single-token special markers usually make the observed count smaller. Diagnostics retain the byte estimate separately from any exact native count. Live diagnostic calls use the actual messages, a one-token output limit and Ollama's `prompt_eval_count`.

`effective_window = min(configured_context_window, per_request_cap)`, with an absent per-request cap ignored. The default answer output reservation is 512 tokens and the safety margin is 128, leaving 15744 for estimated input. Settings expose `answer_output_reserve`, `context_safety_margin` and `memory_budget_tokens`. Callers can supply `token_budget`, `reserved_output_tokens`, `system_instructions` and `memory` per request. The runtime context window is never increased by a request.

Every sendable context satisfies `charged_input + reserved_output + safety_margin <= effective_window`. The charge is the verified native token count when available, otherwise the conservative byte estimate. The original user question, full system instructions, retrieval state, applicable constraints and exact aggregate are mandatory. Mandatory overflow produces an empty, unsendable context. An obviously oversized question or system envelope is rejected before model inference. Large caller strings are measured in chunks. Caller-supplied text is indivisible. Session history uses the newest complete turns fitting both the memory cap (default 6144) and the remaining budget. Understanding reserves 1024 output tokens plus 128 safety tokens and measures the single-user template separately.

### Packing, completeness and diagnostics

- Entity lookups carry stable IDs, entire names and labels. Exact aggregates copy the successful database value and semantic unit from the plan. Resource-limited or uncertain counts supply no exact value. Empty, unsupported and clarification results preserve the core status and reason.
- For path retrieval, prefer confirmed paths, temporal support, fewer hops and stable relationship IDs. Admit a whole path, its nodes and directed edges, and one eligible Phase 5.2 citation for every hop in one budget check. Try ranked evidence first and a smaller whole citation if necessary. An incomplete path or a path with inadequate evidence is omitted. Additional sources can consume the remaining space only for retained edges.
- Nodes and edges appear once per ID. Paths retain ordered IDs, graph uncertainty and the evidence-stage temporal verdict. Citations keep their original ID, owning edge, revision URL, article identity, locator, review state, temporal assessment and relevant qualifiers. Identical visible excerpts share one text entry. Names, citations and qualifiers are never shortened. Whole entity records, supplemental citations and optional memory can be omitted.
- The prompt identifies the original graph status/row limit, evidence state/limits and counts of omitted presentation material. Separate diagnostics track outcome (`packed`, `partial`, `insufficient_context_budget`), configured/effective window, estimation method, input estimates, output reservation, margin, headroom, evidence counts, original path indices retained/omitted, reasons, coverage and preparation time. The pre-packing estimate measures the same envelope with uncompressed retrieval, eligible selected observations and path assessments. This local comparison payload is never sent to Ollama.

The estimator is conservative on the verified runtime and can omit a path the exact tokenizer might fit. The tests establish observed accounting for the installed model and envelope. A different tokenizer, normalization scheme or chat template needs independent validation before using this budget policy.

### Phase 5.3 remediation

The existing interpreter now reconciles explicit analytical requests with the validated model draft before applying the hop, existence and intent checks. It combines metric vocabulary with network scope, measurement, membership or ranking language. Quoted names and relationship questions are handled separately. An explicit small-world property question takes the network-metrics route even if the draft assigns it a direct relationship. PageRank rankings retain sort direction and limits. Community and core requests use their existing intent types. Ready analytics plans still terminate at the compiler's deferred-analytics boundary.

The default local Ollama orchestrator now discovers the tokenizer of the already loaded model. The earlier UTF-8 estimator remains the fallback. The public API and CLI lacked a tokenize operation, but the installed Windows runner exposes loopback `/props`, `/apply-template` and `/tokenize`. Discovery checks the configured model name, approved model digest, loaded window, GGUF blob reported by `/api/show`, installed runner executable and process port, the actual model path and chat-template fingerprint. It verifies the two-message framing including assistant prefix and requests special-token parsing. Pre- and post-packing checks must agree on the runner and blob. No new service, model load, generation or database read is required for token counting.

Candidates that already fit the conservative bound can be admitted without a tokenize request. Larger proposals use the verified native counter on the complete rendered input, subject to a 64 KiB diagnostic input cap. The final sendable envelope always receives a full native count in native mode. A failure to discover, verify or use the runner restarts packing under the original conservative budget. The inspection fields distinguish `packed_input_estimate` (UTF-8 bound), `exact_input_tokens` (nullable), `token_count` (charged input) and the counting method. Both modes reserve the same output and safety allowance. A changed template or model digest needs a new compatibility check.

In native mode a compact `id_refs` dictionary names repeated stable IDs when that reduces serialization size. Node and relationship tables keep their original ID keys. Path references, stored endpoints and citation-to-edge references expand through that dictionary. Exact aggregates remain independent of presentation. For list questions the packer prioritizes a supported path for each distinct answer endpoint before alternative explanations. The prompt distinguishes retrieved, evidence-supported and included paths. The supported count excludes temporally uncertain paths. List coverage reports distinct supported endpoints and how many were omitted, while diagnostics retain omitted endpoint IDs. All coverage totals describe the bounded graph retrieval. They are not population counts.

## Phase 5.4 — Sinh câu trả lời tiếng Việt có dẫn nguồn

Điểm vào `GraphRAGOrchestrator.answer()` chạy cùng quy trình truy xuất với `run()` và gắn thêm một `GroundedAnswer`. Người gọi có thể kiểm tra riêng kết quả Neo4j, bằng chứng, ngữ cảnh cuối và câu trả lời. CLI `inspect_core --answer` xuất câu trả lời và bảng ánh xạ dẫn nguồn dạng JSON.

- **Kết quả xác định.** Giá trị và đơn vị đếm lấy từ kế hoạch và hàng tổng hợp của Neo4j. Giới hạn tài nguyên, kết quả rỗng, thiếu thông tin và yêu cầu làm rõ có thông báo riêng. Không đưa số đếm qua mô hình.
- **Sinh có kiểm soát.** Chọn một đường đầy đủ trong ngữ cảnh hoặc một bản ghi thực thể. Mỗi trường JSON tương ứng với một bước. Các cách diễn đạt tiếng Việt trong trường đó dùng cùng thực thể, chiều cạnh và dẫn nguồn. Qwen chọn cách diễn đạt qua bộ giải mã có ràng buộc. Bộ kiểm tra chỉ nhận đúng tập trường, giá trị và định mức token. Một lần sinh tối đa, sau đó có thể dùng bản diễn đạt xác định. Đoạn Wikipedia được đóng gói như dữ liệu. Văn bản tự do và chỉ dẫn trong đoạn trích không thể bổ sung mệnh đề ngoài các lựa chọn.
- **Danh sách và đường đi.** Phần xác định có thể bổ sung đường có đủ chứng cứ ngoài ngữ cảnh Qwen. Danh sách giữ các đầu mút được truy xuất và chỉ diễn đạt một lần các bước chung. Với tìm đường, hiển thị tối đa hai đường minh họa. Kết quả lưu số đường truy xuất, có bằng chứng theo Phase 5.2, chỉ số đường vào ngữ cảnh, đường được trình bày, đường chưa rõ thời gian và đường chưa rõ chủ thể. Khi các số khác nhau hoặc chạm giới hạn hàng, người đọc thấy giới hạn ngay trong câu trả lời.
- **Nguồn và thời gian.** Mỗi mệnh đề quan hệ có ID hai đầu theo chiều lưu trữ, ID cạnh, ID chứng cứ, số dẫn nguồn và metadata bản sửa đổi. Kết quả đếm và nhãn thực thể có xuất xứ từ đồ thị. Candidate về chức vụ thiếu chủ thể rõ ràng được diễn đạt như một gợi ý từ đồ thị. Cờ thời gian theo bản sửa đổi, mâu thuẫn và yêu cầu về đương nhiệm được giữ riêng.
- **Ngân sách.** Chỉ gửi hai thông điệp đã đo ở Phase 5.3. Chỉ dẫn sinh JSON nằm trong thông điệp hệ thống. Danh sách phương án là ràng buộc giải mã trong trường Ollama `format`. Tổng input, output dự trữ và biên an toàn phải nằm trong cửa sổ. Chỉ nhận đầu ra kết thúc bình thường, có số token hợp lệ. Số input thực phải khớp chính xác bộ đếm native hoặc nằm trong cận trên bảo thủ.
- **Ranh giới kiểm chứng.** Kiểm tra được tham chiếu giả, đảo chiều trong câu sinh, sửa tên hoặc số, bỏ bước, thiếu nguồn, cắt đầu ra và vượt ngân sách. So khớp metadata, trường infobox và trích đoạn giúp phát hiện một số liên kết sai. Đồ thị có thể gán sai chủ thể, và bản sửa đổi có thể lỗi thời. Đối chiếu Neo4j và dẫn nguồn không đủ để chứng nhận độ chính xác thực tế của toàn bộ đồ thị.

### Chính sách sinh câu từ 9.14

Ứng dụng và API qua `ChatbotService.ask` yêu cầu `prefer_deterministic=True`. Câu định danh, quan hệ trực tiếp và chuỗi có kiểu dùng chính các claim đã kiểm tra. Tên sau giải tham chiếu và ID liên kết trong lượt hiện tại là căn cứ cho câu tiếp lời. Không cache đáp án giữa các lượt. Với đường mở hoặc nút chung có từ hai bước được đóng gói và nhiều cách diễn đạt, SLM có thể chọn biến thể cho một đường. Các bước khác vẫn do mã dựng. Cách gọi trực tiếp `GraphRAGOrchestrator.answer` mặc định duy trì chế độ chọn câu bằng model khi đủ điều kiện. Hai chế độ dùng cùng quy trình truy xuất, chứng cứ và ngân sách.

Mỗi nguồn phải khớp ID cạnh và đánh giá thời gian. Nếu có steps cố định, phải khớp cả loại và chiều theo thứ tự hai nút. Phần đầu chỉ được viết một lần khi từng bước trùng cả cặp ID có thứ tự lẫn claim, nguồn, thời gian và cách quy thuộc chủ thể. Nhánh thụt vào kế thừa đúng phần đầu này. Đường mở vẫn minh họa tối đa hai đường. Chi tiết nằm ở `coverage.retrieved_paths`, `supported_paths`, `packed_paths`, `answered_paths` và `row_limit`. Không suy ra tổng số đường trong đồ thị từ số hàng đã trả. Nhánh hội thoại báo `resource_limit` khi chạm trần hoặc chỉ minh họa một phần do giới hạn, `insufficient_evidence` khi thiếu căn cứ và giữ trạng thái bất định thời gian nếu có.

Khi bộ chọn trả dữ liệu không hợp lệ, giữ câu xác định với đủ nguồn. Đọc `method=fallback`, `validation` và sự kiện `answer_fallback` khi bật truy vết. `method=deterministic` là quyết định chủ động. Nhánh analytics chỉ giải nghĩa giá trị và phạm vi từ snapshot đã xác thực. API và kiểu dữ liệu giữ nguyên.

### Khắc phục ba lỗi ngữ nghĩa ở Phase 5.4

- Trên từng cạnh, bộ biên dịch Cypher và bộ đánh giá chứng cứ dùng chung tập quan hệ biểu diễn sự kiện. Với “từng”, “đã từng” hoặc “trước đây”, một bản ghi sáng lập hoặc giao dịch đã xảy ra có thể hỗ trợ câu hỏi về sự tồn tại của sự kiện dù thiếu năm. Truy vấn theo năm hoặc khoảng năm vẫn cần dữ liệu thời gian. Chức vụ và quyền sở hữu vẫn cần căn cứ về nhiệm kỳ hoặc mốc lịch sử. Đồ thị tiếp tục giữ trạng thái chưa xác nhận cho hiệu lực hiện nay. Đường nhiều bước được kiểm tra riêng trên từng cạnh.
- Với câu định danh, bộ hiểu câu hỏi kiểm tra toàn bộ cấu trúc “tên + là ai/gì/tổ chức nào…”, đối chiếu tên với đề cập có trong câu. Kết quả đi qua bộ liên kết tên và mẫu tra cứu thực thể sẵn có với 0 bước. Ràng buộc kiểu, tên có định ngữ và xử lý bí danh trùng vẫn được giữ. Bộ biên dịch tiếp tục từ chối kế hoạch tra cứu có bước duyệt.
- Bộ nhận diện phép đếm toàn cục chỉ bỏ tên do mô hình đề xuất khi toàn bộ câu khớp lớp/quan hệ, phần chỉ tính phân biệt và phạm vi dữ liệu. Phạm vi đồ thị có thể ở đầu hoặc cuối câu. “Công ty con” đếm các ID đầu nguồn phân biệt, “công ty mẹ” đếm các ID đầu đích phân biệt trên SUBSIDIARY_OF. Nếu câu chỉ định công ty sở hữu mà thiếu ID liên kết, bộ lập kế hoạch yêu cầu làm rõ. Giá trị đếm luôn được lấy từ truy vấn chỉ đọc.

Cụm năm như “vào 2010” giữ nguyên mốc năm khi đi cùng “từng”. Nếu sau khi tách tên và mốc đã hiểu còn điều kiện hẹp hơn như “ba năm trước”, “thập niên 1990” hay tháng cụ thể, hệ thống có thể yêu cầu làm rõ trước khi truy vấn. Độ phân giải thời gian hiện tại là năm.

**Giới hạn lịch sử tại Phase 5.4 (đã khắc phục trong Phase 5.5–5.7).** Trong câu “Có bao nhiêu tổ chức là công ty mẹ của doanh nghiệp khác?”, “doanh nghiệp khác” chỉ một đối tượng bất kỳ trong quan hệ. Quy tắc `names_company_owner` hiện xem phần sau “công ty mẹ của” là đối tượng cần liên kết nếu phần này không phải cụm chỉ phạm vi đồ thị. Vì câu không chứa ID doanh nghiệp cụ thể, kế hoạch yêu cầu bổ sung tên và dừng trước truy vấn đếm. Cách hỏi toàn cục “có bao nhiêu công ty mẹ khác nhau” vẫn đi được tới phép đếm ID đích phân biệt. Đây là lỗi hồi quy tại Phase 5.4, đã được khắc phục và kiểm thử thành công trong Phase 5.5–5.7. [Kết quả nghiệm thu](PROGRESS.md)

## Dịch vụ chatbot gộp Phase 5.5–5.7

Khởi tạo một `ChatbotService(GraphRAGOrchestrator(graph, settings))` cho mỗi tiến trình. Mỗi `ask(session_id, question)` trả câu gốc, câu sau giải tham chiếu, `GroundedAnswer` và `GraphView`. Chủ ứng dụng quản lý vòng đời kết nối Neo4j và cấp ID phiên riêng cho từng người dùng. `reset(session_id)` xóa lịch sử phiên đó. Một khóa tuần tự hóa các lượt trên GPU cục bộ và việc đọc/ghi lịch sử, kể cả reset.

Bộ nhớ mặc định giữ 64 phiên theo lượt dùng gần nhất và 16 lượt mỗi phiên. Một lượt lưu câu đã giải tham chiếu, intent, tên/ID thực thể, tối đa 12 thực thể tiêu điểm, 24 ID cạnh và điều kiện thời gian. Đại từ được đối chiếu với lượt ngay trước, theo loại và số lượng thực thể. Câu “Còn X thì sao?” có thể đổi đối tượng của truy vấn một tên; câu “Còn hiện nay?” có thể đổi mốc thời gian. Lượt làm rõ cho phép chọn một tên được gợi ý. Khi thiếu đối tượng duy nhất hoặc danh sách chưa đầy đủ, dịch vụ hỏi lại. Mỗi câu đã giải tham chiếu đi qua bộ liên kết, lập kế hoạch, truy vấn và dẫn nguồn hiện có. Chỉ đưa vào prompt các lượt liên quan liên tiếp sau khi xác định được thực thể tham chiếu. Bỏ qua câu trả lời cũ, dữ kiện cũ và các mốc thời gian xung đột. Cửa sổ tối đa là 16.384 token.

Hợp đồng JSON phiên bản 1 dùng ID nút/cạnh của dữ liệu. `paths` và `uncertain_paths` giữ thứ tự duyệt, mỗi cạnh giữ source/target gốc. Các chỉ số trong `coverage` trỏ vào danh sách ghép `paths + uncertain_paths`, cùng thứ tự với `path_evidence`. Mỗi marker của câu trả lời nối với evidence ID, ID cạnh và thông tin bản sửa đổi. Giao diện có thể dùng riêng trạng thái truy xuất, trạng thái chứng cứ, lỗi và giới hạn chứng cứ, giới hạn hàng, tình trạng đóng gói ngữ cảnh và các đường đã trình bày. Phép đếm trả giá trị và đơn vị khi Neo4j xác định được số chính xác. Các đồ thị con chỉ mô tả phạm vi của truy vấn trong snapshot.

Phép đếm toàn cục nhận diện toàn cụm vai trò và đối tượng bất định. “Công ty mẹ” đếm ID đích, “công ty con” đếm ID nguồn của SUBSIDIARY_OF. Tên riêng hạn chế phạm vi theo ID liên kết. Mẫu hai thực thể tìm nhà sáng lập chung hoặc tổ chức chung qua hai cạnh có hướng. Liên hệ chức vụ dùng danh sách loại cạnh Person → Organization được hỗ trợ trong schema. Hai chức vụ tại cùng tổ chức có thể thuộc hai thời kỳ khác nhau. Khám phá từ một thực thể yêu cầu độ sâu nêu rõ, chịu giới hạn số bước, số hàng và timeout hiện hành.

## Network Analytics (Phase 6)

Modules:
- vnbizgraph.analysis
- vnbizgraph.network_metrics

The analytics pipeline reads the frozen Neo4j
snapshot without modifying graph data.

PageRank uses a directed unweighted projection.
Structural metrics use an undirected simple
projection excluding self-loops.

Average path length is computed separately
for reachable pairs and the largest connected
component.

Small-world analysis uses 10 connected,
degree-preserving randomized reference graphs.
Sigma above 1 is exploratory evidence for the
LCC, not proof for the entire disconnected graph.

Louvain detects communities.
Global and community-local K-core decomposition
identifies structural cores.
Internal degree identifies community central nodes.

JSON and CSV artifacts provide frontend-ready
analytics data. Results describe a historical
aggregate, not simultaneous current relationships.

Analytics integration into chatbot intents
is deferred and is not required by the rubric.

Run:
python -m vnbizgraph.analysis



### Hub concentration and interpretation

The two stock exchanges account for approximately
13.39% of total PageRank mass.

Their high ranking may reflect the graph's listing
relationships and stored edge directions rather
than economic influence.

No hub-removal sensitivity experiment was conducted.
PageRank results must be interpreted accordingly.

