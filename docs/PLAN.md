# Technical Implementation Plan

Requirements reference: docs/REQUIREMENTS.md
Current state: docs/PROGRESS.md
Architecture: docs/ARCHITECTURE.md
Decisions: docs/DECISIONS.md

## Phase 1 - Environment and SLM Setup [DONE]

- Existing Python environment.
- Ollama and Qwen3-4B.
- Local inference and API verification.

## Phase 2 - Knowledge Graph Inspection [DONE]

- Verify Neo4j connectivity.
- Verify graph counts.
- Inspect actual labels, properties and edge directions.

## Phase 3 - Integration and Harness [DONE]

- Install chatbot dependencies. [DONE]
- Export Neo4j schema. [DONE]
- Test Python-to-Ollama integration. [DONE]
- Test Python-to-Neo4j integration. [DONE]
- Verify end-to-end 2-hop prototype. [DONE]
- Initialize project harness. [DONE]
- Confirm harness files are readable. [DONE]

## Phase 4 - Chatbot Core [DONE]

### 4.1 Configuration and Model Adapter [DONE]

Implement:
- Configuration manager.
- Provider-independent model interface.
- Ollama adapter.
- Model factory.
- Neo4j connection manager.

Support:
- Configurable provider and model name.
- Text and structured JSON generation.
- Health checks.
- Timeouts and bounded retries.
- Parameterized predefined read queries.
- Correct driver lifecycle.

Preserve existing configuration conventions.
Do not overwrite .env or change the data pipeline.

Run targeted unit tests and live integration tests.

### 4.2 Schema Manager

- Load and compact the exported graph schema.
- Support live schema verification.
- Preserve actual relationship semantics.
- Avoid sending redundant schema details to the SLM.

### 4.3 Question Understanding

- Vietnamese question interpretation.
- Intent classification.
- Structured output validation.
- Entity mention and hop requirement extraction.

### 4.4 Entity Linking

- Resolve names, aliases and entity IDs.
- Support Vietnamese text normalization.
- Handle ambiguous and missing entities.

### 4.5 Query Planning

- Structured query plans.
- Parameterized Cypher templates.
- Bounded graph retrieval.

### 4.6 Controlled Text2Cypher

- Validate labels, properties and relationship types.
- Compile allowlisted structured queries.
- Reject unsupported or destructive operations.
- Keep arbitrary generated Cypher execution disabled
  until suitable security enforcement exists.

### 4.7 Core Functional Tests

- Verify the modules work together.
- Test valid, ambiguous and unsupported questions.

## Phase 5 - GraphRAG and Multi-hop [DONE]

5.1 Graph retrieval.
5.2 One-hop and multi-hop traversal.
5.3 Shortest paths and path ranking.
5.4 Evidence retrieval.
Theo phạm vi chủ dự án duyệt ngày 2026-12-06, Phase 5.5–5.7 là một đợt gộp gồm sửa lỗi đếm còn lại, bộ nhớ phiên, tuần tự hóa đồ thị cho giao diện tương lai và dịch vụ chatbot đầu cuối. Dịch vụ dùng lại kiểm chứng thời gian và sinh câu đã triển khai. Mục tuần tự hóa trước đây mang số 5.8 được bàn giao trong đợt này. Dừng sau Phase 5.7.

Support configurable bounded traversal up to 4 hops.

Return actual nodes, edges and evidence.
Do not invent missing relationships.

## Phase 6 - Social Network Analysis [DONE - MANUAL VERIFICATION]

6.1 Inspect and reuse existing analysis code.
6.2 Define graph projections and edge semantics.
6.3 Connected component analysis.
6.4 Average shortest path and small-world analysis.
6.5 PageRank.
6.6 Community detection.
6.7 K-core decomposition.
6.8 Identify central nodes within communities.
6.9 Export reproducible analysis results.
6.10 Integrate analytics into chatbot functionality. [DEFERRED - OPTIONAL]

Small-world analysis must:
- Report disconnected components.
- Define the graph projection.
- Compute average shortest path on the largest
  connected component or a justified connected graph.
- Compare path length and clustering coefficient
  with an appropriate random graph baseline.
- Avoid claiming small-world properties from
  short path length alone.

Document PageRank direction, edge filters,
community parameters and random seeds.

Analyze potential distortion from shared hubs,
including stock exchanges.

Interpret centrality as a network measure,
not proof of real-world economic influence.

## Phase 7 - Application Development [NEXT]

7.1 FastAPI backend.
7.2 Chatbot service and API.
7.3 Graph and analytics API.
7.4 User interface.
7.5 Interactive graph visualization.
7.6 Social network analytics dashboard.
7.7 Evidence and source panel.
7.8 Error and empty-result handling.
7.9 End-to-end application integration.

Required UI components:
- Vietnamese chatbot.
- Multi-hop graph paths.
- Graph statistics.
- PageRank visualization.
- Communities and network cores.
- Evidence and sources.

Use actual computed results.

## Phase 8 - Data Quality and Product Validation

8.1 Audit existing entity recognition pipeline.
8.2 Audit existing relationship extraction pipeline.
8.3 Review coverage and earlier dataset targets.
8.4 Define independent graph quality evaluation.
8.5 Evaluate sampled graph assertions.
8.6 Record actual precision and limitations.
8.7 Run functional application tests.
8.8 Verify technical rubric coverage.
8.9 Provide technical handover and run instructions.

Data quality audits may begin before Phase 8.
If graph data changes, refresh schema and analytics
against the final selected snapshot.

Do not invent evaluation labels or results.
Any additional data collection or regeneration
requires an explicitly authorized task.

## Completion

The technical project ends after Phase 8.

Do not create academic reports, slides
or oral defense materials.

Implement only the requested phase or subphase.
Update PROGRESS.md after verified completion.

