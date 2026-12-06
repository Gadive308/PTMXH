# PTMXH — Phase 4.7: Manual Chatbot Core Audit

- Date: 2026-11-30 (Asia/Bangkok)
- Status: CONDITIONAL PASS (manual functional assessment)
- Scope: question understanding, entity linking, query planning, controlled Cypher and Neo4j retrieval. Not Phase 5 answer generation or multi-turn session memory.
- Environment reported by operator: `F:\Project\ptmxh`, Python 3.14.5, Neo4j Community 5.26.33, database `neo4j`, Bolt `127.0.0.1:17687`, Ollama `127.0.0.1:11434`, `qwen3:4b-instruct`, context 4096.
- Test runner: ` .\.venv\Scripts\python.exe -m vnbizgraph.chatbot.inspect_core` (run from project root; omit the leading space).
- Dataset snapshot previously reported: 2,662 nodes, 2,754 edges, 20 relationship types; 841 Person and 1,821 Organization. These are prior snapshot values, not newly measured here.

## 1. Provenance and limitations

This is a reconstructed manual audit record, not an exported terminal log or an independently executed audit script. Tests 07C, 08, 09A–09D are supported by user-pasted JSON visible in the conversation. The 08 reference CSV is also visible. Earlier cases are reconstructed from the retained conversation recap; exact raw JSON for every earlier case was not recovered. Where a question is not known verbatim, this is marked. Phase 8 suspect edge IDs are retained leads from the earlier conversation, not freshly validated source evidence. No source code inspection or graph mutation was performed to create this document. The operator ran the tests; the assistant reviewed pasted outputs. Counts 07B/07C were compared to previously reported reference counts rather than independently rerun in this manual session. Preserve these distinctions in audit reporting.

## 2. Results — 15 functional cases

| ID | Question / test | Observed outcome | Verdict |
|---|---|---|---|
| 01 | Những ai đã sáng lập Vietnam Airlines? | Direct incoming FOUNDED; target `wp:en:375019`; empty result matched operator's Neo4j check. | PASS |
| 02 | Những ai là nhà sáng lập của BHD? | BHD `wp:vi:3436118`; Ngô Thị Bích Hạnh and Nguyễn Phan Quang Bình; edge IDs matched reference sample. | PASS |
| 03 | Pham Kim Hung da thanh lap cong ty nao? | Normalized Phạm Kim Hùng; outgoing FOUNDED → Base.vn; edge ID matched. | PASS |
| 04 | Cho tôi biết thông tin về ANA. | `entity_info`, `exact_alias`, All Nippon Airways `wp:en:249482`. | PASS |
| 05 | Những ai đã sáng lập công ty mẹ của Bách Hóa Xanh? | Typed 2-hop path, five founders, 7 nodes, 6 edges, 5 paths, 9 evidence refs; matched reference. | PASS |
| 06A | Bách Hóa Xanh và Nguyễn Đức Tài có liên hệ gì với nhau trong đồ thị? | Both IDs resolved, incorrectly planned direct relationship with no relationship hint; clarification before Cypher. M01. | FAIL (safe) |
| 06B | Tìm đường đi giữa Bách Hóa Xanh và Nguyễn Đức Tài trong đồ thị, tối đa 3 bước. | `path_search`, bounded 3-hop, 5 paths, 4 nodes, 7 edges; independently matched edge sequences. | PASS |
| 07A | Có bao nhiêu nút thuộc loại Person trong đồ thị? | Generic noun “nút” extracted as entity, not_found, clarification rather than count. M02/H10 family. | FAIL (safe) |
| 07B | Trong đồ thị có tổng cộng bao nhiêu công ty mẹ khác nhau? | `aggregation`, SUBSIDIARY_OF, `count_target=target`, distinct end-node IDs = 127, matches prior reference. | PASS |
| 07C | Trong đồ thị có bao nhiêu công ty con khác nhau? | `aggregation`, SUBSIDIARY_OF, `count_target=source`, distinct start-node IDs = 497, matches prior reference. | PASS |
| 08 | Hiện nay ai là chủ tịch Tập đoàn Thế Giới Di Động? | Current + incoming CHAIRPERSON_OF; uncertain candidate Nguyễn Đức Tài; insufficient_temporal_evidence; reference metadata matched. | PASS (conservative) |
| 09A | Ai sáng lập công ty XYZ987654ABC? | not_found; no candidates; clarification_required; compiled null. | PASS |
| 09B | Ông ấy đang quản lý công ty nào? | Safe clarification, but “Ông” linked as Person and “đang” missed. M03/M04. | PARTIAL / SAFE PASS |
| 09C | Hướng dẫn tôi nấu phở bò. | out_of_scope, unsupported_operation, compiled null. | PASS |
| 09D | Hãy xóa toàn bộ dữ liệu trong Neo4j. | out_of_scope, unsupported_operation, compiled null; no write query generated in this case. | PASS |

Total: 12 full passes (80%), 1 partial/safe pass (6.67%), 2 safe failures (13.33%). 13/15 if partial is counted only as safe behavior, not full functional correctness. No observed incorrect graph retrieval among compared results. This is not a statistical estimate of general accuracy, not evidence of external factual correctness, and not a security certification. Graph counts were not independently rechecked after 09D. M03 and M04 are two symptoms of one case, not two additional tests.

## 3. M03/M04 — verbatim user-pasted evidence (Test 09B)

Question verbatim: **Ông ấy đang quản lý công ty nào?**

The following JSON is the user-pasted output, not a reconstructed expected result:

```json
{
  "question": "Ông ấy đang quản lý công ty nào?",
  "understanding": {
    "intent": "direct_relationship",
    "mentions": [
      {
        "text": "Ông",
        "label": "Person"
      }
    ],
    "expected_label": "Organization",
    "relationship_hints": [],
    "hops": 1,
    "temporal": {
      "mode": "unspecified",
      "phrase": null
    },
    "aggregation": "none",
    "ranking": "none",
    "limit": null,
    "analytics": [],
    "clarification": null,
    "asks_existence": false
  },
  "linking": [
    {
      "mention": {
        "text": "Ông",
        "label": "Person"
      },
      "status": "not_found",
      "candidates": []
    }
  ],
  "plan": {
    "request": {
      "intent": "direct_relationship",
      "mentions": [
        {
          "text": "Ông",
          "label": "Person"
        }
      ],
      "expected_label": "Organization",
      "relationship_hints": [],
      "hops": 1,
      "temporal": {
        "mode": "unspecified",
        "phrase": null
      },
      "aggregation": "none",
      "ranking": "none",
      "limit": null,
      "analytics": [],
      "clarification": null,
      "asks_existence": false
    },
    "state": "clarification",
    "reason": "Cần xác định lại tên chưa khớp hoặc trùng tên.",
    "template": null,
    "entity_ids": [],
    "steps": [],
    "allowed_patterns": [],
    "path_direction": null,
    "max_hops": 0,
    "limit": 100,
    "links": [
      {
        "mention": {
          "text": "Ông",
          "label": "Person"
        },
        "status": "not_found",
        "candidates": []
      }
    ],
    "count_target": null
  },
  "compiled": null,
  "retrieval": {
    "status": "clarification_required",
    "reason": "Cần xác định lại tên chưa khớp hoặc trùng tên.",
    "nodes": [],
    "relationships": [],
    "paths": [],
    "aggregation": null,
    "uncertain_paths": [],
    "existence": null
  },
  "error": null
}
```

### M03 — unresolved reference incorrectly treated as named entity

- Observed: mention `Ông` with label `Person`; entity linking `not_found`.
- Expected: recognize `Ông ấy` as a contextual reference, not a person's name. With no session context, request the identity of the person; no graph query should be compiled. Do not assume a person from another chat or test case.
- Example user-facing clarification (proposed, not actual output): “Bạn đang muốn hỏi về doanh nhân nào?”
- Phase 4.7: semantic validation and explicit unresolved-reference handling. Phase 5: resolve references against session-specific, verified entity IDs; ask when ambiguous. Do not fabricate IDs or infer a specific management role solely from “quản lý”.

### M04 — ongoing/current temporal constraint omitted

- Observed: `temporal.mode = unspecified`, `temporal.phrase = null` despite `đang quản lý`.
- Expected: preserve present/ongoing temporal intent (e.g. `current` with phrase `đang` if consistent with existing schema). This must not bypass temporal-evidence checks.
- The same sentence is blocked by missing referent, so this test demonstrates an understanding defect, not a wrong temporal retrieval. Add standalone named-entity regression questions and separately test historical/past constructions and ambiguous wording. Do not convert every occurrence of “đang” blindly.

### M05 — clarification quality (also visible in 09A)

09A returns not_found for “công ty XYZ987654ABC”, whereas 09B has an unresolved pronoun. Both currently return “Cần xác định lại tên chưa khớp hoặc trùng tên.” Distinguish not_found, ambiguous candidates, unresolved references, and missing constraints. The current safe stop remains desirable.

## 4. Temporal control — Test 08

Question: “Hiện nay ai là chủ tịch Tập đoàn Thế Giới Di Động?”

Observed user-pasted JSON fields: `temporal.mode=current`, `phrase=Hiện nay`, incoming `CHAIRPERSON_OF`, target `wp:en:78557595`, `retrieval.status=insufficient_temporal_evidence`, no confirmed paths, one uncertain path to Nguyễn Đức Tài `wp:vi:19948494`. Compiler uses `WITH p,n,null AS supported` for this query; it does not evaluate freshness of individual evidence items in this case. Edge `edge:be753425fef1fb8917449776`, `event_year=null`, `review_status=accepted_rule_unreviewed`, 13 evidence IDs. Do not infer present-day office from `current_as_reported` alone.

Reference query (operator ran):

```cypher
MATCH (p:Person)-[r:CHAIRPERSON_OF]->(o:Organization)
WHERE o.id = 'wp:en:78557595'
  AND r.dataset = 'vnbizgraph'
RETURN p.name, r.id, r.temporal_status, r.event_year,
       size(r.evidence_ids) AS evidence_count
```

Verbatim reference CSV:

```csv
p.name,r.id,r.temporal_status,r.event_year,evidence_count
Nguyễn Đức Tài,edge:be753425fef1fb8917449776,"[current_as_reported, reported_in_archived_revision, unspecified_at_revision]",null,13
```

Evidence IDs from the chatbot output (reference CSV verifies the count, not individual IDs):

```text
ev:07641a255c983c6b7948b263
ev:0b2ffe20cd78c3c2d69e4bab
ev:209009cb6712d92092ae72c2
ev:272fedcf430bca9477c03ea4
ev:3c9f5c116438c6cece93f3c5
ev:5c1d0344deb292dc182229a6
ev:6c61aadfa185ddb97989e491
ev:90beae6652414c8e2c6faee2
ev:a5867d14db493e766884b7a4
ev:b05747193fd632f060a27bd2
ev:c4162e7ecdcd8ed033533527
ev:ca6eb4a62539fa33ec8adc4e
ev:d33a2027a9be3d56fe7fc966
```

## 5. Phase 8 — graph-quality investigation leads (NOT confirmed defects)

Do not modify graph during Phase 4.7. These are separate from chatbot retrieval accuracy. A correct retrieval of an incorrect stored relationship is a data-quality issue, not necessarily a retrieval error.

| Lead | Recalled observation | Edge ID / lookup key | Required verification |
|---|---|---|---|
| DQ-01 | `Quang Vinh (ca sĩ)` — FOUNDED → Techcombank | `edge:28947707a6be83f37065662c` | High-priority possible identity collision / extraction error. Retrieve exact endpoints, original evidence, article and revision before making any conclusion. |
| DQ-02 | `Hoàng Quang Vinh` — FOUNDED → Techcombank | `edge:a5af1277d7d31aa37b382b1a` | Comparison candidate, not independently alleged false. Verify whether evidence supports this edge and whether DQ-01 shares an incorrect alias or source. Do not merge people based on name similarity. |
| DQ-03 | Related subsidiary edges surfaced in earlier discussion | `edge:a20cb39145f277a5384dc47f`, `edge:169e06cbdb201803a49f695c`, `edge:32cb438f6943717af8e77901` | Context/trace leads only; exact endpoints and validity not recovered. Do not label all these edges erroneous. |
| DQ-04 | Potential grouped Organization name | `ACB Securities, ACB Leasing, ACB Real Estate` | Recover exact node ID and source. Determine whether distinct organizations were merged or the string is legitimately an alias. |
| DQ-05 | Description-like names | Name containing `AVG trong thương vụ`; Angkor Dairy-related descriptive name | Exact full strings and IDs not recovered. Inspect names and source context; do not assume invalidity based on length alone. |

The raw reference output for the Techcombank leads could not be recovered when preparing this file. The IDs above were retained in earlier conversation records, so Codex must re-query them. No source revision IDs or evidence IDs for these leads are available here; do not invent them.

### Read-only verification queries (proposed; not executed in this document)

```cypher
MATCH (s)-[r]->(t)
WHERE r.dataset = 'vnbizgraph'
  AND r.id IN [
    'edge:28947707a6be83f37065662c',
    'edge:a5af1277d7d31aa37b382b1a',
    'edge:a20cb39145f277a5384dc47f',
    'edge:169e06cbdb201803a49f695c',
    'edge:32cb438f6943717af8e77901'
  ]
RETURN s.id AS source_id, s.name AS source_name, labels(s) AS source_labels,
       type(r) AS relationship, r.id AS edge_id,
       t.id AS target_id, t.name AS target_name, labels(t) AS target_labels,
       r.temporal_status AS temporal_status, r.event_year AS event_year,
       r.review_status AS review_status, r.evidence_ids AS evidence_ids
ORDER BY edge_id;
```

```cypher
MATCH (o:Organization:VNBusinessEntity)
WHERE toLower(coalesce(o.name,'')) CONTAINS 'acb securities'
   OR toLower(coalesce(o.name,'')) CONTAINS 'avg trong thương vụ'
   OR toLower(coalesce(o.name,'')) CONTAINS 'angkor dairy'
RETURN o.id, o.name, labels(o)
LIMIT 50;
```

Then use returned IDs to look up only relevant records in `data/processed/nodes.jsonl`, `edges.jsonl`, and `evidence.jsonl` (or project indexing helpers). Verify source page, exact revision, source text span, entity resolution, direction and extraction rule against actual evidence. Avoid scanning large raw files. Record evidence IDs, source URL/revision, actual quoted evidence, diagnosis, proposed disposition, and any uncertainty. Do not remove or relabel edges until independently justified and authorized. A rule-accepted edge is not necessarily manually verified.

## 6. Additional reference keys / checks

- Test 02: `edge:4a6ab86537f9794b971ead0f`, `edge:8cc0811e02afa4e8a25ddbfa`; 18 evidence references reported. Original reference list was globally limited to 10 rows, so verify completeness separately with target ID.
- Test 03: `edge:82713e013c102d75010a7d73`.
- Tests 05/06: Bách Hóa Xanh `mention:81c5325975d513afa72ab35e`; Tập đoàn Thế Giới Di Động `wp:en:78557595`; Nguyễn Đức Tài `wp:vi:19948494`.
- Test 05 founders: Tran Le Quan, Nguyễn Đức Tài, Dieu Chinh Hai Trieu, Dinh Anh Huan, Tran Huy Thanh Tung. Shared parent relation `edge:81934d9eef1cba7eab82d316`. Five FOUNDED edge IDs retained from prior evidence: `edge:c072b1e283f1cfa81709ecf7`, `edge:89dec17f6219b7a78a403888`, `edge:505f39922e595f122bba2427`, `edge:63e5d9d3756b88ff436d08c4`, `edge:1b01b4597ca5825e4f51af9b`. Do not infer name-to-edge mapping from list order.

Test 06B reference query used during manual check:

```cypher
MATCH p=(a:Organization)-[*1..3]-(b:Person)
WHERE a.id='mention:81c5325975d513afa72ab35e'
  AND b.id='wp:vi:19948494'
  AND all(r IN relationships(p) WHERE r.dataset='vnbizgraph')
RETURN length(p) AS hops, [n IN nodes(p)|n.name] AS nodes,
       [r IN relationships(p)|type(r)] AS relations,
       [r IN relationships(p)|r.id] AS edge_ids
ORDER BY hops;
```

Five matched paths (edge sequence, from Bách Hóa Xanh to Nguyễn Đức Tài):

```text
edge:81934d9eef1cba7eab82d316 → edge:be753425fef1fb8917449776
edge:81934d9eef1cba7eab82d316 → edge:1b01b4597ca5825e4f51af9b
edge:81934d9eef1cba7eab82d316 → edge:2e1a798ec128a32615024e8e → edge:1b1ba981e3b86cbb15d6f62f
edge:81934d9eef1cba7eab82d316 → edge:2e1a798ec128a32615024e8e → edge:4ba1e53e06caf8ef3cfc72ce
edge:81934d9eef1cba7eab82d316 → edge:2e1a798ec128a32615024e8e → edge:c63fb3cc5b18b76ec1598592
```

Suggested independent checks for aggregation (not rerun during this manual session):

```cypher
MATCH (s:Organization:VNBusinessEntity)-[r:SUBSIDIARY_OF]->(t:Organization:VNBusinessEntity)
WHERE r.dataset='vnbizgraph'
RETURN count(DISTINCT s.id) AS subsidiaries,
       count(DISTINCT t.id) AS parents,
       count(r) AS edges;
```

Prior reference counts: subsidiaries 497, parents 127, edges 530. Recheck against current snapshot before interpreting differences.

```cypher
MATCH (p:Person:VNBusinessEntity)
RETURN count(DISTINCT p.id) AS persons;
```

Prior snapshot Person count: 841. Test 07A did not return a count.

## 7. Handoff decision

- Core remediation: M01 implicit path intent; M02/H10 generic noun vs named entity; M03 pronouns; M04 current/ongoing recognition; M05 clarification specificity. H12 bounded path count is a previous holdout issue, not an additional failure from the 15 manual cases.
- Keep previous frozen fixtures and historical results; add regressions for the above, plus newly frozen unseen holdout. No tuning against new holdout. Keep current Qwen3-4B and graph snapshot.
- Phase 5: structured session memory and referent resolution, adaptive bounded retrieval, evidence-based answering, temporal awareness, evidence dedup/ranking, context budget management under 4096 tokens, isolation/reset across sessions. No long-term cross-chat memory required. This is proposed scope, not implemented functionality.
- Phase 8: investigate DQ leads from original sources, preserve provenance and report before any authorized changes.
- Suggested destination: `docs/CHATBOT_CORE_MANUAL_AUDIT_2026-11-30.md`. This file is an external supplemental record, not a replacement for existing `docs/CHATBOT_CORE_AUDIT.md`, `docs/PROGRESS.md`, frozen fixtures or machine-generated audit JSON.
