\# VN BizGraph — API Contract v1.0



\## 1. Backend configuration



\- Base URL: `http://127.0.0.1:8000`

\- Swagger UI: `http://127.0.0.1:8000/docs`

\- OpenAPI: `http://127.0.0.1:8000/openapi.json`

\- Offline OpenAPI specification: `docs/openapi.json`

\- Encoding: UTF-8

\- Content type: application/json

\- Runtime: FastAPI, Neo4j, Ollama

\- Default SLM: qwen3:4b-instruct



Start the API from the repository root:



`.\\.venv\\Scripts\\python.exe -m uvicorn vnbizgraph.api:app --host 127.0.0.1 --port 8000 --workers 1`



Neo4j and Ollama must be available for full chatbot functionality.



\## 2. Endpoints



| Method | Endpoint | Purpose |

|---|---|---|

| GET | /api/health | Runtime readiness |

| POST | /api/chat | GraphRAG question answering |

| POST | /api/session/reset | Clear session memory |

| GET | /api/analytics | Network statistics |

| GET | /api/analytics/nodes | Node-level metrics |

| GET | /api/entities/search | Entity search |

| GET | /api/graph/neighbors | One-hop graph exploration |

| GET | /api/graph/evidence | Relationship evidence |

| GET | /api/graph/portrait | Entity profile (identity, metrics, relationships, multi-hop, community, timeline, data quality) |

| GET | /api/graph/portrait/overview | SLM-generated overview from profile evidence |



All ten successful response schemas are defined in OpenAPI.



\## 3. Chatbot integration



POST /api/chat accepts:



\- session\_id: non-empty string, maximum 128 characters.

\- question: non-empty string, maximum 2000 characters.



The response contains four root fields:



\- question

\- resolved\_question

\- answer

\- graph



The frontend must use answer.status to distinguish successful answers, clarification requests, missing references and other non-successful chatbot outcomes.



An HTTP 200 response does not necessarily indicate a successful factual answer.



Render citations and qualifications alongside the answer. Preserve limitations and evidence warnings.



\## 4. Session management



Generate a unique session ID for each independent conversation, preferably using a UUID.



Reuse the same session ID for follow-up questions.



To clear backend conversation memory, send session\_id to POST /api/session/reset.



Session memory is in-process, bounded to 64 sessions and six retained turns per session by default. It is not persistent across backend restarts.



The frontend should manage its own displayed conversation history.



\## 5. Graph visualization



Use node.id and relationship.id as unique identifiers.



Relationship direction is defined by source and target. Do not infer direction from the traversal order of paths.



Chat responses include graph.nodes, graph.relationships, graph.paths and graph.uncertain\_paths.



Preserve ordered path sequences and parallel relationships. Do not collapse distinct relationships between the same two entities.



Node labels distinguish Person and Organization.



Uncertain paths must be visually distinguishable from supported paths.



\## 6. Entity search and graph explorer



GET /api/entities/search:



\- q: required search keyword, maximum 100 characters.

\- limit: default 20, range 1–50.



Search is case-insensitive and accent-insensitive, including Vietnamese text. Exact matches rank before prefix and substring matches.



GET /api/graph/neighbors:



\- entity\_id: required.

\- limit: default 30, range 1–100.

\- relationship\_type: optional filter.



The response contains center\_id, nodes, relationships and has\_more.



The explorer returns bounded one-hop neighborhoods, not the complete graph. The has\_more flag indicates that additional relationships were omitted by the limit. Offset-based pagination is not implemented.



GET /api/graph/evidence:



\- relationship\_id: required.

\- limit: default 12, range 1–12.



Display selected\_evidence, provenance, references, evidence\_state, evidence\_issues and limitations.



Evidence references are not necessarily independent sources. Review status accepted\_rule\_unreviewed indicates that the extracted observation has not been independently reviewed.



Historical observations must not be presented as verified current facts.



\## 7. Network analytics



GET /api/analytics provides network-level statistics, connected components, PageRank rankings, community structure, k-core analysis and small-world comparison.



GET /api/analytics/nodes provides node-level metrics, including:



\- pagerank

\- rank

\- community

\- degree

\- core\_number

\- local\_core\_number



Both responses must refer to the same snapshot.



Current snapshot: 2,662 nodes and 2,754 raw relationships.



PageRank measures structural importance within the extracted graph, not real-world economic influence.



The small-world comparison applies to the largest connected component, not the entire disconnected graph.



\## 8. Error handling



\- 200: successful HTTP operation; inspect chatbot status separately.

\- 404: requested graph resource not found.

\- 409: ambiguous relationship identifier.

\- 422: invalid request parameters or body.

\- 500: unexpected server error.

\- 503: unavailable service or inconsistent analytics snapshot in applicable endpoints.



Show meaningful error messages, loading states and retry controls.



Chat requests may take longer than graph or analytics requests due to local SLM inference.



\## 9. Local development



Allowed frontend origins:



\- http://localhost:5173

\- http://127.0.0.1:5173

\- http://localhost:5174

\- http://127.0.0.1:5174



The API is intended for local development and demonstration. It is not an authenticated public service.



Frontend development must not modify the knowledge graph snapshot, chatbot core or backend API contract without coordination.



\## 10. Verification status before Entity Profile

For the ten endpoints in 9.15, see [integration acceptance](MILESTONE_9_15_FINAL_ACCEPTANCE.md).
The counts below describe the earlier eight-endpoint contract.



\- Eight API endpoints manually exercised.

\- OpenAPI response schemas: 8/8.

\- Chat request validation: 6/6.

\- Chat response validation: 4/4 representative cases.

\- Graph explorer extended checks: 5/5.

\- Evidence API checks: 4/4.

\- API automated regression tests: 17/17.

\- Combined API and ChatbotService tests: 31/31.



The automated API tests mock Neo4j and chatbot dependencies and use actual Phase 6 analytics artifacts.



Live load testing, production deployment and independent validation of extracted Wikipedia facts are outside this verification scope.

