# AGENTS.md

## Project Overview

Vietnamese Entrepreneur and Business Knowledge Graph
using Wikipedia data, Neo4j and GraphRAG.

Current objective: Build a functional QA chatbot
using a Small Language Model (<= 9B parameters)
and Multi-hop Reasoning.

## Context and Resource Optimization

Do not recursively scan the entire repository.

Exclude the following directories from searches
and file inspection unless explicitly required:

- data/raw/
- data/raw_revisions/
- data/cache/
- data/evaluation/
- .runtime/
- .venv/
- .git/
- .pytest_cache/
- checkpoints/
- release/
- __pycache__/

Do not read complete large CSV, JSON or JSONL files.

For processed datasets, inspect only:
- File metadata.
- Schema and field names.
- A small representative sample (maximum 5 records).

Prefer querying Neo4j instead of reading entire datasets.

Do not load raw datasets into model context.
Do not print large files to the terminal.
Use targeted file searches and bounded output.

## Preferred Context Files

Read only files relevant to the current task:

- AGENTS.md
- README.md
- pyproject.toml
- requirements.txt
- requirements.lock.txt
- .env.example
- docs/METHODS.md
- results/chatbot_schema.json
- results/metrics.json
- results/neo4j_verification.json
- Relevant modules under src/vnbizgraph/
- Relevant tests under tests/

Do not repeatedly inspect unchanged files.

## Existing Data Pipeline

Preserve the existing Wikipedia collection,
extraction, entity resolution and Neo4j import pipeline.

Do not:
- Recrawl Wikipedia unnecessarily.
- Regenerate the entire dataset.
- Delete or move raw data.
- Reformat raw Wikipedia revisions.
- Modify existing data snapshots.
- Modify Neo4j schema without approval.
- Run the full extraction pipeline.
- Refactor unrelated source code.

Preserve existing checksums and reproducibility.

## Runtime Environment

OS: Windows
Python: 3.14.5
Virtual environment: .venv

Always use the existing Python interpreter:

.\.venv\Scripts\python.exe

Neo4j Community: 5.26.33
Neo4j URI: bolt://127.0.0.1:17687
Neo4j database: neo4j
Neo4j Browser: http://127.0.0.1:17474
Authentication: disabled, loopback only

Ollama endpoint: http://127.0.0.1:11434
Default model: qwen3:4b-instruct
Model parameters: approximately 4B
Model context: 4096 tokens
Model storage: F:\AI\Ollama\models

Ollama, Neo4j and Python connectivity have
already been tested successfully.

Model inference runs entirely on GPU.

Do not reinstall Python, Java, Neo4j or Ollama.
Do not download the model again.
Do not install Docker.

## Installed Dependencies

- neo4j
- requests
- networkx
- pydantic
- fastapi
- uvicorn
- python-dotenv
- rapidfuzz
- streamlit
- pyvis
- pytest

Avoid unnecessary dependencies.
Do not upgrade existing packages without a reason.
Preserve the original data pipeline dependencies.

## Graph Snapshot

Last verified graph snapshot:

- Nodes: 2662
- Edges: 2754
- Relationship types: 20
- Person nodes: 841
- Organization nodes: 1821

Node labels:
- VNBusinessEntity
- Person
- Organization

Schema reference:
results/chatbot_schema.json

Processed datasets:
data/processed/nodes.jsonl
data/processed/edges.jsonl
data/processed/evidence.jsonl

Important node properties:
- id
- name
- aliases
- pages_json
- identity_status

Important relationship properties:
- id
- evidence_json
- evidence_ids
- temporal_status
- review_status

These statistics may change in future snapshots.
Do not hardcode graph statistics in application logic.

The dataset has not reached 5000 edges.
Independent precision above 90% has not been verified.
Do not claim otherwise.

## Chatbot Architecture

Preferred implementation location:

src/vnbizgraph/chatbot/

Keep chatbot modules independent from the existing
data collection and extraction pipeline.

Core requirements:

- Model-agnostic architecture.
- Configurable model provider and model name.
- Small Language Model with <= 9B parameters.
- Vietnamese question understanding.
- Structured JSON output.
- Entity linking using names and aliases.
- Parameterized Cypher query templates.
- Controlled Text2Cypher generation.
- Multi-hop graph traversal.
- Evidence-grounded answer generation.
- Temporal relationship awareness.
- Interactive graph visualization.
- Conversation history.

Do not hardcode Qwen in business logic.

Use Neo4j for graph traversal and computation.
Use SLM for question understanding, query planning
and answer generation.

Do not send the entire graph to the language model.

## Database Safety

The current Neo4j instance has authentication disabled.

Use predefined parameterized read queries by default.

Do not execute arbitrary LLM-generated Cypher
against the current database.

Do not allow write, delete or schema modification
operations from chatbot requests.

READ routing mode alone is not a security boundary.

Dynamic Text2Cypher execution requires a suitable
validation and security mechanism before activation.

Preserve relationship direction and semantics.

## Completed Integration Check

The following end-to-end flow has been tested:

Question
-> SLM structured JSON
-> Entity linking
-> Parameterized Cypher
-> Neo4j 2-hop traversal
-> SLM answer generation

Verified example from actual Neo4j data:

Alain Kittler
-[:FOUNDED]-> Elite Model Management
<-[:SUBSIDIARY_OF]- The Society Management

This confirms the basic integration works.
It does not prove general chatbot accuracy.

Do not repeat completed setup tasks unnecessarily.

## Development Rules

- Implement only the explicitly requested phase.
- Do not automatically start the next phase.
- Avoid unrelated refactoring.
- Avoid over-engineering.
- Reuse existing components.
- Keep modules small and maintainable.
- Minimize tool calls and repeated file reads.
- Limit terminal output to relevant information.
- Run targeted tests for modified modules.
- Do not run expensive full-pipeline tests.
- Do not benchmark or fine-tune models.
- Do not fabricate data or test results.
- Never expose credentials.
- Do not overwrite the user's .env file.

If a blocker occurs, investigate only relevant files.
Report genuine blockers instead of inventing results.

## Reporting

Keep completion reports concise:

1. Files created or modified.
2. Features implemented.
3. Actual test results.
4. Commands for manual verification.
5. Remaining blockers.

Stop when the requested phase is complete.

## Project Harness Documentation

- docs/REQUIREMENTS.md: authoritative assignment scope.
- docs/PLAN.md: technical implementation phases.
- docs/PROGRESS.md: verified progress and next task.
- docs/ARCHITECTURE.md: system design and constraints.
- docs/DECISIONS.md: recorded technical decisions.

Read REQUIREMENTS.md, PLAN.md and PROGRESS.md
before starting an implementation phase.

Consult architecture and decisions when relevant.
Update PROGRESS.md after verified implementation.

Use Context7 only for relevant documentation lookup.

Technical implementation only.
Do not write academic reports, presentation slides
or oral defense materials.

Do not automatically advance to the next phase.
