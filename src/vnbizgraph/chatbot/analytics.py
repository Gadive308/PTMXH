"""Answer network-analysis questions from the stored, reproducible analytics results."""
import json
from math import isfinite

from ..api_models import AnalyticsResponse, NodeAnalyticsResponse

from ..storage import ROOT
from .contracts import AnswerClaim, GroundedAnswer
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
    source = f"Nguồn phân tích mạng từ snapshot {summary['snapshot'][:12]} tổng hợp nhiều thời điểm."
    claim = AnswerClaim(text, "graph", tuple(entity_ids))
    return GroundedAnswer(text + "\n" + source, (), claims=(claim,), entity_ids=claim.entity_ids,
                          qualifications=(source,))


def _ranking(request, summary, rows, metric):
    key = {"pagerank": "pagerank", "degree": "degree", "k_core": "core_number"}.get(metric)
    if not key or request.ranking not in ("ascending", "descending") or not request.limit:
        return _deferred()
    rows = [n for n in rows if request.expected_label in (None, "VNBusinessEntity", n["type"])]
    if not rows or any(not isfinite(n[key]) or n[key] < 0 for n in rows):
        return _deferred()
    descending = request.ranking == "descending"
    rows.sort(key=lambda n: (-n[key] if descending else n[key], n["name"], n["id"]))
    selected = rows[:request.limit]
    order = "giảm dần" if descending else "tăng dần"
    label = {"pagerank": "PageRank có hướng", "degree": "số láng giềng phân biệt", "k_core": "k-core"}[metric]
    population = {"Person": "cá nhân", "Organization": "tổ chức"}.get(request.expected_label, "nút")
    lines = [f"Top {len(selected)} {population} theo {label} ({order})"]
    for index, node in enumerate(selected, 1):
        value = _num(node[key], 8) if metric == "pagerank" else str(node[key])
        lines.append(f"{index}. {node['name']} — {value}")
    lines.append({
        "pagerank": "PageRank đo mức độ trung tâm dựa trên các liên kết trỏ đến mỗi nút và điểm của các "
                    "nút trỏ đến nó. Điểm này không xác nhận quyền lực, tài sản hay ảnh hưởng kinh doanh.",
        "degree": "Mỗi láng giềng chỉ được tính một lần, bất kể chiều và số quan hệ giữa hai nút. "
                  "Chỉ số này khác tổng bậc vào và bậc ra.",
        "k_core": "Chỉ số k là mức lõi cao nhất mà nút thuộc về. Mỗi nút trong lõi có ít nhất k láng giềng trong lõi.",
    }[metric])
    if request.expected_label in ("Person", "Organization"):
        lines.append("Điểm được tính trên toàn mạng trước khi lọc loại thực thể.")
    return _text_answer(summary, "\n".join(lines), [n["id"] for n in selected])


def answer_analytics(request):
    """Only historical snapshot aggregates without entity, relationship or temporal filters."""
    if (len(request.analytics) != 1 or request.mentions or request.relationship_hints
            or request.temporal.mode != "unspecified" or request.aggregation != "none"
            or request.clarification or request.context_references or request.hops
            or request.asks_existence or request.shared or request.discover_neighbors):
        return _deferred()
    metric = request.analytics[0]
    scope, projection = snapshot_scope(metric)
    if request.projection not in (None, projection) or request.analytics_scope not in (None, scope):
        return _deferred()
    if metric == "degree" and request.degree_definition != "distinct_neighbors":
        return _deferred()
    try:
        summary, nodes = _load_results()
        if request.intent == "ranking":
            return _ranking(request, summary, nodes, metric)
        if request.ranking != "none" or request.expected_label or request.limit:
            return _deferred()
        return _global(request.intent, summary, nodes, metric)
    except (OSError, KeyError, ValueError, TypeError, AttributeError, OverflowError):
        return _deferred()


def _global(intent, summary, nodes, metric):
    sm = summary["structural_metrics"]
    if intent == "community" and metric == "community":
        communities = sm["communities"]
        if not communities or sum(c["size"] for c in communities) != len(nodes):
            return _deferred()
        top = sorted(communities, key=lambda c: c["size"], reverse=True)[:3]
        sizes = ", ".join(f"#{c['community']} ({c['size']} nút)" for c in top)
        text = (f"Mạng có {len(communities)} cộng đồng Louvain (modularity {_num(sm['modularity'])}). "
                f"Các cộng đồng lớn nhất gồm {sizes}. Đây là các nhóm nút được xác định theo cấu trúc "
                "liên kết trên mạng vô hướng.")
    elif intent == "network_core" and metric == "k_core":
        names = {n["id"]: n["name"] for n in nodes if n["core_number"] == sm["max_core"]}
        core_ids = sm["max_core_nodes"]
        if not names or set(core_ids) != set(names) or len(core_ids) != len(names):
            return _deferred()
        text = (f"Lõi k-core cao nhất có bậc {sm['max_core']} gồm {len(core_ids)} nút. "
                + ", ".join(names[i] for i in core_ids) + ". "
                + f"Mỗi nút có ít nhất {sm['max_core']} láng giềng trong lõi này.")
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
                f"(sigma {_num(sw['sigma'], 2)}). Cần xem cả mức phân cụm và độ dài đường đi khi so sánh.")
    elif metric == "average_path_length":
        text = (f"Trong thành phần liên thông lớn nhất ({sm['largest_component_size']} nút), "
                f"đường đi ngắn nhất trung bình dài {_num(sm['average_shortest_path_lcc'])} bước. "
                "Mỗi bước nối hai nút kề nhau, không xét chiều. Giá trị trung bình chỉ tính các cặp nút trong thành phần này.")
    elif metric == "diameter":
        text = (f"Đường kính của thành phần liên thông lớn nhất ({sm['largest_component_size']} nút) "
                f"là {_num(sm['diameter_lcc'])} bước. Đây là khoảng cách ngắn nhất giữa hai nút xa nhau "
                "nhất trong thành phần này, không xét chiều.")
    elif metric == "clustering":
        text = (f"Hệ số phân cụm trung bình của mạng vô hướng đơn là {_num(sm['average_clustering'])}. "
                "Chỉ số này mô tả mức độ kết nối giữa các láng giềng của mỗi nút.")
    elif metric == "components":
        text = (f"Mạng vô hướng có {sm['components']} thành phần liên thông. "
                f"Thành phần lớn nhất có {sm['largest_component_size']} nút. "
                "Hai nút thuộc hai thành phần khác nhau không có đường đi nối chúng trong đồ thị này.")
    else:
        return _deferred()
    return _text_answer(summary, text)
