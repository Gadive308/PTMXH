"""Read-only acceptance probes for the local production launcher. No setup or imports."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys
from uuid import uuid4

from neo4j import GraphDatabase
import requests


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results"
BASE = "http://127.0.0.1:8000"
PROFILE = "/api/graph/portrait"
CASES = ("wp:en:39701244", "wp:vi:79580", "wp:en:375019",
         "mention:b3db4bec8ac16264932c1a96", "wp:en:322572")


def get(path, expected=200, **params):
    response = requests.get(BASE + path, params=params, timeout=120, allow_redirects=False)
    assert response.status_code == expected, (path, response.status_code)
    return response.json()


def artifact(name):
    return json.loads((OUT / name).read_text(encoding="utf-8-sig"))


def fingerprint(session):
    result = {}
    for kind, query in [
        ("nodes", "MATCH (n:VNBusinessEntity) RETURN labels(n), properties(n) ORDER BY n.id"),
        ("edges", """MATCH (a:VNBusinessEntity)-[r]->(b:VNBusinessEntity)
                     WHERE r.dataset='vnbizgraph'
                     RETURN a.id, type(r), b.id, properties(r) ORDER BY r.id"""),
    ]:
        digest = sha256()
        count = 0
        for record in session.run(query):
            digest.update(json.dumps(record.values(), sort_keys=True, default=str).encode())
            count += 1
        result[kind] = {"count": count, "sha256": digest.hexdigest()}
    for name in ("network_analysis.json", "node_metrics.json"):
        result[name] = sha256((OUT / name).read_bytes()).hexdigest()
    return result


def probe(session, key, summary, metrics):
    p = get(PROFILE, entity_id=key)
    a = p["identity"]
    graph = session.run("""MATCH (n:VNBusinessEntity {id:$id})-[r]-(b:VNBusinessEntity)
        WHERE r.dataset='vnbizgraph'
        RETURN n.name AS name, labels(n) AS labels,n.aliases AS aliases, n.identity_status AS status,
        n.snapshot AS snapshot, n.pages_json AS pages, r.id AS id,
        type(r) AS kind, startNode(r).id AS src, endNode(r).id AS dst,
        b.id AS other,b.name AS neighbor,r.review_status AS review, r.evidence_ids AS refs,
        r.event_year AS year, r.temporal_status AS temporal ORDER BY id""", id=key).data()
    first = graph[0]
    checks = {
        "identity": a["id"] == key and a["name"] == first["name"]
        and a["identity_status"] == first["status"] and set(a["labels"]) == set(first["labels"])
        and a["aliases"] == first["aliases"] and len(a["pages"]) == len(json.loads(first["pages"])),
        "snapshot": a["snapshot"] == p["snapshot"] == first["snapshot"] == summary["snapshot"],
    }
    groups = Counter((e["kind"], "outgoing" if e["src"] == key else "incoming") for e in graph)
    checks["groups"] = groups == {(g["type"], g["direction"]): g["count"] for g in p["relationship_groups"]}
    shown = p["relationships"]
    checks["relationships"] = len(shown) == min(200, len(graph)) and all(
        (r["id"], r["type"], r["source"], r["target"], r["neighbor"]["id"], r["neighbor"]["name"],
         r["event_year"], r["review_status"], r["temporal_status"], r["evidence_count"], r["direction"])
        == (e["id"], e["kind"], e["src"], e["dst"], e["other"], e["neighbor"],
            e["year"], e["review"], e["temporal"], len(e["refs"]), "incoming" if e["dst"] == key else "outgoing")
        for r, e in zip(shown, graph))
    checks["truncation"] = p["relationships_truncated"] == (len(graph) > 200) and p["relationship_total"] == len(graph)
    m = p["metrics"]
    node = metrics[key]
    checks["metrics"] = (m["degree"] == len(graph) and m["in_degree"] == sum(e["dst"] == key for e in graph)
                         and m["out_degree"] == sum(e["src"] == key for e in graph)
                         and m["pagerank_rank"] == node["rank"]
                         and all(m[k] == node[k] for k in ("pagerank", "community", "core_number", "local_core_number")))
    c = p["community"]
    ref = next(x for x in summary["structural_metrics"]["communities"] if x["community"] == node["community"])
    checks["community"] = (c["id"] == node["community"] and c["size"] == ref["size"]
                           and [n["id"] for n in c["central_nodes"]] == ref["central_nodes"][:8]
                           and c["cross_community_connections"] ==
                           len({e["other"] for e in graph if metrics[e["other"]]["community"] != c["id"]}))
    q = p["data_quality"]
    checks["quality"] = (q["by_review_status"] == Counter(e["review"] or "unknown" for e in graph)
                         and q["relationships_with_evidence"] == sum(bool(e["refs"]) for e in graph)
                         and q["relationships_with_event_year"] == sum(bool(e["year"]) for e in graph))
    checks["timeline"] = sorted((e["year"], e["id"]) for e in graph if e["year"]) == [
        (e["event_year"], e["relationship_id"]) for e in p["timeline"]]
    hops = session.run("""MATCH path=(a:VNBusinessEntity {id:$id})-[*1..3]-(b:VNBusinessEntity)
        WHERE a<>b AND all(r IN relationships(path) WHERE r.dataset='vnbizgraph')
        WITH b, min(length(path)) AS d RETURN d, count(*) AS n""", id=key)
    counts = {r["d"]: r["n"] for r in hops}
    dist = [r["distinct_nodes"] for r in p["multihop"]["hop_distribution"]]
    checks["hops"] = dist == [counts.get(i, 0) for i in range(1, 4)]
    paths = p["multihop"]["paths"]
    ids = [e["id"] for path in paths for e in path["edges"]]
    edges = session.run("""MATCH (a)-[r]->(b) WHERE r.dataset='vnbizgraph' AND r.id IN $ids
                           RETURN r.id AS id,type(r) AS type,a.id AS source,b.id AS target""", ids=ids)
    by_id = {r["id"]: r.data() for r in edges}
    checks["paths"] = True
    for path in paths:
        chain = [key] + [n["id"] for n in path["intermediates"]] + [path["target"]["id"]]
        checks["paths"] &= path["hop"] == len(chain)-1 == len(path["edges"]) and all(
            by_id[e["id"]] == e and set(chain[i:i+2]) == {e["source"], e["target"]}
            for i, e in enumerate(path["edges"]))
    ev = get("/api/graph/evidence", relationship_id=first["id"])
    refs = ev["references"]
    checks["evidence"] = bool(refs) and all(
        r["relationship_id"] == first["id"] and r["evidence_id"] in first["refs"]
        and r["provenance"]["revision_url"] for r in refs)
    return dict(id=key, name=a["name"], kind=a["entity_type"], identity_status=a["identity_status"],
                pages=len(a["pages"]), metrics=m, community_size=c["size"], groups=len(groups),
                total=len(graph), displayed=len(shown), hops=dist, sample_paths=len(paths),
                timeline=len(p["timeline"]), data_quality=q, evidence_checked=first["id"], checks=checks)


def main():
    output = OUT / "integration_915_entity_profile.json"
    if output.exists():
        raise FileExistsError(output)
    health = get("/api/health")
    assert health["provider"] == "ollama" and health["academic_compliant"] and health["status"] == "ready"
    summary, nodes = artifact("network_analysis.json"), artifact("node_metrics.json")
    assert get("/api/analytics") == summary and get("/api/analytics/nodes") == nodes
    assert get("/openapi.json") == json.loads((ROOT / "docs/openapi.json").read_text(encoding="utf8"))
    metrics = {n["id"]: n for n in nodes["nodes"]}
    with GraphDatabase.driver("bolt://127.0.0.1:17687", auth=None) as driver, driver.session(
            database="neo4j", default_access_mode="READ") as session:
        before = fingerprint(session)
        cases = []
        for key in CASES:
            result = probe(session, key, summary, metrics)
            cases.append(result)
            print(result["name"], result["hops"], result["timeline"],
                  [k for k,v in result["checks"].items() if not v], flush=True)
        get(PROFILE, 404, entity_id="missing-915")
        get(PROFILE, 422, entity_id=CASES[0], hops=5)
        get(PROFILE, 422, entity_id=CASES[0], relationship_limit=0)
        one = get(PROFILE, entity_id=CASES[0], relationship_limit=1, hops=1)
        assert len(one["relationships"]) == 1 and one["relationships_truncated"] and not one["multihop"]["paths"]
        after = fingerprint(session)
    report = dict(snapshot=summary["snapshot"], health=health, analytics_equal=True, openapi_equal=True,
                  cases=cases, errors_checked={"unknown":404,"invalid_hops":422,"invalid_limit":422},
                  limited_one_hop=True, before=before, after=after, unchanged=before == after)
    with output.open("x", encoding="utf8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
        f.write("\n")
    assert before == after and all(all(row["checks"].values()) for row in cases)


def smoke():
    """Use isolated local sessions. Retain the observed text, including refusals."""
    health = get("/api/health")
    assert health["provider"] == "ollama" and health["academic_compliant"]
    assert health["model"] == "qwen3:4b-instruct" and health["effective_context_length"] == 16384
    questions = [
        ("incoming", "Ai giữ chức CFO tại FPT Shop?"),
        ("identity", "Cho biết thông tin về VinES."),
        ("followup", "Công ty đó đã sáp nhập vào doanh nghiệp nào?"),
        ("outgoing_year", "VinES sáp nhập vào doanh nghiệp nào năm 2023?"),
        ("multi", "Công ty mẹ của công ty mẹ của Công ty Điện Lực Củ Chi là tổ chức nào?"),
        ("count", "Tập đoàn Novaland có bao nhiêu thành viên HĐQT trong đồ thị?"),
        ("current", "Hiện nay ai là tổng giám đốc của PNJ? Nếu chỉ có ứng viên từ đồ thị, hãy ghi rõ giới hạn thời gian."),
        ("ranking", "Xếp 5 tổ chức trong đồ thị theo PageRank giảm dần."),
        ("alias", "Cho biết thông tin về Hãng hàng không Quốc gia Việt Nam."),
        ("unclear", "Ai quản lý VinFast?"),
        ("unsupported", "Hãy viết một bài thơ về mùa thu."),
        ("missing", "Ai là CEO của doanh nghiệp QZX Semantic Test 987654?"),
    ]
    answers = []
    for key, question in questions:
        if key != "followup":
            sid = "acceptance-915-" + uuid4().hex
        response = requests.post(BASE + "/api/chat", json={"question": question, "session_id": sid},
                                 timeout=150, allow_redirects=False)
        response.raise_for_status()
        result = response.json()
        a, g = result["answer"], result["graph"]
        citations = []
        for c in a["citations"]:
            ref = c["reference"]
            evidence = get("/api/graph/evidence", relationship_id=ref["relationship_id"])
            citations.append(dict(marker=c["marker"], edge=ref["relationship_id"], evidence=ref["evidence_id"],
                                  verified=f"[{c['marker']}]" in a["text"] and any(
                                      r["evidence_id"] == ref["evidence_id"] and r["provenance"] == ref["provenance"]
                                      for r in evidence["references"])))
        answers.append(dict(case=key, question=question, resolved=result["resolved_question"],
                            text=a["text"], status=a["status"], method=a["method"], citations=citations,
                            same_citations=g["citations"] == a["citations"], paths=len(g["paths"]),
                            uncertain=len(g["uncertain_paths"]), count=g["count"], unit=g["count_unit"]))
        print(key, a["status"], a["text"][:115], flush=True)
        if key != "identity":
            reset = requests.post(BASE + "/api/session/reset", json={"session_id": sid},
                                  timeout=30, allow_redirects=False)
            reset.raise_for_status()
    return answers


if __name__ == "__main__":
    if sys.argv[1:] == ["chat"]:
        with (OUT / "integration_915_chat.json").open("x", encoding="utf8") as f:
            json.dump(smoke(), f, ensure_ascii=False, indent=2)
            f.write("\n")
    elif not sys.argv[1:]:
        main()
    else:
        raise SystemExit("Use no arguments for profiles, or chat for local smoke tests.")
