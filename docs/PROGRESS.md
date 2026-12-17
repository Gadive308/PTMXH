# Project Progress

## Current Task

**Phase 5.5–5.7 đã hoàn tất.** Hồi quy toàn kho trên Neo4j và Qwen đạt **446/446**, không bỏ qua ca nào. Dừng tại Phase 5.7. [Báo cáo JUnit của đợt gộp](../results/chatbot_55_57_regression.xml)

Chủ dự án chấp thuận **CONDITIONAL PASS để chuyển tiếp** từ Phase 5.4 ngày 2026-12-06. Kết quả nghiệm thu kỹ thuật của lần chạy đó vẫn là **FAIL**, với 426/427 ca hồi quy đạt. Tích hợp sinh câu đạt 20/20, bộ cũ đạt 11/11, bộ mới đã khóa đạt 10/10, đối chiếu dẫn nguồn đạt 10/10 và kiểm tra token runtime đạt 5/5. Quyết định cho phép triển khai gộp Phase 5.5–5.7, bao gồm sửa phép đếm công ty mẹ còn lỗi. [Báo cáo hồi quy gốc](../results/chatbot_answers54_remediation_regression.xml)

The operator approved the Phase 4.7 **CONDITIONAL PASS** checkpoint. The original 26 and previous 14 cases all passed. The new holdout scored 13/14. N13 is an accepted limitation. See [the technical audit](CHATBOT_CORE_AUDIT.md).

After receiving the [operator's supplemental record](CHATBOT_CORE_MANUAL_AUDIT_2026-11-30.md), the unchanged core passed all 15 questions as transcribed in its table. The earlier operator assessment (12 full passes, one partial and two failures) predates remediation. This replay is separate from the unseen holdout.

Do not automatically advance to another phase.

## Verified Environment

- Windows.
- Python 3.14.5.
- Existing .venv.
- Neo4j Community 5.26.33.
- Neo4j: bolt://127.0.0.1:17687.
- Database: neo4j.
- Authentication disabled on loopback.
- Ollama: http://127.0.0.1:11434.
- Model: qwen3:4b-instruct.
- Model storage: F:\AI\Ollama\models.
- Global AGENTS.md configured.
- Context7 MCP configured by user.

Existing chatbot dependencies have been installed
and import checks passed according to the user.

## Last Verified Graph Snapshot

- Nodes: 2662.
- Persons: 841.
- Organizations: 1821.
- Edges: 2754.
- Relationship types: 20.
- Wikipedia pages: 9441.
- Evidence records: 12504.

References:
- results/metrics.json
- results/neo4j_verification.json
- results/chatbot_schema.json

Counts are snapshot-specific.

## Completed Integration Prototype

Verified graph path:

Alain Kittler
-[:FOUNDED]-> Elite Model Management
<-[:SUBSIDIARY_OF]- The Society Management

Verified:
- SLM intent extraction.
- Structured JSON generation.
- Entity lookup.
- Parameterized Neo4j queries.
- Actual 2-hop retrieval.
- Vietnamese answer generation.

Limitations:
- Only one predefined intent tested.
- General entity linking not implemented.
- Temporal uncertainty handling needs improvement.
- Source citations not implemented.
- This is not a completed chatbot.

## Checklist

- [x] Phase 1: Environment and SLM.
- [x] Phase 2: Graph inspection.
- [x] Phase 3: Integration prototype.
- [x] Phase 3: Harness verification.
- [x] Phase 4.1: Configuration and Model Adapter.
- [x] Phase 4.2: Schema Manager.
- [x] Phase 4.3: Question Understanding.
- [x] Phase 4.4: Entity Linking. Unit and live checks passed (2/2); Neo4j confirmed Alain Kittler's stable ID via a parameterized lookup.
- [x] Phase 4.5: Query Planning.
- [x] Phase 4.6: Controlled Text2Cypher.
- [x] Phase 4.7: Conditional pass approved by the user.
- [ ] Phase 5: GraphRAG and Multi-hop.
  - [x] Phase 5.1: GraphRAG orchestrator and integration foundation.
  - [x] Phase 5.2: Evidence management and temporal awareness.
  - [x] Phase 5.3: Context budget manager and focused remediation verified. Two consecutive integrated passes.
- [x] Phase 6: Social Network Analysis (PASS - manual verification).
- [ ] Phase 7: Application Development.
- [ ] Phase 8: Quality and Product Validation.

## Open Issues

- N13: an unknown multi-token organization can be split into two unresolved mentions. Accepted as non-blocking. H10 and H12 passed the final replay.
- Edge target of 5000 is not yet met.
- Independent precision above 90% is unverified.
- Existing extraction methods need rubric review.
- Existing analytics implementations need inspection.
- Neo4j authentication is disabled.
- The orchestrator returns structured retrieval, ranked evidence and a bounded model context. Answer generation and session memory remain future work.

## Session Log

Append a concise entry after each completed task:

Date:
Phase:
Files changed:
Features implemented:
Tests executed:
Actual test results:
Remaining limitations:
Next task:

Never mark unverified work as complete.

### 2026-11-26 — Phase 3 verification and Phase 4.1

Read AGENTS.md and all five harness documents (REQUIREMENTS, PLAN, PROGRESS, ARCHITECTURE and DECISIONS). Confirmed the scope, phase order, recorded prototype and database safety constraints. Marked Phase 3 complete in PLAN and the checklist above.

Added the chatbot package with validated configuration, a provider-neutral model interface and factory, an Ollama adapter for text and schema-validated JSON, and a context-managed Neo4j driver. The adapter checks the configured model's parameter count before generation. Graph access exposes health and bounded, parameterized exact-name reads. Documented configuration keys in .env.example.

Verified with the existing Python environment:

```powershell
.\.venv\Scripts\python.exe -m pytest -q tests/test_chatbot_adapters.py --basetemp=.pytest_cache/chatbot-unit
$env:CHATBOT_LIVE_TESTS = '1'
.\.venv\Scripts\python.exe -m pytest -q tests/test_chatbot_adapters_live.py
```

Unit tests: 8 passed. Live tests: 2 passed in 23.68 s with local service access. The initial restricted run failed both health checks. The successful run verified Ollama model availability, text and typed JSON generation, Neo4j connectivity, an exact-name lookup for Alain Kittler and a no-match lookup containing Cypher punctuation. Ollama is the only implemented model provider. Phase 4.2 has not started.

### 2026-11-26 — Phase 4.2 Schema Manager

Added `src/vnbizgraph/chatbot/schema.py` and fixed metadata reads in `database.py` using the Phase 4.1 configured driver. The manager normalizes label sets and property types, retains property ownership and required flags, and validates directed endpoint pairs. Lookup by a single label includes properties observed on any node with that label. Exact property metadata uses the complete label set.

The original export measured 47,770 bytes. The compact JSON measured 2,410 UTF-8 bytes (94.95% smaller). It shares repeated properties and groups relationship names by observed direction. Counts are retained for verification and omitted from the compact representation. Live verification matched all six metadata sections, including 22 directed patterns across 20 relationship types. Changes to data values that preserve the schema and counts are outside this check. Neo4j 5.26 warns that its metadata procedures will change the property type format in the next major release.

Added `tests/test_chatbot_schema.py` and `tests/test_chatbot_schema_live.py`. Targeted unit tests: 9 schema cases and 8 adapter regressions passed. Live integration: 1 passed against local Neo4j. No SLM inference or graph writes were needed.

```powershell
.\.venv\Scripts\python.exe -m pytest -q tests/test_chatbot_schema.py tests/test_chatbot_adapters.py --basetemp=.pytest_cache/chatbot-unit
$env:CHATBOT_LIVE_TESTS = '1'
.\.venv\Scripts\python.exe -m pytest -q tests/test_chatbot_schema_live.py
.\.venv\Scripts\python.exe -m vnbizgraph.chatbot.schema --live
.\.venv\Scripts\python.exe -m vnbizgraph.chatbot.schema --compact
```

### 2026-11-26 — Phase 4.3 Question Understanding

Added `src/vnbizgraph/chatbot/understanding.py`, `tests/test_chatbot_understanding.py` and `tests/test_chatbot_understanding_live.py`. The entry point is `QuestionUnderstanding(model, schema).interpret(question)`. Its Pydantic result carries an intent, verbatim mentions, inferred labels, relationship hints, estimated hops, a temporal phrase and mode, aggregation, ranking and limit, analytics, and an optional clarification. Mentions are unresolved. The interpreter uses the Phase 4.1 structured generation interface and selects relevant labels and directed patterns from the Phase 4.2 compact schema. Empty questions and standalone unresolved pronouns can be handled locally. Schema violations and unsupported generated names raise `InterpretationError`.

Verified 29 targeted unit cases and 17 regression cases (46 passed in 1.45 s). The final live suite passed 10 functional cases in 18.48 s with the configured local Qwen3-4B. Nine used Ollama, and the standalone pronoun case used the local clarification path. The suite checked the validated JSON and selected semantic fields. Entity information and counting were exercised with mocked responses.

Representative final outputs included `direct_relationship / CEO_OF / current` for the current FPT chief executive, `multi_hop / FOUNDED + SUBSIDIARY_OF / 2` for the founder of VinFast's parent, and `ranking / pagerank / descending / 5` for an unaccented Vietnamese question. The k-core request returned `network_core`, `k_core` and expected label `Organization`.

Early live outputs missed time constraints and introduced irrelevant relationship hints. One k-core request timed out and another produced the broader network-metrics intent. A later run omitted an explicit chairperson hint. These cases informed the constraints and normalization rules and were rerun on the same questions. The final score describes this functional suite only. Unseen paraphrases and questions containing multiple independent time constraints remain limitations.

```powershell
.\.venv\Scripts\python.exe -m pytest -q tests/test_chatbot_understanding.py tests/test_chatbot_schema.py tests/test_chatbot_adapters.py --basetemp=.pytest_cache/chatbot-unit
$env:CHATBOT_LIVE_TESTS = '1'
$env:PYTHONIOENCODING = 'utf-8'
.\.venv\Scripts\python.exe -m pytest -q -s tests/test_chatbot_understanding_live.py
```

### 2026-11-26 — Phases 4.4 and 4.5

Added entity_linking.py, query_planning.py and their targeted tests. Updated chatbot/config.py, chatbot/database.py and .env.example. The linker caches only stable IDs, canonical names, labels and aliases for its lifetime. Recreate it after changing graph snapshots. Exact canonical names precede exact aliases, normalized forms and fuzzy matches. Equal-tier collisions and near fuzzy ties return candidates for clarification. Fuzzy scores measure string similarity. Abbreviations depend on available names and aliases.

QueryPlanner.from_question composes the existing interpretation interface, linker and schema manager. Plans retain the structured request (including temporal filters, ranking, aggregation and requested limits), resolved IDs, permitted stored patterns, traversal direction, bounded hops and execution state. A fixed parameterized entity lookup is available on GraphConnection. Other template names describe future retrieval or analytics operations. Multiple feasible typed paths require clarification. Planning only sees constraints carried by the interpretation, plus explicit parent/child direction in the original wording.

Phase 4.4 checkpoint: 2 initial tests passed before starting Phase 4.5. Final unit/regression run: 63 passed, 2 opt-in tests skipped. Separate live run: both passed. Neo4j returned Alain Kittler as `mention:4037936ceeb7c5dbb7be65bf` via exact canonical matching. His founder query planned a one-hop outgoing FOUNDED traversal with the neighbors template. A fixture checked an outgoing SUBSIDIARY_OF step to the parent organization followed by an incoming FOUNDED step to its founder.

```powershell
.\.venv\Scripts\python.exe -m pytest -q tests/test_chatbot_linking.py tests/test_chatbot_planning.py tests/test_chatbot_understanding.py tests/test_chatbot_schema.py tests/test_chatbot_adapters.py --basetemp=.pytest_cache/chatbot-unit
$env:CHATBOT_LIVE_TESTS = '1'
.\.venv\Scripts\python.exe -m pytest -q -s tests/test_chatbot_linking.py tests/test_chatbot_planning.py -k live
```

### 2026-11-27 — Phase 4.6 Controlled Text2Cypher

Resumed the existing compiler in `src/vnbizgraph/chatbot/cypher.py`. Added `tests/test_chatbot_cypher.py` and `tests/test_chatbot_cypher_live.py`. The execution entry point is `ControlledCypher(schema, settings).execute(graph, plan)`. It revalidates the plan, checks the intent/template pair, entity bindings, labels, directed schema patterns and configured bounds, then runs a predefined read through the Phase 4.1 connection with a transaction timeout. Names, IDs, labels, relationship types, limits and year values are bound parameters. Variable traversal depth selects one of four constant fragments.

Representative direct query (line breaks added):

```cypher
MATCH p=(a:VNBusinessEntity)-[r0]->(n:VNBusinessEntity)
WHERE all(r IN relationships(p) WHERE r.dataset='vnbizgraph')
  AND ($expected IS NULL OR $expected IN labels(n))
  AND a.id=$ids[0] AND all(x IN $first_labels WHERE x IN labels(a))
  AND type(r0)=$type0 AND all(x IN $labels0 WHERE x IN labels(n))
WITH p,n,true AS supported WHERE supported OR supported IS NULL
RETURN supported, [v IN nodes(p) | v{.id,.name,labels:labels(v)}] AS nodes,
       [r IN relationships(p) | r{.id,type:type(r),source:startNode(r).id,target:endNode(r).id,
                                 .event_year,.temporal_status,.review_status,.evidence_ids}] AS edges
ORDER BY (supported IS NULL), length(p) LIMIT $limit
```

Live direct lookup parameters: `ids=["mention:4037936ceeb7c5dbb7be65bf"]`, `expected=null`, `first_labels=["Person","VNBusinessEntity"]`, `type0="FOUNDED"`, `labels0=["Organization","VNBusinessEntity"]`, `limit=100`. Result: Alain Kittler → Elite Model Management, with evidence ID `ev:8cf280715645511392606a5b`. Starting at The Society Management, two paths went through its parent Elite Model Management to founders John Casablancas and Alain Kittler. Stored relationship IDs matched independent, hand-written queries.

The compiled population query `MATCH (n:VNBusinessEntity) WHERE ($expected IS NULL OR $expected IN labels(n)) RETURN count(n) AS value, 0 AS unknown` with `expected="Person"` returned 841, matching an independent count. A further check compared distinct persons on FOUNDED edges with the independently counted founders. The live suite also exercised entity lookup, bounded path search, an empty result, rejection before database access and a temporally uncertain path.

Final results: 81 unit/regression tests passed, including 18 compiler tests. Two older opt-in live cases were skipped in that run. All four Phase 4.6 live tests passed. The first live attempt encountered a refused Bolt connection; starting the installed Neo4j with its existing local configuration restored access. No graph mutations were issued.

Limitations: explicit years filter event years; missing state validity intervals cannot establish incumbency. Unconfirmed paths retain separate evidence and temporal metadata. Counts with unknown temporal matches return insufficient evidence. Supported aggregates count entities, endpoints or relationships. Numeric measures and group keys are absent from the current plan contract, so requests needing them return unsupported. Analytics plans are deferred to Phase 6.

```powershell
.\.venv\Scripts\python.exe -m pytest -q tests/test_chatbot_cypher.py tests/test_chatbot_planning.py tests/test_chatbot_linking.py tests/test_chatbot_schema.py tests/test_chatbot_adapters.py tests/test_chatbot_understanding.py --basetemp=.pytest_cache/chatbot-unit
$env:CHATBOT_LIVE_TESTS = '1'
.\.venv\Scripts\python.exe -m pytest -q -s tests/test_chatbot_cypher_live.py
```

### 2026-11-27 — Phase 4.7 initial audit

Added `src/vnbizgraph/chatbot/inspect_core.py` for inspecting a question through actual retrieval, `tests/fixtures/chatbot_core_audit_cases.json` for the frozen expectations, `scripts/audit_chatbot_core.py` for independent reference reads and comparison, and `tests/test_phase47_audit.py` for boundary checks. Per-case results are in `results/chatbot_core_audit.json`. See [the technical audit](CHATBOT_CORE_AUDIT.md) for commands, line-level findings and proposed fixes.

Existing tests: 81 unit/regression and 19 live passed, zero failed, skipped or errors. Additional checks: seven local and one live passed in the final runs. An initial timeout-probe teardown failure and its test-only correction are documented. The 26 frozen questions produced 19 passes and seven semantic failures. Thirteen of 14 executed retrievals matched their references. HSBC Việt Nam was linked to HSBC with a success status. An additional plan-level probe counted 601 participating organizations for a parent-role question whose reference count is 127. All checked evidence IDs on reference edges matched embedded revision records. This measures agreement with the graph snapshot.

Original functional run: `.\.venv\Scripts\python.exe scripts/audit_chatbot_core.py --output results/chatbot_core_audit.json` (exit 1, expected when any case fails). Replays must use a new output filename. The manual inspector command was also verified. The eight implementation modules from Phases 4.1–4.6 were audited without remediation. Work stops at the initial Phase 4.7 review gate.

### 2026-11-27 — Phase 4.7 remediation

Updated chatbot `understanding.py`, `entity_linking.py`, `query_planning.py`, `cypher.py` and `inspect_core.py`. Added alias-aware mention validation, explicit directed count targets, bounded path counting, active/passive acquisition interpretation, evidence-aware existence checks, role paraphrases and scope handling. Added `tests/test_chatbot_remediation.py` and the frozen `tests/fixtures/chatbot_core_remediation_holdout.json`. Extended `scripts/audit_chatbot_core.py` for the separate holdout.

Verified 104 local and 22 live tests across the final runs, including timeout, independent source/target/edge counts and a separate structured path count. Baseline 19/26; interim replay 25/26; final replay 26/26. Holdout 12/14 on the same implementation, with 0 incorrect successful retrievals observed. The separate natural-language parent count returned 127 against 127 in Neo4j. Original baseline and fixture hashes are unchanged. New JSON artifacts under `results/`: `chatbot_core_remediation_replay.json` (interim), `chatbot_core_remediation_final.json`, `chatbot_core_remediation_parent.json`, and `chatbot_core_remediation_holdout.json`.

Quality gate **CONDITIONAL PASS**. H10 requested unnecessary clarification and H12 rejected an inconsistent path/count plan. Code was frozen for the holdout evaluation. See [the technical audit](CHATBOT_CORE_AUDIT.md) for root causes, the reference-query preparation error, tests and limitations. Awaiting user review at the Phase 4.7 boundary.

### 2026-11-30 — Final Phase 4.7 remediation

Added `question_forms.py` and updated `understanding.py`, `query_planning.py` and `cypher.py` in the chatbot package. The changes distinguish count populations from names, retain contextual references and current time, adapt untyped two-entity questions to bounded traversal, expose clarification categories and bound path counts. Added `tests/test_chatbot_final_core.py`, two frozen `tests/fixtures/chatbot_core_final_*.json` manifests and extended `scripts/audit_chatbot_core.py`.

Final tests: 118 unit/regression and 22 live passed with zero failures, skips or errors. Qwen3-4B/Neo4j replays: original 26/26; previous holdout 14/14 (was 12/14); manual-focused 5/5 (2 verbatim, 2 reconstructed, 1 explicit-bound control); new unseen 13/14. All four final artifacts have identical implementation fingerprints. Their names are `results/chatbot_core_final_verified_{original,previous,manual,unseen}.json`. The manual pre-change trace is `results/chatbot_core_final_before_manual.json`. First-pass checks are retained under `results/chatbot_core_nov30_*.json`.

The sole unseen failure, N13, correctly skipped execution and reported an unknown entity but referred only to part of its name. All 42 executed retrievals across the four final runs matched independent reads within their result limits. A separate live check with a two-path budget on a five-path reference returned `resource_limit` with no partial count. Phase 8 graph-quality candidates, exact commands and historical evidence are in the technical audit. Work stopped at Phase 4.7.

Supplemental verification: added the frozen operator fixture and `--final-suite operator` in the audit harness. `results/chatbot_core_operator_manual_replay.json` records 15 passes, zero failures, 11 compiled reads and four pre-compilation stops. `results/chatbot_core_operator_dq_leads.json` identifies the reported DQ-01–05 candidates in the current snapshot for future source review. This addendum changed no chatbot implementation or graph records.

### 2026-12-01 — Phase 5.1 GraphRAG orchestrator

Added `src/vnbizgraph/chatbot/orchestrator.py` and `contracts.py`. Updated `query_planning.py`, `cypher.py` and `inspect_core.py` in that package. Added `tests/test_chatbot_orchestrator.py` and `tests/test_chatbot_orchestrator_live.py`. Updated the architecture and this progress record.

The application and the audit CLI now share one retrieval flow. The result preserves the validated interpretation, candidates, plan, IDs, evidence references, temporal metadata, aggregation unit and per-stage latencies. Queries still enter the execution engine as plans. The seven future component interfaces are importable. No future provider is active.

| Verification | Actual result |
| --- | --- |
| Chatbot unit/regression | 126 passed (118 existing and 8 new), 32 live cases deselected |
| Existing live chatbot regression | 22 passed |
| New live orchestrator integration | 10 passed, including independent path/edge metadata and population-count comparisons |
| Complete repository suite, live enabled | **282 passed in 71.58 s**, zero failures, skips or errors |

For Bách Hóa Xanh and Nguyễn Đức Tài within three hops, the orchestrator and independent reference counted **5 distinct paths**. With a budget of two, the same question produced `resource_limit` and no count. The current CEO question for TNI King Coffee yielded zero confirmed paths and one candidate with insufficient temporal evidence. The candidate retained the evidence IDs and stored edge direction. Node counts and distinct parent/subsidiary counts matched separate reference queries.

The local configuration during verification used `qwen3:4b-instruct`, 4096 context tokens, at most four hops, 100 result rows and a 15-second Neo4j query timeout. For one three-hop count, observed milliseconds were 3708.3 understanding, 3.1 linking, 1.0 planning, 0.3 compilation and 10.2 retrieval. These are single-call observations.

PowerShell verification from the repository root:

```powershell
$files = (Get-ChildItem tests/test_chatbot*.py).FullName
.\.venv\Scripts\python.exe -m pytest -q $files tests/test_phase47_audit.py -k 'not live' --tb=short
$env:CHATBOT_LIVE_TESTS = '1'
$env:PYTHONIOENCODING = 'utf-8'
.\.venv\Scripts\python.exe -m pytest -v tests/test_chatbot_orchestrator_live.py --tb=short
$testTemp = Join-Path '.pytest_cache' ([guid]::NewGuid().ToString())
.\.venv\Scripts\python.exe -m pytest -q --tb=short --basetemp=$testTemp
.\.venv\Scripts\python.exe -m vnbizgraph.chatbot.inspect_core 'Hãy đếm số đường đi từ Bách Hóa Xanh tới Nguyễn Đức Tài trong tối đa 3 bước.'
```

**Quality Gate: PASS for Phase 5.1.** Output is bounded structured retrieval. A row-limit hit signals possible additional rows. Snapshot evidence can leave a current relationship unresolved. Historical audits and their fixtures remain the Phase 4.7 record, including N13 and the Phase 8 DQ-01–05 leads. Work stopped at Phase 5.1.

### 2026-12-01 — Phase 5.2 evidence management and temporal awareness

Added `chatbot/evidence.py` and `chatbot/temporal_evidence.py` under `src/vnbizgraph`. Extended `chatbot/contracts.py`, `database.py`, `orchestrator.py` and `inspect_core.py`. Added `tests/test_chatbot_evidence.py` and `tests/test_chatbot_evidence_live.py`. The existing orchestrator unit fixture now supplies an empty evidence-read response. The evidence and time rules are documented in `ARCHITECTURE.md`.

The source inspection found raw and visible excerpts, method, locator, article and revision identifiers, URLs, collection time and per-observation attributes. Archived observations may carry a revision timestamp. The record schema has no dedicated publication date. Edge-to-observation membership and the review flag live on the relationship. Validation and ranking retain the original text and IDs. Every examined valid observation has a catalogue entry, including duplicates and other revisions of the same article. The bundle keeps confirmed and graph-uncertain paths, and reports structural, temporal and presentation coverage separately.

**Live evidence verification.** Each question ran through Qwen3-4B and the local Neo4j driver. The independent oracle read four specific lines from each processed export by byte offset. It checked IDs, stored direction, all references on each sampled edge, review status, exact original and visible text, all attributes and provenance fields. The offsets below are zero-based line starts for this frozen snapshot.

| Case | Relationship ID / offset in edges.jsonl | Evidence ID / offset in evidence.jsonl | Page / revision |
| --- | --- | --- | --- |
| BHD founder | `edge:4a6ab86537f9794b971ead0f` / 337950 | `ev:2a5d3c194da28a6b2eb355ea` / 10233843 | 3436118 / 32823246 |
| Bách Hóa Xanh to parent | `edge:81934d9eef1cba7eab82d316` / 619796 | `ev:4e7204d356b79a15ea4946e5` / 2080524 | 19945702 / 75642146 |
| Parent to founder (incoming) | `edge:1b01b4597ca5825e4f51af9b` / 123430 | `ev:2bfcd820006cb78448b0ce83` / 5885674 | 78557595 / 1264898553 |
| TNI King Coffee CEO | `edge:fb94440de97ccf500eebd952` / 1190279 | `ev:02da98541425a74b2cf30abc` / 5797845 | 67630733 / 1241502467 |

| Question | Paths | Edges | Catalogued / selected | Evidence-stage wall time |
| --- | ---: | ---: | ---: | ---: |
| Founders of BHD | 2 | 2 | 18 / 2 | 11.23 ms |
| Founders of Bách Hóa Xanh's parent | 5 | 6 | 9 / 6 | 10.18 ms |
| Current CEO of TNI King Coffee | 1 uncertain | 1 | 3 / 1 | 7.72 ms |

These are individual observations from the final full-suite run with live integration enabled. Timing includes the bounded evidence read, validation, ranking and coverage calculations. It excludes question interpretation and initial graph traversal. No model call was added to the evidence stage. All three cases had complete structural and presentation coverage. The CEO path remained temporally uncertain.

Reproduction from the repository root:

```powershell
.\.venv\Scripts\python.exe -m pytest -q tests/test_chatbot_evidence.py --tb=short
$env:CHATBOT_LIVE_TESTS = '1'
$env:PYTHONIOENCODING = 'utf-8'
.\.venv\Scripts\python.exe -m pytest -q -s tests/test_chatbot_evidence_live.py --tb=short
$testTemp = Join-Path '.pytest_cache' ([guid]::NewGuid().ToString())
.\.venv\Scripts\python.exe -m pytest -q --basetemp=$testTemp --tb=short
$trace = .\.venv\Scripts\python.exe -m vnbizgraph.chatbot.inspect_core 'Hiện nay ai là tổng giám đốc của TNI King Coffee?' | ConvertFrom-Json
$trace.evidence.paths | Select-Object graph_uncertain, structurally_complete, temporal
```

The independent checks cover four edge/evidence pairs. They establish correspondence to the frozen exports for those samples. Rule-accepted observations still require source review for factual accuracy. The temporal stage neither recovers candidates filtered out by graph retrieval nor re-estimates aggregates. The N13 limitation and Phase 8 DQ-01–05 investigation leads remain open under the accepted checkpoint.

**Phase 5.2 Quality Gate: PASS.** The 31 focused unit cases passed in 2.84 s. All three live evidence cases passed, including independent comparisons on both hops of one path. The full regression run passed **316/316 in 197.04 s** with live integration enabled, zero skips and zero failures (282 prior tests plus 34 new). The manual inspector also returned an available evidence bundle and an uncertain current CEO path. The work ends at Phase 5.2.

### 2026-12-02 — Phase 5.3 context budget management

Added `src/vnbizgraph/chatbot/context_budget.py`, `tests/test_chatbot_context.py` and `tests/test_chatbot_context_live.py`. Updated `config.py`, `contracts.py`, `orchestrator.py` and `inspect_core.py` in the chatbot package, plus the architecture and this progress record.

The model context is separate from the graph and evidence results. It preserves complete cited path units or records their omission. Successful aggregate values come directly from the controlled read. The manager handles optional memory as a bounded input without persistence. It refuses mandatory overflow, and the inspector exposes diagnostics separately from the two sendable messages.

Ollama 0.40.19 reported `qwen3:4b-instruct` loaded with a context of 4096 via `/api/ps`. Model metadata identified byte BPE and the Qwen chat template. The local CLI had no tokenization command. Both `/api/tokenize` and `/v1/tokenize` returned HTTP 404. The project interpreter lacked `tokenizers`, `transformers`, `llama_cpp` and `tiktoken`. No package or tokenizer was installed. Current settings reserve 512 output tokens and 128 safety tokens, with an optional 256-token estimated memory cap. The Phase 4 interpretation adapter and compact-schema prompt were inspected and kept in place.

**Live measurements.** Before and after are estimates using the same UTF-8 byte and chat framing rule. “Before” includes uncompressed retrieval, selected evidence and path assessments. The three evidence counts are catalogued observations, Phase 5.2 selections and packed citations. Latency measures context preparation on one invocation, including baseline measurement. Every retained hop had an associated citation.

| Actual question | Before | After | Evidence | Retained / omitted paths | Preparation |
| --- | ---: | ---: | ---: | ---: | ---: |
| Founders of BHD | 4691 | 3000 | 18 / 2 / 2 | 2 / 0 | 0.57 ms |
| Founders of Bách Hóa Xanh's parent | 11373 | 3022 | 9 / 6 / 2 | 1 / 4 | 2.38 ms |
| Implicit connection between Bách Hóa Xanh and Nguyễn Đức Tài | 25543 | 3050 | 46 / 10 / 2 | 1 / 16 | 6.65 ms |
| Current CEO of TNI King Coffee | 3153 | 2076 | 3 / 1 / 1 | 1 uncertain / 0 | 0.39 ms |
| Count paths within three hops | 1051 | 887 | 0 / 0 / 0 | aggregate only | 0.21 ms |

The actual `/api/chat` prompt evaluation count was **1094** against an estimate of **3022** for the two-hop case. A second envelope including Vietnamese, Japanese and emoji reached an estimate of **3426** with **30** tokens of headroom after reservations. The runtime reported **1154** input tokens. The live test uses only these two diagnostic generations per run, each capped at one output token and discarded. It does not generate or evaluate user-facing answers. The separate manual inspector check on “Họ là ai?” returned `missing_reference` and a packed estimate of 748 with 2708 headroom.

Reproduction from the repository root:

```powershell
.\.venv\Scripts\python.exe -m pytest -q tests/test_chatbot_context.py --tb=short
$env:CHATBOT_LIVE_TESTS = '1'
$env:PYTHONIOENCODING = 'utf-8'
.\.venv\Scripts\python.exe -m pytest -q -s tests/test_chatbot_context_live.py --tb=short
$testTemp = Join-Path '.pytest_cache' ([guid]::NewGuid().ToString())
.\.venv\Scripts\python.exe -m pytest -q -s --basetemp=$testTemp --tb=short
$trace = .\.venv\Scripts\python.exe -m vnbizgraph.chatbot.inspect_core 'Họ là ai?' | ConvertFrom-Json
$trace.context.diagnostics
```

The byte-based estimator deliberately sacrifices recall. For example, sixteen of the seventeen implicit paths were left out of the prompt, while the original result retained all seventeen. Two runtime token counts validate the checked envelope empirically. They do not verify exact accounting for arbitrary text, another model or a changed template. N13 remains an accepted limitation. DQ-01–05 remain open for Phase 8 source review.

**Regression observation.** In the full run that produced the timing table, 338 passed and one existing live question-understanding test failed in 172.49 s. Qwen classified the small-world question as a direct relationship with an invalid hop count. Interpretation validation rejected it before context preparation. The isolated retry `.\.venv\Scripts\python.exe -m pytest -q tests/test_chatbot_understanding_live.py -k small_world --tb=short` passed (1 passed, 9 deselected, 5.66 s). The model configuration, interpreter, fixture and expected intent were identical. This is an observed upstream reliability limitation.

**Integrated Phase 5.3 Quality Gate: FAIL.** A second full run on the same final implementation produced **338 passed, 1 failed in 161.04 s**, again in that exact small-world case. The 18 new unit scenarios and five new live scenarios all passed in both full runs. The failing regression calls the Phase 4 interpreter directly. It bypasses retrieval, evidence and the context manager. The isolated pass does not satisfy the full-suite acceptance criterion. The context budget and citation checks passed for the verified runtime, subject to the estimator limits above. The interpreter, historical fixtures and graph snapshot were preserved. Work stops here for review.

### 2026-12-02 — Focused Phase 5.3 remediation

**Investigation.** The two historical FAIL traces reached validation with a direct-relationship intent, invalid hop setting and yes/no existence flag. The old interpreter attached the lexical metric small_world but specialized only drafts already classified as network_metrics. Its yes/no rule then treated the direct-relation draft as an existence query. The complete raw JSON from the two historical failures was not retained.

Before editing, an observer recorded actual Ollama replies to the original question three times, first alone and then interleaved with a multi-hop question and a ranking question. All three raw drafts had intent=network_metrics, analytics=[small_world], hops=null, no mentions or hints and expected_label=VNBusinessEntity. All validated after normalization. In the same five-question sequence the VinFast parent-founder draft initially said direct/one hop, and the PageRank ranking draft initially said count with no direction. The existing logic recovered both. A full pre-fix instrumented run passed 339/339 in 71.58 s and again returned a network-metrics draft for the original question. The prompt SHA-256 prefix d79973b921b9 was identical in the isolated, mixed and full observations.

The prompt permitted either intent in its structured draft while restricting the metric vocabulary. Inference used num_ctx=4096, temperature 0.1, no explicit seed and no conversation history. The live fixture uses a 45-second timeout and zero transport retries. Its module-scoped interpreter reuses the schema and the adapter's model-size verification flag. Interpretation fields are local to each call. The observations do not establish test order or shared Python state as the cause. The demonstrated defect is the inconsistent combination the application allowed through to validation. A controlled draft reproduces that combination. A mixed live sequence checks the original question and a paraphrase twice each.

**Tokenizer discovery.** The model manifest points to GGUF blob sha256-85e4a5b7b8ef0e48af0e8658f5aaab9c2324c76c1641493f4d1e25fce54b18b9. The running model reports digest 0edcdef34593eac1aa2be9c7d06c432dcf81945adca5eca2f27662c18f168ba0. The public /api/tokenize and /v1/messages/count_tokens probes returned 404. CIM identified the bundled llama.cpp runner serving the same blob. The runner and Ollama returned the same chat-template fingerprint. Two discovery probes counted 18 and 33 tokens, matching Ollama's prompt_eval_count at 18 and 33. Their one-token generated outputs were discarded.

**Verification before the final gate**

- Initial focused unit run: 57 passed, one failed, six live cases deselected. The existing question “Ai nằm trong lõi k-core?” exposed a missing membership cue. The second focused correction recognizes that grammatical form.
- Two live invocations each reported six fixture setup errors and eleven deselections. Neo4j initially refused the connection and was still starting during the second invocation. After starting the installed instance using its existing configuration and verifying a successful Bolt read, six live tests passed in 106.45 s, including the eleven-question mixed sequence and five token-count and coverage comparisons.
- The first successful focused comparison measured BHD 1041 input tokens, parent founders 2808, implicit paths 3419, current CEO 695 and exact count 235. All five matched actual Ollama metrics. Retention was respectively 2/2, 5/5, 15/17, 1/1 uncertain and aggregate only.
- Final focused unit run: 58 passed, six live tests deselected, 1.41 s. The existing live byte-budget fixture explicitly selects the conservative manager and keeps every original assertion. Separate live tests exercise the default native manager.

Implementation files under src/vnbizgraph/chatbot are understanding.py, runner_tokens.py, orchestrator.py, context_budget.py and contracts.py. Tests are tests/test_chatbot_context_remediation.py and the conservative fixture in tests/test_chatbot_context_live.py. The technical documentation is in this record and ARCHITECTURE.md.

**Context utilization.** The first measurement column uses the prior Phase 5.3 byte estimate on the old packed envelope. The new byte estimate describes the new envelope, which can carry more content. The native input and Ollama input columns use that same new two-message envelope. Times below are individual end-to-end packing observations from final gate run 1, including runner discovery or verification and tokenization.

| Case | Old estimate | New estimate | Native / Ollama | Retrieved / supported | Kept before → after | Omitted now | Cited / selected | Preparation before → after (ms) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| BHD founders | 3000 | 3056 | 1041 / 1041 | 2 / 2 | 2 → 2 | 0 | 2 / 2 | 0.57 → 1093.01 |
| Founders of Bách Hóa Xanh's parent | 3022 | 7550 | 2808 / 2808 | 5 / 5 | 1 → 5 | 0 | 6 / 6 | 2.38 → 188.28 |
| Bách Hóa Xanh to Nguyễn Đức Tài | 3050 | 9430 | 3419 / 3419 | 17 / 17 | 1 → 15 | 2 | 7 / 10 | 6.65 → 634.55 |
| Current CEO of TNI King Coffee | 2076 | 2172 | 695 / 695 | 1 / 0 | 1 uncertain → 1 uncertain | 0 | 1 / 1 | 0.39 → 112.25 |
| Bounded path count | 887 | 887 | 235 / 235 | aggregate | aggregate → aggregate | 0 | 0 / 0 | 0.21 → 159.87 |

The two omitted implicit paths remain in the original result. For the implicit connection the invariant is 3419 input + 512 output + 128 safety + 37 remaining = 4096. The count request copies the exact database result and unit, without counting packed paths. Supported relationship paths require evidence on every hop. Structural evidence for the current CEO still cannot establish present validity. Retrieval row limits continue to bound all list and path coverage claims.

**Manual verification from the repository root**

~~~powershell
$env:CHATBOT_LIVE_TESTS = '1'
$env:PYTHONIOENCODING = 'utf-8'
.\.venv\Scripts\python.exe -m pytest -q -s tests/test_chatbot_context_remediation.py
$trace = .\.venv\Scripts\python.exe -m vnbizgraph.chatbot.inspect_core 'Những ai đã sáng lập công ty mẹ của Bách Hóa Xanh?' | ConvertFrom-Json
$trace.context.diagnostics
foreach ($run in 1,2) {
    $testTemp = Join-Path '.pytest_cache' ([guid]::NewGuid().ToString())
    .\.venv\Scripts\python.exe -m pytest -q -s --tb=short --basetemp=$testTemp
    if ($LASTEXITCODE -ne 0) { break }
}
~~~

Residual limits include the local runner's private endpoint and its Windows discovery cost. A changed model, template, runner failure or unsupported local platform uses the byte-budget fallback. Native token accounting is scoped to the tested no-tools envelope. N13 remains accepted and Phase 8 source-review leads remain open.

**Final integrated Quality Gate: PASS.** Two consecutive fresh pytest processes ran the complete repository suite with live integration enabled. Run 1 passed 356/356 in 167.05 s. Run 2 passed 356/356 in 108.99 s. Both exited zero with no skipped or failed tests. SHA-256 of the sorted chatbot module and top-level test file paths and content digests was `9a4ac6153682252598de43df29eeb3764cff8f14aff7e1cc6c2b1d64b55f9588` before and after each run. The five native/runtime token pairs and coverage counts were identical in both runs. Run 2 preparation times in table order were 1064.33, 241.60, 524.37, 80.92 and 147.18 ms. The small-world regression and the new mixed-sequence stability test passed both times. Work stopped at Phase 5.3 for review.

## Phase 5.4 — Kiểm chứng câu trả lời có dẫn nguồn (2026-12-03)

Phạm vi theo yêu cầu nghiệm thu Phase 5.4 đã phê duyệt. Đầu vào là kết quả truy xuất, bằng chứng và ngữ cảnh Phase 5.1–5.3. Câu trả lời ở trường riêng của kết quả. Chi tiết hợp đồng, cách xử lý ngân sách và giới hạn của kiểm tra ngữ nghĩa nằm trong ARCHITECTURE.md.

**Checkpoint và các lần chạy trước đánh giá cuối**

| Lần kiểm tra | Kết quả quan sát |
| --- | --- |
| CLI thực với câu hỏi BHD ở lần triển khai đầu | Trả đúng hai tên và hai dẫn nguồn bằng fallback. So nhầm số token native với cận trên theo byte khiến bước sinh dừng trước khi gọi mô hình. Đã sửa phép kiểm tra để sử dụng đúng phương pháp đếm. |
| Unit lần đầu | 25 đạt, 1 lỗi ở fixture bốn bước. Fixture dùng cận byte và toàn bộ đường không vừa. Đã dùng bộ đếm giả lập cho ca kiểm tra đường bốn bước, giữ ca riêng kiểm tra thiếu chỗ. |
| Unit sau sửa, trước gián đoạn | 26 đạt trong 1,25 s. Lệnh tạo và chạy bộ đánh giá live bị hệ thống phê duyệt gián đoạn trước khi thực thi. |
| Unit ngay sau khi tiếp tục | 26 đạt trong 4,36 s. |
| Chín ca đã biết, lần đầu | 9/9 theo truy vấn độc lập. Xem results/chatbot_answers54_known.json. Đọc trích đoạn phát hiện trường hợp chức vụ có chủ thể chưa rõ, dù hướng cạnh và ID chứng cứ khớp. |
| Unit bổ sung về dữ liệu thời điểm, bước chung và số token thực | 28 đạt trong 1,36 s. |
| Unit bổ sung về đại từ trong phát biểu chức vụ | 30 đạt trong 1,32 s. |
| Chín ca đã biết, sau sửa | 9/9. Xem results/chatbot_answers54_known_final.json. |

**Đối chiếu chín ca.** BHD có hai người sáng lập và hai dẫn nguồn. Truy vấn qua công ty mẹ của Bách Hóa Xanh có năm đường, năm người và sáu dẫn nguồn, trong đó một dẫn nguồn dùng chung cho bước qua công ty mẹ. Truy vấn kết nối lấy 17 đường, đưa 14 vào ngữ cảnh sau khi tính cả chỉ dẫn sinh và diễn giải hai đường minh họa. Đếm được 841 nút Person và năm đường tối đa ba bước. Khi hạ giới hạn xuống hai kết quả, nhận trạng thái giới hạn tài nguyên và không xuất số đếm. Sáu ca xác định dùng 0 lần gọi mô hình ở bước sinh câu trả lời. Ba ca sinh có số token input/output thực lần lượt là 1119/27, 2886/59 và 3454/61. Input đều khớp tokenizer native. Mỗi ca dự trữ 512 token output và 128 token an toàn trong cửa sổ 4096. Thời gian toàn luồng lần cuối 1,415–4,577 s trên máy này, chưa tính truy vấn đối chứng. Mỗi ca trong chín ca dùng một lần gọi mô hình ở bước hiểu câu hỏi.

**Đầu mối Phase 8.** Quan hệ CEO_OF của TNI King Coffee trả về một ứng viên có tên. Đoạn nguồn bắt đầu bằng “She is currently …” trong bài *Le Hoang Diep Thao*, trong khi ID đầu nguồn của cạnh dẫn tới Đặng Lê Nguyên Vũ. Lưu URL bản sửa đổi, locator và ID trong kết quả ca N10. Cần đối chiếu thủ công chủ thể và ngữ cảnh trước khi sử dụng cạnh này như dữ kiện. Bộ sinh hiện chỉ nêu ứng viên của đồ thị, ghi rõ cả danh tính và hiệu lực hiện nay chưa xác nhận. N13 và các đầu mối lịch sử của Phase 8 tiếp tục được theo dõi.

**Tái lập từ thư mục gốc.** Hai lệnh đánh giá yêu cầu tên tệp kết quả mới để bảo toàn các lần chạy trước.

~~~powershell
$env:PYTHONUTF8 = '1'
$env:CHATBOT_LIVE_TESTS = '1'
.\.venv\Scripts\python.exe -m vnbizgraph.chatbot.inspect_core --answer 'Những ai là nhà sáng lập của BHD?'
.\.venv\Scripts\python.exe -m pytest -q tests/test_chatbot_answers.py tests/test_chatbot_answers_live.py
.\.venv\Scripts\python.exe -m scripts.evaluate_chatbot_answers --suite known --output results/answer54_recheck_known.json
.\.venv\Scripts\python.exe -m scripts.evaluate_chatbot_answers --suite unseen --output results/answer54_recheck_unseen.json
$testTemp = Join-Path '.pytest_cache' ([guid]::NewGuid().ToString())
.\.venv\Scripts\python.exe -m pytest -q --tb=short --basetemp=$testTemp
~~~

**Hồi quy và bộ câu hỏi đã khóa.** Lần chạy toàn kho với `CHATBOT_LIVE_TESTS=1` đạt **395/395 trong 177,28 s**, không có ca bỏ qua. Tổng này gồm 356 ca hồi quy, 30 unit mới và 9 ca tích hợp sinh câu. SHA-256 của bộ 11 câu trước và sau lượt đánh giá là `8de07dfbd7abc3a87a57099cc473c3a8e54762c2c3cc7cbe9abf617090b575f6`. Bộ đánh giá kiểm tra cả dấu vân tay của các fixture tham chiếu. Dùng cùng mã sinh câu (`answers.py` SHA-256 `791472de89f99b0157bda41c6c8fbf91b0cc9da62afc53f78bfb0964fb6c1c9e`) trong lượt đánh giá cuối. Không điều chỉnh theo kết quả của bộ đã khóa.

| Nhóm | Kết quả | Chi tiết |
| --- | --- | --- |
| 11 câu mới, một lượt độc lập | **8/11**, mã thoát 1 | Đạt U02, U04, U05, U06, U08, U09, U10, U11. Tệp results/chatbot_answers54_unseen.json lưu toàn bộ đầu ra, nguồn, sai lệch, token và độ trễ từng ca. |
| U01 — “ai từng sáng lập BHD” | Chưa đạt | Vẫn nêu đủ hai tên và hai nguồn, nhưng “từng” dẫn tới yêu cầu kiểm chứng lịch sử. Hệ thống đánh dấu cả hai là ứng viên chưa xác nhận thời điểm. Kỳ vọng đã khóa là trả lời thành công. |
| U03 — “ANA là tổ chức nào trong đồ thị này?” | Chưa đạt | Lớp kiểm tra kế hoạch trả invalid_plan trước khi có kết quả thực thể. Đối chứng mong đợi All Nippon Airways. |
| U07 — đếm công ty con trong đồ thị | Chưa đạt | Trả entity_not_found, dù đây là phép đếm toàn cục. Truy vấn độc lập đếm được 497 công ty con phân biệt. Hệ thống không trả số. |
| Ca kiểm soát thực thể lịch sử 04 | **1/1**, ngoài mẫu trên | Với cách hỏi đã biết “Cho tôi biết thông tin về ANA.”, Qwen trả “Đồ thị ghi nhận All Nippon Airways là một tổ chức.”, đúng ID và nhãn. Input/output 245/29. Kết quả ở results/chatbot_answers54_entity_control.json. |

Bộ 11 câu có 10 lần gọi ở bước hiểu câu và ba lần ở bước sinh câu. Token input/output thực cho U02, U04, U11 lần lượt là 711/25, 2887/62, 3410/60. Độ trễ toàn luồng nhỏ nhất 0,160 s, trung vị 2,748 s, lớn nhất 20,841 s. Đây là thời gian của các lượt chức năng trên máy đang chạy.

**Đọc và đối chiếu câu trả lời.** Trong 20 ca của hai bộ cuối, 25 mục dẫn nguồn (12 + 13, đếm theo từng câu hỏi) khớp mã chứng cứ, cạnh có hướng, bài viết, URL và bản sửa đổi trong đồ thị. Các truy vấn tham chiếu độc lập đối chiếu phép đếm, đầu mút và danh sách đường. Khi đọc câu và trích đoạn, các tên chưa có dấu tiếng Việt trong dữ liệu được giữ nguyên. Các đường minh họa có nguồn cho từng bước và có thông báo khi chỉ trình bày một phần. Các câu đếm đúng đơn vị. Thông báo U03 còn chung chung và U07 đề nghị cung cấp tên trong khi người hỏi cần số liệu. Câu U01 “Phạm vi thời gian được hỏi: từng” thiếu tự nhiên. Các hạn chế này ảnh hưởng khả năng trả lời trực tiếp. Chưa quan sát dẫn nguồn giả hoặc số đếm sai được xuất ra trong hai bộ. Việc kiểm tra này không xác nhận sự thật độc lập ngoài Wikipedia.

**Quality Gate Phase 5.4 — FAIL theo tiêu chí nghiệm thu toàn luồng.** Toàn bộ hồi quy và chín ca bắt buộc đã biết đạt. Ba kỳ vọng chức năng đã khóa vẫn chưa đạt. Bộ kết quả tách riêng các lỗi không trả lời được khỏi lỗi phát sinh dữ kiện. Công việc dừng tại Phase 5.4.

Tệp triển khai của giai đoạn gồm answers.py, contracts.py, models.py, orchestrator.py và inspect_core.py trong src/vnbizgraph/chatbot. Kiểm thử và đối chứng dùng tests/test_chatbot_answers.py, tests/test_chatbot_answers_live.py, scripts/evaluate_chatbot_answers.py cùng fixture đã khóa tests/fixtures/chatbot_answer_unseen.json. Các kết quả JSON nêu trên và hai tài liệu ARCHITECTURE.md, PROGRESS.md là các tệp bàn giao còn lại.

### Phase 5.4 — Khắc phục có giới hạn (2026-12-04)

Đầu vào là mốc 395/395 hồi quy, 9/9 ca đã biết và 8/11 câu đã khóa. Các tệp đó vẫn là bằng chứng của lần chạy trước. Trước khi sửa, đã tái hiện ba lỗi trên Qwen và Neo4j. Tệp results/chatbot_answers54_remediation_before.json lưu chuỗi JSON do Qwen sinh, cách hiểu sau chuẩn hóa, kế hoạch và lý do trả kết quả của **lần tái hiện**. Báo cáo 8/11 ban đầu không lưu nguyên phản hồi thô của mô hình.

| Ca | Nguyên nhân quan sát được | Thay đổi |
| --- | --- | --- |
| U01 | Qwen trả temporal unspecified. Bộ hiểu câu nhận “từng”, sau đó cả truy vấn lẫn bộ kiểm chứng đòi có năm hoặc cờ historical trên cạnh FOUNDED. Hai người sáng lập chỉ được trình bày như ứng viên. | Kiểm tra bản chất sự kiện trên từng cạnh trong cả hai bước. Một sự kiện đã ghi nhận có thể chứng minh nó từng xảy ra mà không cần suy ra năm. Giữ điều kiện chặt cho truy vấn theo năm, trạng thái hiện tại và chức vụ. |
| U03 | Qwen chọn entity_info, ANA/Organization, không có quan hệ, nhưng gán hops=1. Tên đã liên kết, kế hoạch chọn entity_by_id và bộ biên dịch trả invalid_plan với lý do Unexpected traversal. | Nhận diện cấu trúc hỏi danh tính gắn với tên xuất hiện trong câu, chuẩn hóa về tra cứu thực thể không duyệt cạnh. |
| U07 | Qwen chọn aggregation/count và SUBSIDIARY_OF nhưng tách “công ty”, “con” thành hai tên. Cụm “khác nhau được ghi nhận” khiến bộ nhận diện dân số toàn cục không khớp. Sau lọc vẫn còn “con” và liên kết tên thất bại. | Khớp toàn bộ ngữ pháp đếm có chỉ dấu phân biệt và phạm vi đồ thị. Tiếp tục dùng ID nguồn/đích phân biệt, đồng thời ngăn truy vấn có công ty được chỉ định rơi về đếm toàn cục khi thiếu liên kết. |

Bộ hồi quy 11 câu có SHA-256 8de07dfbd7abc3a87a57099cc473c3a8e54762c2c3cc7cbe9abf617090b575f6. Bộ mới gồm 10 câu, không có câu trùng văn bản với các fixture chatbot trước đó. Đã khóa câu hỏi và tham chiếu trước khi chạy với SHA-256 e70ba7c622a35094ff5f6a126af9daf523cc8aa15665bc924badfade999f5030. Mỗi tham chiếu dùng kỳ vọng và truy vấn chỉ đọc đã kiểm tra. Số lượng dự kiến lấy bằng truy vấn Neo4j độc lập.

**Các lượt trước nghiệm thu cuối.** Lần tái hiện đầu bị từ chối kết nối do Neo4j đang tắt. Sau khi khởi động lại dịch vụ hiện có, tái hiện được cả ba sai lệch. Lượt sửa thứ nhất đạt 124/124 kiểm thử tập trung trong 6,55 s. Kiểm tra thêm ngoài holdout cho thấy “từng … vào 2020”, “trong thập niên 1990” và “ba năm trước” đều bị thu hẹp thành mỗi từ “từng”. Lượt sửa thứ hai giữ năm rõ ràng, yêu cầu làm rõ các khoảng còn chưa hiểu và bổ sung năm ca kiểm thử. Bộ tập trung sau đó đạt 129/129 trong 2,23 s. Ollama báo qwen3:4b-instruct, 100% GPU và context 4096.

Lượt phát lại 11 câu cũ sau lần sửa thứ nhất đạt **11/11**. Trong đó có 13 mục dẫn nguồn khớp dữ liệu Neo4j và bản sửa đổi tương ứng. U01 trả Ngô Thị Bích Hạnh và Nguyễn Phan Quang Bình với hai dẫn nguồn. U03 trả All Nippon Airways từ bí danh ANA. U07 đếm 497 ID công ty con phân biệt; U08 tiếp tục báo chưa xác nhận đương nhiệm. Năm ca gọi mô hình sinh có số token input/output thực lần lượt là 1131/27, 711/25, 247/28, 2887/62 và 3410/60. Tệp results/chatbot_answers54_remediation_replay.json lưu kết quả và thời gian từng ca. Toàn bộ 11 câu này cũng được đưa vào pytest live để kiểm tra lại bản mã cuối cùng.

**Tệp thay đổi.** Các sửa đổi nghiệp vụ nằm trong question_forms.py, understanding.py, query_planning.py, cypher.py, temporal_evidence.py và phần diễn đạt quá khứ của answers.py. Phần kiểm chứng dùng scripts/evaluate_chatbot_answers.py, tests/test_chatbot_answer_remediation.py, tests/test_chatbot_answers_live.py và tests/fixtures/chatbot_answer_remediation_unseen.json. Hai tài liệu cập nhật là ARCHITECTURE.md và PROGRESS.md.

**Lệnh tái lập.** Chạy ở thư mục gốc với hai dịch vụ cục bộ đang hoạt động. Chọn đường dẫn đầu ra mới cho mỗi lượt để giữ bằng chứng cũ.

~~~powershell
$env:PYTHONUTF8 = '1'
$env:PYTHONIOENCODING = 'utf-8'
$env:CHATBOT_LIVE_TESTS = '1'
.\.venv\Scripts\python.exe -m vnbizgraph.chatbot.inspect_core --answer 'Có bao nhiêu công ty con khác nhau được ghi nhận trong đồ thị?'
.\.venv\Scripts\python.exe -m pytest -q --tb=short tests/test_chatbot_answer_remediation.py tests/test_chatbot_answers.py tests/test_chatbot_understanding.py tests/test_chatbot_cypher.py tests/test_chatbot_evidence.py
.\.venv\Scripts\python.exe -m scripts.evaluate_chatbot_answers --suite unseen --output results/remediation_replay_recheck.json
.\.venv\Scripts\python.exe -m scripts.evaluate_chatbot_answers --suite remediation-unseen --output results/remediation_new_recheck.json
$testTemp = Join-Path '.pytest_cache' ([guid]::NewGuid().ToString())
.\.venv\Scripts\python.exe -m pytest -q --tb=short --basetemp=$testTemp
~~~

**Đánh giá mới trên mã cuối.** Bộ 10 câu đã khóa đạt **10/10** trong một lượt, mã thoát 0. Kết quả riêng ở results/chatbot_answers54_remediation_new.json. Tổng cộng có 10 mục dẫn nguồn. ID, chiều cạnh, vị trí dẫn, bản sửa đổi, URL và các đoạn nguồn đều được đối chiếu. V01 trả Phạm Kim Hùng sáng lập Base.vn, V02 giữ nguyên định ngữ HSBC (Việt Nam). Các truy vấn độc lập cho V03–V05 lần lượt trả 127 công ty mẹ, 497 công ty con và một thành viên hội đồng quản trị trong phạm vi Khai Hoan Land. V06 tiếp tục chỉ nêu ứng viên của đồ thị cho TNI King Coffee và cảnh báo cả chủ thể lẫn thời điểm. Các ca đếm không gọi mô hình để tính lại số liệu.

Năm lượt sinh có số token input/output thực 715/25, 253/26, 726/26, 741/32 và 2895/59. Mọi input khớp số token đã tính trước; mỗi yêu cầu giữ 512 token đầu ra và 128 token biên an toàn. Bộ mới có chín lần gọi hiểu câu và năm lần gọi sinh câu. Không sử dụng kết quả bộ mới để điều chỉnh mã.

**Quality Gate cuối của đợt khắc phục Phase 5.4 (đối chiếu ngày 2026-12-06): FAIL.** Lượt pytest toàn kho ngày 2026-12-04 với `CHATBOT_LIVE_TESTS=1` đã kết thúc. Báo cáo JUnit chứa 427 ca, 426 đạt, 1 thất bại, 0 lỗi thực thi và 0 ca bỏ qua, tổng thời gian 1.250,679 s. Cả 20 ca tích hợp sinh câu (9 ca đã biết và 11 ca hồi quy) đều đạt trong lượt này. [Báo cáo JUnit](../results/chatbot_answers54_remediation_regression.xml)

Ca thất bại là `test_live_parent_and_child_counts_match_independent_reference` trong `tests/test_chatbot_remediation.py`. Câu đầu tiên “Có bao nhiêu tổ chức là công ty mẹ của doanh nghiệp khác?” yêu cầu đếm toàn đồ thị. Bộ lập kế hoạch hiểu “của doanh nghiệp khác” như một tên còn thiếu, trả `clarification_required` và không thực hiện phép đếm. Phép thử dừng ở điều kiện đầu tiên. Khi đối chiếu riêng bộ lập kế hoạch trên mã hiện tại, câu đầu tái hiện đúng yêu cầu làm rõ. Hai câu sau trong cùng phép thử lập được kế hoạch đếm công ty con theo đầu nguồn và đếm cạnh. Đối chiếu riêng này chỉ kiểm tra kế hoạch.

Đã dùng lại các kết quả lưu của bộ cũ **11/11** và bộ mới **10/10**. Bộ mới có **10/10** mục dẫn nguồn khớp tham chiếu và **5/5** lượt sinh khớp số token runtime. SHA-256 của cả hai fixture còn khớp các giá trị đã khóa. Các kết quả đếm đã xác minh gồm 127 công ty mẹ và 497 công ty con cho các cách hỏi được hỗ trợ. Lỗi hồi quy còn lại làm hệ thống bỏ lỡ một cách hỏi hợp lệ. Đây là điều kiện chặn PASS vì nghiệm thu yêu cầu toàn bộ hồi quy đạt. Đợt tiếp tục chỉ cập nhật tài liệu và dừng ở Phase 5.4.

### Phase 5.5–5.7 — Bộ nhớ phiên, đồ thị và dịch vụ chatbot

Dịch vụ `ChatbotService.ask` và `reset` nằm trong `src/vnbizgraph/chatbot/service.py`. Bộ nhớ ở `session.py`, hợp đồng ở `contracts.py`, phép chiếu đồ thị ở `graph_view.py`. Các thay đổi còn lại dùng lại các bước hiểu câu, liên kết, lập kế hoạch, biên dịch truy vấn, đóng gói và sinh câu. CLI hỗ trợ `--chat` và nhiều đối số `--follow-up`. [Thiết kế và giới hạn](ARCHITECTURE.md#dịch-vụ-chatbot-gộp-phase-5557)

Truy vấn Neo4j độc lập trên các cạnh SUBSIDIARY_OF giữa hai tổ chức khác nhau cho **127 công ty mẹ**, **497 công ty con** và **1 công ty mẹ của VinFast**. Ca tích hợp hỏi nguyên văn câu từng thất bại và so sánh giá trị với số ID đích phân biệt trong Neo4j. Ca theo phiên xác định VinFast rồi đếm công ty mẹ qua cụm “công ty đó”; dùng cùng cụm trong một phiên trống dẫn tới yêu cầu làm rõ.

Năm ca tích hợp dịch vụ mới đạt **5/5 trong 285,98 giây** ở lượt tập trung. Các ca kiểm tra hai loại nút chung, tra cứu và đếm nhiều lượt, khám phá từ một đầu mút và tình trạng thời gian chưa xác định. Phép đối chứng so sánh ID nút chung, tập đường, chiều cạnh và liên kết dẫn nguồn với Neo4j. Hai fixture holdout giữ nguyên SHA-256 đã khóa ở Phase 5.4.

**Hồi quy toàn kho ngày 2026-12-06 đạt 446/446 trong 779,54 giây**, gồm 427 ca cũ và 19 ca mới. JUnit ghi 0 thất bại, 0 lỗi thực thi và 0 bỏ qua. Trong lượt này có 20/20 ca sinh câu live (gồm 11 câu phát lại), 14/14 ca tập trung cho dịch vụ và 5/5 ca dịch vụ live. Ca từng thất bại `test_live_parent_and_child_counts_match_independent_reference` đã đạt. Giữ kết quả 10/10 của holdout mới ở Phase 5.4 làm bằng chứng lịch sử. Đợt này chỉ kiểm tra lại dấu vân tay của fixture đó. [Báo cáo JUnit](../results/chatbot_55_57_regression.xml)

Bộ nhớ nằm trong RAM của tiến trình. Dịch vụ hỏi lại khi một tham chiếu có nhiều cách hiểu hoặc khi lượt trước chỉ có kết quả một phần. Truy vấn chức vụ chung chỉ chứng minh các ghi nhận cùng tổ chức trong snapshot. Việc xác nhận hai người làm việc đồng thời cần thêm bằng chứng về nhiệm kỳ.

Kiểm tra thủ công tại thư mục dự án với Neo4j và Ollama cục bộ đang chạy.

~~~powershell
$env:PYTHONUTF8 = '1'
$env:CHATBOT_LIVE_TESTS = '1'
.\.venv\Scripts\python.exe -m vnbizgraph.chatbot.inspect_core --chat 'VinFast là tổ chức nào?' --follow-up 'Có bao nhiêu công ty mẹ của công ty đó?'
.\.venv\Scripts\python.exe -m pytest -q tests/test_chatbot_service.py tests/test_chatbot_service_live.py
~~~

## Phase 6 - Network Analytics

Status: PASS (manual verification)
Implementation completed manually without Codex.

- Nodes: 2662 (841 Person, 1821 Organization).
- Original relationships: 2754.
- Undirected simple edges: 2502.
- Connected components: 231.
- Largest connected component: 1571 nodes.
- LCC coverage: 59.02%.
- Reachable pair fraction: 35.19%.
- Average reachable-pair distance: 4.681750349.
- LCC average distance: 4.702080301.
- LCC diameter: 13.
- Small-world sigma: 1.729193514.
- Louvain communities: 263.
- Modularity: 0.912994225.
- Maximum core number: 3.
- Maximum core members: 4.
- PageRank normalization: PASS.
- Output consistency checks: PASS.
- Synthetic disconnected graph check: PASS.
- Neo4j example shortest-path length: 13.
- No dataset or chatbot modifications.

Artifacts:
- results/network_analysis.json
- results/node_metrics.json
- results/node_metrics.csv
- results/community_membership.jsonl

The previous chatbot regression remains 446/446.
It was not rerun during Phase 6.
Manual analytics checks passed; a dedicated
automated analytics test suite was not added.

## Phase 7 — Backend API Completion

Date: 2026-12-06

Status: PASS — Backend API implementation and functional verification completed.

- Implemented eight FastAPI endpoints.
- Completed OpenAPI response schemas for all eight endpoints.
- Integrated chatbot, session memory, network analytics, entity search, graph explorer and relationship evidence.
- Preserved the existing GraphRAG core and knowledge graph snapshot.
- Request validation: 6/6.
- Chat response validation: 4/4.
- Session memory: 9/9 verification categories.
- Graph explorer extended verification: 5/5.
- Evidence API verification: 4/4.
- Automated API regression: 17/17.
- Combined API and ChatbotService regression: 31/31.
- Dependency consistency check: PASS.

Deliverables:

- src/vnbizgraph/api.py
- src/vnbizgraph/api_models.py
- tests/test_api.py
- docs/API_CONTRACT.md
- docs/openapi.json

Known limitations:

- Local development API without public authentication.
- Session memory is not persistent.
- TestClient dependency deprecation warning is non-blocking.
- Extracted entity quality issues remain scheduled for Phase 8.
- Production load testing and full regression of the entire chatbot suite were not performed in this phase.

Next: Phase 7 — Frontend implementation and end-to-end integration.

## Phase 8.2 — Sửa dữ liệu trước bàn giao (09/12/2026)

Đã xác minh snapshot trên nhánh `main`, từ baseline `4e174eae`. Dấu vân tay nội dung theo importer chuyển từ `9121b006443f3c7d2b7483155599ec6dfba96ecbf7ab4f2cbe9c2dc2fe74a9f8` sang **`7ee9ea08c1ac48d2db3823ab0b90ab3daad636c3e0c4bf6a4021d38119346020`**.

| Chỉ số | Gốc | Phase 8.2 |
| --- | ---: | ---: |
| Nút | 2.662 | 2.640 |
| Person / Organization | 841 / 1.821 | 834 / 1.806 |
| Cạnh / loại quan hệ quan sát được | 2.754 / 20 | 2.731 / 20 |
| Bản ghi chứng cứ | 12.504 | 12.504 |
| Chứng cứ có cạnh tham chiếu | 9.381 | 9.341 |

**Các sửa đổi đã kiểm tra**

- Ở Tâm Sinh Nghĩa, câu nguồn gọi đích danh Ngô Xuân Tiệc là tổng giám đốc và ghi nơi thường trú tại TP.HCM. Đã chuyển cạnh CEO từ Hồ Chí Minh sang người có tên trong câu. Đã loại chức vụ tổng thống, chủ tịch ủy ban và các nút tổ chức sinh ra từ cụm địa danh hoặc tham chiếu mục. [Bản sửa đổi 75589429](https://vi.wikipedia.org/w/index.php?oldid=75589429)
- Bài về Lê Hoàng Diệp Thảo gán hai chức vụ ở TNI King Coffee cho bà. Đã chuyển CEO và chairwoman về bà, giữ dấu thời gian của từng quan sát. Ở Trung Nguyên, đã tách phần mô tả người đồng sáng lập khỏi các chức vụ được câu nguồn gán cho Đặng Lê Nguyên Vũ. [Bản sửa đổi 1106085851](https://en.wikipedia.org/w/index.php?oldid=1106085851)
- Techcombank ghi Hoàng Quang Vinh ở trường sáng lập. SHB ghi Đỗ Quang Vinh ở chức phó tổng giám đốc. Hai quan sát được chuyển khỏi nút ca sĩ Quang Vinh. Ở VinFast, đã gộp hai cách viết tên CFO vào định danh gắn với VinFast, bỏ liên kết theo tên với bài nhà báo. Đã hợp nhất James, James Benjamin và Jim DeLuca nhờ liên kết tên đầy đủ, trường CEO và chú thích ảnh cùng kỳ. [Techcombank](https://vi.wikipedia.org/w/index.php?oldid=75701889) · [CFO VinFast](https://en.wikipedia.org/w/index.php?oldid=1330442155) · [DeLuca tại VinFast](https://en.wikipedia.org/w/index.php?oldid=874764285)
- Tách ba công ty con trong trường của ACB. Tách Sovico Holdings và HDBank thành hai chủ sở hữu VietJet theo câu nguồn. Loại hai cạnh công ty mẹ sinh từ danh sách nhiều cổ đông, giữ quan sát Sovico riêng biệt. Các sửa tên và hợp nhất khác gồm HDBank, Đặng Thị Hoàng Yến, FPT Group, Angkor Dairy, AVG và các cụm lẫn tên hội đồng hoặc chức vụ. [ACB](https://en.wikipedia.org/w/index.php?oldid=1381322909) · [VietJet](https://en.wikipedia.org/w/index.php?oldid=1380186044)
- Thêm Geoff Mackellar đồng sáng lập Emotiv bằng đúng chứng cứ chứa tên ông. Giữ cạnh của Tan Le và phân biệt công ty Emotiv Systems. Riêng với Emotiv, bản sửa dùng hai cơ sở hoạt động tại Hà Nội và TP.HCM ghi trong cùng bản nguồn làm căn cứ phạm vi Việt Nam. Trụ sở chính vẫn được nguồn ghi ở Hoa Kỳ. [Emotiv](https://en.wikipedia.org/w/index.php?oldid=1359502921)

**Dấu vết và tính toàn vẹn.** Thêm 5 ID nút, rút 27 ID, sửa 10 nút giữ ID. Trong 27 ID đã rút có 9 ID được hợp nhất. Thêm 12 ID cạnh, rút 35 ID, sửa 15 cạnh giữ ID. Có 17 thao tác chuyển cạnh nhập chứng cứ vào cạnh đã tồn tại. SHA-256 của toàn bộ tệp chứng cứ giữ nguyên. Có 3.123 chứng cứ ngoài tập cạnh được chấp nhận từ trước, cộng thêm 40 sau khi loại cạnh. Đã đối chiếu cả 40 với nhật ký loại cạnh. Kiểm tra ID duy nhất, ID theo bộ đầu nguồn–loại–đích–năm, nhãn hai đầu, trích dẫn, quan hệ có đầu thuộc phạm vi Việt Nam và nút cô lập đều đạt. [Nhật ký thay đổi và danh sách ID](../results/phase82_remediation.json)

**Định danh và nguồn lịch sử.** Không có `identity_anchor` hay `identity_cautions[].article_entity_id` nào trỏ đến 27 ID vừa rút. Trong 2.098 giá trị `identity_anchor`, 563 là nút hiện hành, 1.477 là quy ước `exact_corporate_name`, 57 là ngữ cảnh trang nguồn và một là ID bài nằm ngoài đồ thị được chấp nhận từ baseline. Bốn cảnh báo trùng bí danh cũng tham chiếu các bài ngoài đồ thị từ trước. Chín `merged_ids` lưu ID vừa hợp nhất. Một `mentions[].anchor` lưu `wp:en:67377` để định vị bài Hồ Chí Minh ở bản sửa đổi 75689330. Các giá trị lịch sử này không tham gia duyệt cạnh.

**Ba cạnh đối chiếu cuối.** Cả ba khớp từng trường với backup. Đã kiểm tra sáu bản ghi chứng cứ liên quan với nội dung và SHA-256 của các bản Wikipedia lưu cục bộ.

| Cạnh | Kết quả |
| --- | --- |
| `edge:9c36feffff3c611a89aa995b` | FPT Software – RWE IT Slovakia. Câu mua lại gọi đối tượng là “IT Business Unit”, bảng cùng bài liệt kê là công ty con. Giữ quan sát năm 2014, để ngỏ phạm vi pháp nhân của thương vụ. [Nguồn](https://en.wikipedia.org/w/index.php?oldid=1263365611) |
| `edge:2e1a798ec128a32615024e8e` | Thegioididong.com xuất hiện trong trường công ty con của MWG qua hai bản sửa đổi. Bài riêng gọi đây là thương hiệu. Giữ hai ID và hoãn kết luận về quan hệ pháp nhân. [Trường công ty con](https://vi.wikipedia.org/w/index.php?oldid=75642146) · [Bài riêng](https://vi.wikipedia.org/w/index.php?oldid=75652906) |
| `edge:0237cfcc951fba7db4db2d39` | MobiFone – Grundig. Một infobox lưu trữ ghi đích danh Grundig ở trường parent. Các mốc khác ghi chủ thể khác. Giữ quan sát lưu trữ, chưa xác nhận sở hữu thực tế hay hiệu lực hiện tại. [Bản lưu trữ](https://en.wikipedia.org/w/index.php?oldid=1259669104) · [Bản muộn hơn](https://en.wikipedia.org/w/index.php?oldid=1359597058) |

Nguồn Techcombank chỉ ghi tên công ty quản lý nợ như trong snapshot nên chưa mở rộng tên pháp lý. Cạnh sáng lập công ty truyền hình miền Nam gán cho Hồ Chí Minh đã loại. Câu nguồn nhắc hai đài, định danh pháp nhân lịch sử để thêm cạnh thay thế còn bỏ ngỏ. Kết quả benchmark, replay trích xuất, `results/metrics.json` và kiểm toán toàn tập của baseline là hồ sơ của bản gốc. Hồi quy cuối do người vận hành thực hiện. Độ chính xác độc lập của revision mới chưa được đo.

**Neo4j và analytics.** Hai lần nhập qua importer cho cùng kết quả. Lượt kiểm tra chỉ đọc cuối đã so tên, bí danh, nhãn, ID và hướng từng cạnh, năm, trạng thái và nội dung chứng cứ nhúng. Schema xuất, báo cáo import, JSON analytics, bảng CSV và phân cộng đồng khớp snapshot. Phép chiếu vô hướng có 2.482 cạnh đơn, 229 thành phần, thành phần lớn nhất 1.562 nút, khoảng cách trung bình trong thành phần này 4,704 và đường kính 13. Louvain có 260 cộng đồng, modularity 0,912757. Core lớn nhất bằng 3, sigma của phép đối chứng small-world bằng 2,027828. Tổng PageRank đạt kiểm tra chuẩn hóa. [Kết quả import](../results/neo4j_verification.json) · [Phân tích mạng](../results/network_analysis.json)

**Tệp bàn giao.** Quy tắc và công cụ nằm ở `scripts/phase82_rules.py`, `scripts/remediate_phase82.py` và `scripts/verify_phase82_runtime.py`. Các tệp dữ liệu cập nhật là `data/processed/{nodes,edges}.{jsonl,csv}`. Trong `results/` có nhật ký Phase 8.2, `neo4j_verification.json`, `chatbot_schema.json`, `network_analysis.json`, `node_metrics.{json,csv}`, `community_membership.jsonl` và ba hình trong `figures/`. Backup chứa đủ sáu tệp JSONL/CSV gốc, kiểm lại SHA-256 đạt 6/6. [Manifest backup cục bộ](../checkpoints/phase82-backend-baseline-474/sha256.json)

**Kiểm thử.** Phiên bản cuối của `tests/test_phase82_remediation.py` có SHA-256 `fdd5ac7c7a98dbe1b34b70bb268b7483284b8a2a6ccac70e45bb1488627435df`. Pytest đạt **11 passed, 0 failed, 0 skipped** trong 0,38 giây. Đã phát lại remediation từ backup với cùng hash đầu ra. Kiểm tra thủ công chỉ đọc dữ liệu bằng PowerShell từ thư mục dự án, với Neo4j đang chạy.

~~~powershell
Set-Location F:\Project\ptmxh
.\.venv\Scripts\python.exe -m scripts.remediate_phase82 --verify
.\.venv\Scripts\python.exe -m scripts.verify_phase82_runtime
.\.venv\Scripts\python.exe -m pytest -q tests/test_phase82_remediation.py --basetemp=.pytest_cache/phase82-manual
~~~



## Phase 8.2.1 và bàn giao ứng dụng Windows — 09/12/2026

### Snapshot và chứng cứ

| Chỉ tiêu | Baseline | Phase 8.2 | Phase 8.2.1 |
|---|---:|---:|---:|
| Nút / cạnh / loại quan hệ | 2.662 / 2.754 / 20 | 2.640 / 2.731 / 20 | 2.640 / 2.731 / 20 |
| Cá nhân / tổ chức | 841 / 1.821 | 834 / 1.806 | 834 / 1.806 |
| Bản ghi chứng cứ | 12.504 | 12.504 | 12.530 |
| ID chứng cứ được nhiều cạnh dùng chung | 0 | 19 | 0 |

Trong 8.2.1 có 9.367 ID được cạnh sử dụng và 3.163 bản ghi lưu trữ. Mười chín bản ghi nguồn liên quan đến chín cạnh. Đã tạo 14 liên kết cho ACB, 10 cho VietJet, 1 cho King Coffee và 1 cho Emotiv. Khi cạnh gốc còn sử dụng chứng cứ, nó giữ ID gốc. Nếu cạnh đó đã nghỉ dùng, cạnh có ID nhỏ nhất theo thứ tự từ điển giữ ID. Các liên kết bổ sung có ID tính từ ID nguồn và cạnh, giữ nguyên toàn bộ nội dung, phiên bản, thời gian và trỏ lại `source_evidence_id`. Đếm nguồn độc lập cần đối chiếu bài và bản sửa đổi.

Đã kiểm tra SHA-256 của 6/6 tệp baseline và 7/7 tệp trong checkpoint 8.2 gồm ba cặp JSONL/CSV và báo cáo. Khi phát lại từ baseline, cả sáu tệp xuất và báo cáo đều trùng từng byte với lượt trước. Toàn bộ 12.504 bản ghi cũ giữ thứ tự và nội dung. Đối chiếu từng cạnh với phiên bản 8.2 xác nhận hướng, đầu mút, loại, năm, thuộc tính thời gian và các trường khác đều khớp sau khi quy ID dẫn xuất về ID nguồn. [26 ánh xạ trong `binding_mappings`](../results/phase82_remediation.json) · [Checkpoint 8.2](../checkpoints/phase82-pre-bindings/sha256.json) · [Checkpoint baseline](../checkpoints/phase82-backend-baseline-474/sha256.json)

**Mã snapshot 8.2.1** `e9f449833b83ec83148811f1703c2ec4f0799719d5c87b1099e8f2bd1b38eeb3`. Hai lượt import cùng mã. Đã tái tạo analytics và chạy `scripts.verify_phase82_runtime` qua Neo4j ở chế độ chỉ đọc. Dữ liệu nhúng theo cạnh, schema, kết quả import, JSON/CSV theo nút và phân cộng đồng khớp. Phép chiếu có 2.482 cạnh đơn, 229 thành phần và 260 cộng đồng. Toàn bộ bảng chỉ số từng nút có cùng SHA-256 chuẩn hóa như Phase 8.2 (`680d4d27cc59eafd3268e105f4dbf6dc4d5b614876951b66cdb3d6e0ed501e53`). [Báo cáo Neo4j](../results/neo4j_verification.json) · [Analytics](../results/network_analysis.json)

### Kiểm thử và nghiệm thu live

Ba mô-đun pytest chạy với `--basetemp=.pytest_cache/phase821-focused` gồm `test_phase82_remediation.py`, `test_chatbot_answers.py`, `test_chatbot_evidence.py`. Kết quả **75 passed, 0 failed, 0 skipped**. Đã đối chiếu trực tiếp cả bốn cặp vị trí byte và ID trong test chứng cứ live. Khi câu hỏi không có ràng buộc thời gian và nguồn bị loại vì ID dùng chung, chẩn đoán trả về thiếu chứng cứ và giải thích xung đột liên kết.

Bộ chọn chứng cứ thật lấy đủ **47/47 cặp cạnh–ID trên 9/9 cạnh**, không có lỗi liên kết. Kết quả dưới đây ghi riêng câu hỏi qua Ollama `qwen3:4b-instruct` và nguồn đã đối chiếu trong Neo4j.

| Ca | Truy xuất và chứng cứ | Diễn giải của chatbot |
|---|---|---|
| Emotiv | 2 đường sáng lập được hỗ trợ, đóng gói và trả lời, 2 ID dẫn nguồn | Ghi đúng Geoff Mackellar và Lê Thị Thái Tần |
| ACB | 3 đường công ty con có đủ nguồn | Ghi đúng ACB Leasing, ACB Securities và ACB Real Estate |
| VietJet | Neo4j và bộ chọn chứng cứ xác nhận HDBank và Sovico Holdings, phân biệt được liên kết trên hai cạnh `OWNS` | “Những tổ chức nào sở hữu VietJet Air?” trả về yêu cầu làm rõ, chưa lập truy vấn. Nguồn là quan sát lưu trữ |
| King Coffee | Đúng thực thể King Coffee, cạnh sáng lập và CEO có hai ID dẫn nguồn riêng | Trả Lê Hoàng Diệp Thảo với lưu ý đoạn trích dùng đại từ; câu hỏi CEO hiện nay trả thiếu chứng cứ thời gian. Với thực thể riêng TNI King Coffee, câu hỏi sáng lập trả rỗng và câu hỏi CEO hiện nay có dẫn nguồn kèm bảo lưu |
| BHD | 2/2 đường sáng lập có dẫn nguồn | Trả Ngô Thị Bích Hạnh và Nguyễn Phan Quang Bình |
| Bách Hóa Xanh | 5/5 đường hai bước có dẫn nguồn; 6 cạnh được trích dẫn, dùng chung bước công ty mẹ | Trả Tập đoàn Thế Giới Di Động và năm người sáng lập theo đồ thị |

### Bản phát hành và tính di động

Thư mục bàn giao là `F:\Project\ptmxh-release`. Cơ chế đóng gói sử dụng 126 đường dẫn tường minh, 8 tài nguyên theo manifest Vite và 1 tệp kiểm kê, tổng cộng **135 tệp, 20.057.409 byte**. Đã chạy chế độ chuẩn bị và `--verify-only`, so từng SHA-256 với mã nguồn. SHA-256 của chính `release-sha256.json` là `f942c400fc0d8e8abe287fc39e94bc3eebeff6ca29bc751fa5773027b5a5202a`. Kiểm tra toàn bộ gói không tìm thấy đường dẫn cài đặt của repository hoặc tài khoản phát triển.

Đã sửa cách launcher truyền đường dẫn cho Java và khai báo thư mục dữ liệu trong cấu hình Neo4j sau khi phát hiện ký tự tiếng Việt bị biến đổi trên Windows. Bản đóng gói cùng manifest đã được thử ở thư mục chứa dấu và khoảng trắng bằng runtime và các gói đã cài trên máy phát triển. Neo4j 5.26.33 thử nghiệm dùng riêng cổng 27687/27474. Database ban đầu có 0 nút, đã nhập đủ snapshot và kiểm tra schema bằng mã của bản release. Đã xác minh vị trí các thư mục database/transaction, nguồn module Python, nội dung ba trang SPA, các asset trong manifest, OpenAPI và hai API analytics. Đã dừng tiến trình thử và Neo4j do phiên này mở. Các cổng web/Neo4j đã đóng, trạng thái launcher là `{}`, Ollama có sẵn vẫn lắng nghe trên 11434.

Người vận hành đã nghiệm thu typecheck, lint (0 lỗi/cảnh báo), Vitest (27/27), build production, pip check, cú pháp và vòng đời launcher trước điều chỉnh đường dẫn. Lượt này kiểm tra trực tiếp thay đổi đường dẫn. Việc cài từ đầu trên máy Windows sạch, hồi quy toàn backend và xuất bản vẫn thuộc bước nghiệm thu của người vận hành. [Hướng dẫn sử dụng](../README.md) · [Danh sách đóng gói](../scripts/release-files.txt)

### Lệnh hồi quy toàn backend dành cho người vận hành

Từ máy phát triển, dùng cửa sổ PowerShell riêng. Lệnh sau chạy toàn bộ thư mục tests với Neo4j và Ollama thật. Thư mục tạm mới tránh ghi đè biên bản cũ. Mã thoát pytest và số pass/fail/skip dùng làm kết quả hồi quy phát hành.

~~~powershell
Set-Location 'F:\Project\ptmxh'
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\Run.ps1 -NoBrowser
if ($LASTEXITCODE -ne 0) { throw 'Run.ps1 failed' }
try {
    $env:CHATBOT_LIVE_TESTS = '1'
    $runId = Get-Date -Format 'yyyyMMdd-HHmmss'
    .\.venv\Scripts\python.exe -m pytest -q tests --tb=short -ra "--basetemp=.pytest_cache/phase821-full-$runId"
    if ($LASTEXITCODE -ne 0) { throw "pytest exit $LASTEXITCODE" }
} finally {
    Remove-Item Env:CHATBOT_LIVE_TESTS -ErrorAction SilentlyContinue
    powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\Stop.ps1
}
~~~

### Nghiệm thu bản đóng gói trên máy đích

1. Tại repo, chạy lệnh dưới đây trước khi chuyển giao. Trên máy đích, sao chép toàn bộ gói vào một thư mục có quyền ghi. Kiểm manifest trước lần Setup đầu tiên vì Setup sẽ tạo thêm tệp và build giao diện.

~~~powershell
Set-Location 'F:\Project\ptmxh'
.\.venv\Scripts\python.exe scripts\prepare_app_release.py --verify-only --output 'F:\Project\ptmxh-release'
~~~

2. Trong thư mục bản sao trên máy đích, kiểm hash manifest và từng tệp như sau.

~~~powershell
$expected = 'F942C400FC0D8E8ABE287FC39E94BC3EEBEFF6CA29BC751FA5773027B5A5202A'
if ((Get-FileHash -LiteralPath 'release-sha256.json').Hash -ne $expected) { throw 'Manifest mismatch' }
$files = Get-Content -Raw -Encoding UTF8 -LiteralPath 'release-sha256.json' | ConvertFrom-Json
foreach ($file in $files.PSObject.Properties) {
    if ((Get-FileHash -LiteralPath $file.Name).Hash -ne $file.Value) { throw $file.Name }
}
~~~

3. Chuẩn bị Python, Node, Java, Neo4j và Ollama theo README. Dùng database trống riêng và các cổng mặc định. Chạy từ thư mục bản sao.

~~~powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\Setup.ps1
if ($LASTEXITCODE -ne 0) { throw 'Setup.ps1 failed' }
.\Start.bat
(Invoke-RestMethod 'http://127.0.0.1:8000/api/health').status
~~~

4. Xác nhận health là `ready`. Hỏi “Ai là nhà sáng lập Emotiv?”, kiểm hai tên và mở hai dẫn nguồn. Hỏi câu Bách Hóa Xanh ở bảng trên và kiểm bước công ty mẹ. Trong Explorer, chọn một cạnh để đọc nguồn và thời gian. Trong Analytics, kiểm 2.640 nút, 2.731 cạnh và 260 cộng đồng. Sau đó chạy `powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\Stop.ps1`.

### Đề xuất staging và commit sau nghiệm thu

Từ repo trên nhánh main, kiểm tra danh sách stage sẵn có trước. Nếu có thay đổi đã stage từ trước, người vận hành cần xem chúng trước khi lập commit. Danh sách frontend lấy từ cây mã nguồn giao diện chính thức, tránh đưa cache, build cục bộ và kết quả benchmark vào commit. Các CSV dữ liệu có thể tái tạo bằng script, tuân theo quy tắc bỏ qua hiện hành. Bản build đi trong gói phát hành.

~~~powershell
Set-Location 'F:\Project\ptmxh'
git status --short --branch
git diff --cached --name-status
$paths = @(
  '.gitignore','README.md','docs/PROGRESS.md','requirements.txt','requirements.lock.txt',
  'Setup.ps1','Run.ps1','Stop.ps1','Start.bat',
  'scripts/launcher.py','scripts/windows_process.py','scripts/prepare_app_release.py','scripts/release-files.txt',
  'scripts/phase82_rules.py','scripts/remediate_phase82.py','scripts/verify_phase82_runtime.py',
  'src/vnbizgraph/web.py','src/vnbizgraph/chatbot/answers.py',
  'tests/test_phase82_remediation.py','tests/test_chatbot_answers.py','tests/test_chatbot_evidence_live.py',
  'data/processed/nodes.jsonl','data/processed/edges.jsonl','data/processed/evidence.jsonl',
  'results/phase82_remediation.json','results/chatbot_schema.json','results/neo4j_verification.json',
  'results/network_analysis.json','results/node_metrics.csv','results/node_metrics.json','results/community_membership.jsonl',
  'results/figures/largest_component.png','results/figures/relation_distribution.png','results/figures/top_degree.png'
)
$frontend = @(git ls-tree -r --name-only 873751f -- frontend)
if ($LASTEXITCODE -ne 0 -or $frontend.Count -eq 0) { throw 'Frontend tree unavailable' }
git add -- @paths @frontend
if ($LASTEXITCODE -ne 0) { throw 'Staging failed' }
git diff --cached --check
git diff --cached --name-status
git diff --cached --stat
~~~

Sau khi xem diff đã stage và chấp nhận kết quả hồi quy, lệnh commit đề xuất là `git commit -m "Fix relationship evidence bindings and prepare the Windows application release"`.

## Final release acceptance - 2026-12-09

- Application regression: 488/488 passed, with live tests enabled.
- Historical semantic evaluator: 29/29 passed separately against the verified original snapshot.
- Frontend regression: 27/27 passed.
- Launcher startup, warm start and shutdown verified on the development machine.
- Launcher path normalization hotfix applied and startup reverified.
- Final snapshot: e9f449833b83ec83148811f1703c2ec4f0799719d5c87b1099e8f2bd1b38eeb3
- Final release: ptmxh-release-final
- Release inventory: 135 files, 20057368 bytes.
- Release SHA-256 verification: PASS.
- Final manifest SHA-256: 24AB7BDDE29F493DE8D1A45D76FF1F482BEF5FD3180D1BF76795838E5DEF8124

The final manifest supersedes the previous release manifest.

Fresh Windows installation and local runtime paths containing Unicode characters after the launcher hotfix remain unverified.

## 15/12/2026 — VN BizGraph v2.0 · Question Understanding

**CONDITIONAL PASS** trên tập phát triển khóa 48 ca. Đã sửa cách hiểu quan hệ tiếng Việt, phân biệt đếm và liệt kê, tên riêng, thời gian, đại từ, câu làm rõ và đường nhiều bước có loại lặp. Planner và compiler hỗ trợ chiều đối xứng có kiểm tra riêng cho CODESHARES_WITH. Không đổi dữ liệu, schema Neo4j, analytics, provider, frontend hoặc release.

- Trên cùng snapshot 8.2.1 và cấu hình Qwen, khớp đủ ngữ nghĩa tăng 22 → 45/48, truy xuất hoặc dừng đúng 23 → 46/48 và đầu cuối 18 → 41/48. Không mất ca từng đạt đầu cuối. Trung vị 5,31 → 6,14 giây. Số request hiểu / sinh câu là 48 / 16 → 49 / 38.
- Live ổn định 4 → 21/21 ở bản sửa đầu. Phát lại 24 draft qua mã cuối giữ nguyên 21/21 cách hiểu lượt cuối. Hồi quy live 514/514 trước các chỉnh sửa sau. Mã cuối đạt 450 ngoại tuyến, 73 live không bật trong lần đó, 35/35 kiểm thử tập trung. Evaluator lịch sử 29/29 trên tệp đúng hash.
- Hai đối chứng Emotiv khác snapshot nên evaluator once trả mã 2, giữ đủ hai dòng lỗi và chạy riêng hai chẩn đoán. Bốn câu còn chờ duyệt diễn đạt, một định nghĩa tổng bậc chưa quan sát được. Chưa có holdout độc lập đã khóa. Dừng tại đánh giá và sửa Question Understanding.

[Báo cáo kỹ thuật, danh mục tệp và lệnh kiểm tra](SEMANTIC_V2_MILESTONE.md) · [Baseline](../results/semantic_v2_baseline.json) · [Bản cuối](../results/semantic_v2_revised.json) · [So sánh](../results/semantic_v2_revised_comparison.json)

## 15/12/2026 — Nghiệm thu cuối Question Understanding trên 16K

**Đạt kỹ thuật trong phạm vi đã kiểm tra. Holdout độc lập còn chờ.** Sửa mất điều kiện thời gian, xung đột giữa tra cứu hồ sơ và duyệt quan hệ, đổi phạm vi theo lượt và hợp đồng bậc. Giữ nguyên model, dữ liệu, analytics, API và Answer Generation.

- Backend 599/599, gồm 74 live, không bỏ qua. Evaluator lịch sử 29/29 trên năm tệp đúng SHA-256. Snapshot hiện hành 2.640 nút, 2.731 quan hệ, 260 cộng đồng khớp trước và sau khi đo.
- Development khóa 48 ca giữ 45 khớp đủ ngữ nghĩa, 46 truy xuất hoặc dừng đúng, 42 đầu cuối. Không thực thi kế hoạch sai trong lượt đo. Giữ nguyên hai đối chứng Emotiv lệch snapshot, một thiếu trường ở adapter chấm và ba câu cần duyệt diễn đạt. Chưa có bộ 32 ca độc lập được khóa.
- [Báo cáo và danh mục tệp](QU_FINAL_ACCEPTANCE.md) · [Hợp đồng tích hợp](QU_INTEGRATION_CONTRACT.md) · [Số liệu](../results/qu_verified_metrics.json) · [Hồi quy](../results/qu_verified_backend.xml). Dừng tại nghiệm thu, chưa tích hợp hay phát hành.


## 15/12/2026 — Milestone 9.6 · Nghiệm thu tích hợp đa provider

Ollama 16K và hợp đồng đa provider trên mock đạt nghiệm thu kỹ thuật. Backend 668/668, giữ đủ 599 ca gốc gồm 74 live. Evaluator lịch sử 29/29. Development giữ 45/48 ngữ nghĩa, 46/48 truy xuất hoặc dừng đúng, 42/48 đầu cuối, 0/43 kế hoạch sai đã biên dịch. Hai đối chứng lệch snapshot giữ nguyên. Remote thật và holdout độc lập còn chờ. Merge trên integration/v2 đã giải quyết xung đột, chưa commit. Dừng tại [báo cáo nghiệm thu 9.6](MILESTONE_9_6_ACCEPTANCE.md).

## 15/12/2026 — Milestone 9.8 · Tích hợp Answer Generation

Đã ghép 3f3cbaf vào integration/v2 trên nền 16d67a3. Đã xử lý xung đột, chưa commit. Backend 691/691 gồm 74 live, lịch sử 29/29, frontend 28/28 và build đạt. Development giữ 45/48 ngữ nghĩa, 46/48 truy xuất và 42/48 đầu cuối. Hai đối chứng Emotiv vẫn lệch snapshot.

Sáu demo khớp đối chứng, 26/26 phát biểu về cạnh khớp nguồn. Rubric gốc 4/12 ở cả hai bản, kiểm tra bổ sung 14/15. Q10 còn lỗi xác thực QU. Analytics snapshot chỉ bật tường minh. Remote thật và holdout độc lập còn chờ. Dừng tại [nghiệm thu kỹ thuật 9.8](MILESTONE_9_8_ACCEPTANCE.md).

## 16/12/2026 — Milestone 9.10 · Remote và context 128K

**Đã hoàn tất kiểm chứng, đạt có điều kiện.** Sau khi được phép gửi dữ liệu thử công khai, đã xác minh `gpt-6-luna` của OpenAI qua OpenCode Go trên 15/15 phản hồi. Smoke test 131.072 với Neo4j thật đạt 8/10 lượt, trung vị 3,18 giây. 10 POST QU, 5 POST AG hợp lệ, 10/10 lượt trích dẫn khớp bản lưu. Web hiển thị đủ hai nhà sáng lập và hai nguồn. Một câu đường đi yêu cầu làm rõ, một câu analytics lỗi xác thực QU. Cạnh công ty mẹ của The Society Management khớp đích liên kết wiki nhưng khác tên hiển thị, cần lưu ý khi diễn giải.

Trần remote 131.072 dựa trên giới hạn endpoint công bố. QU và AG đã nhận lần lượt 17.518 và 17.667 token vào. Chưa đo sát 128K. Chưa xác minh tổng tham số, chỉ thử nghiệm. Local giữ 16.384. Kiểm thử tập trung 92/92. Dừng tại [báo cáo 9.10](MILESTONE_9_10_ACCEPTANCE.md) và [số liệu](../results/milestone_9_10.json).

## 16/12/2026 — Milestone 9.11 · So sánh model trên development 16K

Đã xác minh và dùng lại Qwen 9.8, chạy đúng một lượt GPT-6 Luna qua OpenCode Go. Giữ 48 ID gồm SD001 và SD042 lệch đối chứng Emotiv, 46 ca quan sát chung. Theo thứ tự Qwen / Luna, khớp ngữ nghĩa 45 / 44, truy xuất hoặc dừng đúng 46 / 46, đầu cuối 42 / 41. SD011 khác nhãn đích dù trả cùng sự kiện. Mỗi bản khớp 60/60 trích dẫn và 52/52 đường đã truy xuất. Trung vị đầu cuối 5,487 / 4,195 giây. Remote 87 POST, ước tính 0,01535 USD quy đổi.

Chưa xác minh Luna ≤9B. Chưa đánh giá holdout hoặc độ ổn định. Không sửa pipeline, scorer, fixture, snapshot hay cấu hình runtime. Dừng tại [báo cáo 9.11](MILESTONE_9_11_MODEL_COMPARISON.md) cùng [lượt remote](../results/mp911_remote_development.json), [so sánh](../results/mp911_comparison.json), [phân tích lỗi](../results/mp911_error_analysis.json) và [hiệu năng](../results/mp911_performance.json).

## 16/12/2026 — Milestone 9.12 · Kiểm toán kiến trúc GraphRAG

Đã hoàn tất [kiểm toán](MILESTONE_9_12_ARCHITECTURE_AUDIT.md), [kiểm kê 39 nhóm quy tắc](GRAPH_RAG_RULE_INVENTORY.md) và [đối chiếu 48 ca cùng 9 nhóm kiểm tra ngoại tuyến](../results/architecture_audit_912.json). Trên 46 cặp quan sát, Qwen được sửa khớp 23 ca, Luna 14 ca. Không thấy khớp thành lệch trên 10 trường đã chấm. Có 19 cặp khác QU nhưng 46/46 bản ghi kế hoạch giống nhau trên bốn trường lưu. SD011 khác nhãn dùng để lọc. Đã tái hiện giới hạn nhận diện đường đi và phạm vi metric LCC.

Không chạy lại benchmark, gọi model hay thay đổi pipeline, đối chứng hoặc dữ liệu. Chưa đánh giá holdout. Dừng ở 9.12, chờ phê duyệt [đề xuất 9.13](MILESTONE_9_13_REMEDIATION_PLAN.md) cho đường đi, metric và nhãn đích.

## 16/12/2026 — Milestone 9.13 · Khắc phục ngữ nghĩa và analytics

**CONDITIONAL PASS.** Đã sửa nhận diện đường có giới hạn, phân biệt metric với phạm vi liên thông, suy nhãn đích theo vai trò và thêm truy vết tùy chọn. Hồi quy chẩn đoán 13 → 49/49. Backend 765/765 gồm đủ 691 ca cũ, lịch sử 29/29. Hai câu lỗi 9.10 đạt trên Qwen local. Phát lại 46 draft mỗi bên giữ Qwen 45 và đưa Luna 44 → 45 exact, không gọi remote.

Một lượt development Qwen 4B 16K giữ 45/48 ngữ nghĩa, 46/48 truy xuất, 42/48 đầu cuối, 60/60 trích dẫn và không có kế hoạch sai đã chạy. Hai đối chứng Emotiv vẫn lệch. Trung vị tăng 5,487 → 7,703 giây, tập trung ở AG. Chưa đo holdout. Dừng ở [nghiệm thu 9.13](MILESTONE_9_13_ACCEPTANCE.md) cùng [so sánh](../results/remediation_913_comparison.json) và [chẩn đoán](../results/remediation_913_diagnostics.json).

## 17/12/2026 · Milestone 9.14 · Chất lượng và hiệu năng sinh câu trả lời

**CONDITIONAL PASS.** Dịch vụ dựng trực tiếp câu đơn và đường có kiểu từ chứng cứ, giữ lựa chọn cách diễn đạt bằng model cho đường mở đủ điều kiện. Đã kiểm tra chiều, thời gian, nguồn, gộp bước chung và giới hạn hiển thị. Backend live 784/784 gồm đủ 765 ca cũ, evaluator lịch sử 29/29, frontend 28/28, typecheck và build đạt.

Một lượt development Qwen 4B 16K giữ 45/48 ngữ nghĩa, 46/48 truy xuất, 42/48 đầu cuối, 60/60 trích dẫn, không chạy kế hoạch sai. Trung vị 7,703 → 3,313 giây, P95 13,554 → 6,195 giây, tổng số gọi model 87 → 49. Hai đối chứng Emotiv vẫn lệch. Chưa đo holdout, chưa chấm mù ngôn ngữ. Dừng ở [nghiệm thu 9.14](MILESTONE_9_14_ACCEPTANCE.md) cùng [hiệu năng](../results/ag914_performance.json), [chứng cứ](../results/ag914_grounding.json) và [chất lượng](../results/ag914_quality_comparison.json). Bước tiếp theo là tích hợp Entity Profile hiện có của đồng đội rồi nghiệm thu hệ thống. Chưa tiến hành tích hợp.

## 17/12/2026 · Milestone 9.15 · Entity Profile và nghiệm thu hệ thống

**CONDITIONAL PASS.** Tích hợp chọn lọc f003039 và b2dac17 của Trần Tùng trên nền c2f57c7. Giữ lock rapidfuzz 3.14.6 và toàn bộ hợp đồng chat. Backend 788/788, lịch sử 29/29, frontend 28/28, typecheck và build đạt. Năm hồ sơ khớp Neo4j và analytics, 40 đường minh họa đúng, 7/7 nguồn qua API chat. Đã thử trình duyệt và dừng, khởi động lại web riêng. Hash dữ liệu không đổi.

Dùng lại development 9.14 theo đối chiếu mã và runtime. Holdout 32 câu **PENDING**. Xếp hạng trong chat mặc định chưa bật và cần kiểm tra nguồn khi đọc tổng quan AI. Xem [nghiệm thu](MILESTONE_9_15_FINAL_ACCEPTANCE.md), [ma trận yêu cầu](ACADEMIC_REQUIREMENT_MATRIX.md) và [kết quả](../results/integration_915_system.json). Dừng ở mốc tích hợp cục bộ, chưa phát hành.
