# Technical Decisions

## ADR-001 - Application

Build a Vietnamese business Knowledge Graph QA chatbot.

Reason:
Direct alignment with the selected assignment option.

## ADR-002 - Language Model

Use Qwen3-4B through Ollama as the default SLM.

Reason:
Meets the <= 9B constraint and passed
the initial integration prototype.

General accuracy remains unverified.
Keep the model replaceable.

## ADR-003 - Graph Database

Reuse the existing Neo4j database.

Do not rebuild the database or crawl data
as part of normal chatbot development.

## ADR-004 - Retrieval

Use GraphRAG, structured query plans,
parameterized templates and bounded traversal.

Arbitrary generated Cypher remains disabled.

## ADR-005 - Separation of Responsibilities

SLM: language understanding and answer generation.
Neo4j: graph retrieval and traversal.
Analytics modules: numerical graph calculations.

## ADR-006 - Repository

Keep chatbot development inside the existing project.

Preserve raw data and existing pipeline functionality.

## ADR-007 - Analytics

Integrate small-world analysis, PageRank,
community detection and network cores
into the chatbot and supporting dashboard.

## ADR-008 - Application Stack

Provisional stack:
Python, FastAPI, Streamlit, PyVis,
Neo4j, Ollama and NetworkX.

Revise the frontend choice only when justified
by usability or implementation requirements.

## ADR-009 - Data Integrity

Never fabricate graph relationships,
evidence, metrics or evaluation results.

Document data coverage and quality limitations.

## ADR-010 - Development Workflow

Use a lightweight harness.

Implement one authorized subphase at a time.
Run targeted tests.
Update progress after verification.
Do not automatically continue to the next phase.

## ADR-011 - Scope

Codex implements technical deliverables only.

Academic reports, presentation slides,
oral defense and instructor Q&A are excluded.

No comparative SLM benchmark or fine-tuning
unless explicitly requested.
