"""Answer network-analysis questions from the stored, reproducible analytics results."""
import json
from math import isfinite

from ..api_models import AnalyticsResponse, NodeAnalyticsResponse

from ..storage import ROOT
from .contracts import AnswerClaim, GroundedAnswer
from .entity_linking import normalize
from .understanding import snapshot_scope


def _load_results():
    summary = json.loads((ROOT / "results/network_analysis.json").read_text(encoding="utf-8-sig"))
    nodes = json.loads((ROOT / "results/node_metrics.json").read_text(encoding="utf-8-sig"))
    if not summary.get("snapshot") or summary["snapshot"] != nodes.get("snapshot"):
        raise ValueError("Analytics snapshot mismatch")
    verification = ROOT / "results/neo4j_verification.json"
    verified = json.loads(verification.read_text(encoding="utf-8-sig"))
    if verified["snapshot"] != summary["snapshot"]:
        raise ValueError("Analytics snapshot does not match verified graph snapshot")
    AnalyticsResponse.model_validate(summary, strict=True)
    NodeAnalyticsResponse.model_validate(nodes, strict=True)
    rows = nodes["nodes"]
    if (len(rows) != summary["nodes"] or len({r["id"] for r in rows}) != len(rows)
            or summary["nodes"] != verified["expected"]["nodes"]
            or summary["edges"] != verified["expected"]["edges"]
            or not all(r["id"] and r["name"] for r in rows)):
        raise ValueError("Inconsistent analytics inventory")
    return summary, rows


def _num(value, digits=4):
    if type(value) not in (int, float) or not isfinite(value):
        raise ValueError("Missing metric")
    return f"{value:.{digits}f}".rstrip("0").rstrip(".").replace(".", ",")


def _deferred():
    return GroundedAnswer("Chưa có số liệu đã xác minh cho chỉ số và phạm vi này.",
                          (), status="deferred_analytics")


def _text_answer(summary, text, entity_ids=()):
    claim = AnswerClaim(text, "graph", tuple(entity_ids))
    return GroundedAnswer(text, (), claims=(claim,), entity_ids=claim.entity_ids)


def _ranking(request, summary, rows, metric):
    key = {"pagerank": "pagerank", "degree": "degree", "k_core": "core_number"}.get(metric)
    if not key or request.ranking not in ("ascending", "descending"):
        return _deferred()
    rows = [n for n in rows if request.expected_label in (None, "VNBusinessEntity", n["type"])]
    suffix = ""
    if request.analytics_scope == "largest_community":
        communities = summary["structural_metrics"].get("communities") or []
        if not communities:
            return _deferred()
        largest = max(communities, key=lambda c: c["size"])
        rows = [n for n in rows if n.get("community") == largest["community"]]
        suffix = f" trong cộng đồng lớn nhất (#{largest['community']})"
    if not rows or any(not isfinite(n[key]) or n[key] < 0 for n in rows):
        return _deferred()
    descending = request.ranking == "descending"
    rows.sort(key=lambda n: (-n[key] if descending else n[key], n["name"], n["id"]))
    selected = rows[:(request.limit or 5)]
    order = "giảm dần" if descending else "tăng dần"
    label = {"pagerank": "PageRank có hướng", "degree": "số láng giềng phân biệt", "k_core": "k-core"}[metric]
    population = {"Person": "cá nhân", "Organization": "tổ chức"}.get(request.expected_label, "nút")
    lines = [f"Top {len(selected)} {population} theo {label} ({order}){suffix}"]
    for index, node in enumerate(selected, 1):
        value = _num(node[key], 8) if metric == "pagerank" else str(node[key])
        lines.append(f"{index}. {node['name']} — {value}")
    return _text_answer(summary, "\n".join(lines), [n["id"] for n in selected])


def _subsidiary_ranking(request, graph):
    """Rank organizations by their stored, directed subsidiary count (read-only)."""
    if (graph is None or request.ranking not in ("ascending", "descending") or request.limit is not None
            or request.expected_label not in (None, "Organization", "VNBusinessEntity")
            or request.aggregation != "none" or request.hops or request.clarification
            or request.context_references or request.temporal.mode != "unspecified"
            or request.analytics_scope or request.projection or request.mentions
            or request.relationship_hints or request.degree_definition):
        return _deferred()
    order = "DESC" if request.ranking == "descending" else "ASC"
    try:
        rows = graph._read(
            "MATCH (c:VNBusinessEntity)-[r:SUBSIDIARY_OF]->(p:VNBusinessEntity) "
            "WHERE r.dataset='vnbizgraph' "
            "RETURN p.id AS id, p.name AS name, count(DISTINCT c) AS subsidiaries "
            f"ORDER BY subsidiaries {order}, p.name ASC, p.id ASC LIMIT $limit", {"limit": 5})
    except Exception:
        return _deferred()
    if not rows:
        return _deferred()
    lines = [f"Top {len(rows)} tổ chức có nhiều công ty con nhất:" if request.ranking == "descending"
             else f"Top {len(rows)} tổ chức có ít công ty con nhất:"]
    for index, row in enumerate(rows, 1):
        lines.append(f"{index}. {row['name']} — {row['subsidiaries']} công ty con")
    text = "\n".join(lines)
    claim = AnswerClaim(text, "graph", tuple(row["id"] for row in rows))
    return GroundedAnswer(text, (), claims=(claim,), entity_ids=claim.entity_ids)


def answer_analytics(request, graph=None):
    """Only historical snapshot aggregates without entity, relationship or temporal filters."""
    if (len(request.analytics) != 1 or request.relationship_hints
            or request.temporal.mode != "unspecified" or request.aggregation != "none"
            or request.clarification or request.context_references or request.hops
            or request.asks_existence or request.shared or request.discover_neighbors):
        return _deferred()
    metric = request.analytics[0]
    if metric == "subsidiary_count":
        if request.mentions:
            return _deferred()
        return _subsidiary_ranking(request, graph)
    scope, projection = snapshot_scope(metric)
    entity_metric = (len(request.mentions) == 1 and request.intent == "network_metrics"
                     and metric in ("pagerank", "degree", "k_core", "community")
                     and request.ranking == "none" and not request.expected_label and not request.limit)
    if request.mentions and not entity_metric:
        return _deferred()
    largest_community = request.analytics_scope == "largest_community"
    if largest_community and not (request.intent == "ranking" and metric in ("pagerank", "degree")):
        return _deferred()
    lcc_components = metric == "components" and request.analytics_scope == "largest_connected_component"
    if (request.projection not in (None, projection)
            or (request.analytics_scope not in (None, scope) and not lcc_components and not largest_community)):
        return _deferred()
    if metric == "degree" and request.degree_definition != "distinct_neighbors":
        return _deferred()
    try:
        summary, nodes = _load_results()
        if entity_metric:
            target = normalize(request.mentions[0].text)
            matches = [n for n in nodes if normalize(n["name"]) == target]
            if len(matches) != 1:
                return _deferred()
            row = matches[0]
            text = {
                "pagerank": f"{row['name']} có PageRank {_num(row['pagerank'], 8)}.",
                "degree": f"{row['name']} có {row['degree']} láng giềng phân biệt.",
                "k_core": f"{row['name']} thuộc lõi k-core bậc {row['core_number']}.",
                "community": f"{row['name']} thuộc cộng đồng #{row['community']}.",
            }[metric]
            return _text_answer(summary, text, [row["id"]])
        if request.intent == "ranking":
            return _ranking(request, summary, nodes, metric)
        if request.ranking != "none" or request.expected_label or request.limit:
            return _deferred()
        return _global(request, summary, nodes, metric)
    except (OSError, KeyError, ValueError, TypeError, AttributeError, OverflowError):
        return _deferred()


def _global(request, summary, nodes, metric):
    sm = summary["structural_metrics"]
    intent = request.intent
    if intent == "community" and metric == "community":
        communities = sm["communities"]
        if not communities or sum(c["size"] for c in communities) != len(nodes):
            return _deferred()
        top = sorted(communities, key=lambda c: c["size"], reverse=True)[:3]
        sizes = ", ".join(f"#{c['community']} ({c['size']} nút)" for c in top)
        text = (f"Mạng có {len(communities)} cộng đồng Louvain (modularity {_num(sm['modularity'])}). "
                f"Cộng đồng lớn nhất là #{top[0]['community']} với {top[0]['size']} nút. "
                f"Các cộng đồng lớn nhất gồm {sizes}.")
    elif intent == "network_core" and metric == "k_core":
        names = {n["id"]: n["name"] for n in nodes if n["core_number"] == sm["max_core"]}
        core_ids = sm["max_core_nodes"]
        if not names or set(core_ids) != set(names) or len(core_ids) != len(names):
            return _deferred()
        text = (f"Lõi k-core cao nhất có bậc {sm['max_core']} gồm {len(core_ids)} nút: "
                + ", ".join(names[i] for i in core_ids) + ".")
        return _text_answer(summary, text, core_ids)
    elif intent != "network_metrics":
        return _deferred()
    elif metric == "small_world":
        sw = sm["small_world"]
        if sw["status"] != "comparison_available" or sw["scope"] != "largest_connected_component":
            return _deferred()
        text = ("So sánh thế giới nhỏ trên thành phần liên thông lớn nhất với mạng ngẫu nhiên bảo toàn bậc. "
                f"Hệ số phân cụm {_num(sw['observed_clustering'])} so với {_num(sw['random_mean_clustering'])} "
                f"(gamma {_num(sw['gamma'], 2)}). Độ dài đường đi trung bình "
                f"{_num(sw['observed_average_path_length'])} so với {_num(sw['random_mean_path_length'])} "
                f"(sigma {_num(sw['sigma'], 2)}).")
    elif metric == "average_path_length":
        text = (f"Trong thành phần liên thông lớn nhất ({sm['largest_component_size']} nút), "
                f"đường đi ngắn nhất trung bình dài {_num(sm['average_shortest_path_lcc'])} bước.")
    elif metric == "diameter":
        text = (f"Đường kính của thành phần liên thông lớn nhất ({sm['largest_component_size']} nút) "
                f"là {_num(sm['diameter_lcc'])} bước.")
    elif metric == "clustering":
        text = f"Hệ số cụm trung bình của mạng vô hướng đơn là {_num(sm['average_clustering'])}."
    elif metric == "modularity":
        text = f"Modularity của mạng vô hướng đơn là {_num(sm['modularity'])}."
    elif metric == "components":
        if request.analytics_scope == "largest_connected_component":
            text = f"Thành phần liên thông lớn nhất có {sm['largest_component_size']} nút."
        else:
            text = (f"Mạng vô hướng có {sm['components']} thành phần liên thông. "
                    f"Thành phần lớn nhất có {sm['largest_component_size']} nút.")
    else:
        return _deferred()
    return _text_answer(summary, text)
