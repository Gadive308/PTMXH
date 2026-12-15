"""Answer network-analysis questions from the stored, reproducible analytics results."""
import json
from types import SimpleNamespace

from ..storage import ROOT
from .contracts import AnswerClaim, GroundedAnswer


def _load_results():
    summary = json.loads((ROOT / "results/network_analysis.json").read_text(encoding="utf-8-sig"))
    nodes = json.loads((ROOT / "results/node_metrics.json").read_text(encoding="utf-8-sig"))
    if not summary.get("snapshot") or summary["snapshot"] != nodes.get("snapshot"):
        raise ValueError("Analytics snapshot mismatch")
    verification = ROOT / "results/neo4j_verification.json"
    if verification.exists():
        verified = json.loads(verification.read_text(encoding="utf-8-sig"))
        if verified.get("snapshot") and verified["snapshot"] != summary["snapshot"]:
            raise ValueError("Analytics snapshot does not match verified graph snapshot")
    return summary, nodes


def _num(value, digits=4):
    if not isinstance(value, (int, float)):
        return "—"
    return f"{value:.{digits}f}".rstrip("0").rstrip(".").replace(".", ",")


def _text_answer(text, entity_ids=()):
    claim = AnswerClaim(text, "graph", tuple(entity_ids))
    return GroundedAnswer(text, (), status="success", claims=(claim,), entity_ids=tuple(entity_ids))


def _ranking(request, nodes):
    metric = request.analytics[0] if request.analytics else "pagerank"
    key = {"pagerank": "pagerank", "degree": "degree", "k_core": "core_number",
           "core_number": "core_number"}.get(metric)
    if key is None:
        return _text_answer(f"Chưa hỗ trợ xếp hạng theo {metric} từ kết quả phân tích mạng.")
    rows = [n for n in nodes.get("nodes", [])
            if isinstance(n.get(key), (int, float))
            and (not request.expected_label or n.get("type") == request.expected_label)]
    rows.sort(key=lambda n: (n[key], n.get("name", "")),
              reverse=request.ranking != "ascending")
    limit = min(request.limit or 5, 10, len(rows))
    selected = rows[:limit]
    if not selected:
        return _text_answer("Không có dữ liệu phù hợp để xếp hạng.")
    order = "giảm dần" if request.ranking != "ascending" else "tăng dần"
    label = {"pagerank": "PageRank", "degree": "bậc", "k_core": "k-core",
             "core_number": "k-core"}.get(metric, metric)
    lines = [f"Top {len(selected)} nút theo {label} ({order}):"]
    for index, node in enumerate(selected, 1):
        extra = f" (bậc {node.get('degree')})" if metric == "pagerank" else ""
        lines.append(f"{index}. {node.get('name', node.get('id'))} — {_num(node[key])}{extra}")
    return _text_answer("\n".join(lines), [n["id"] for n in selected])


def answer_analytics(request):
    """Build a deterministic answer for ranking/network metric/community/core intents."""
    try:
        summary, nodes = _load_results()
    except (OSError, ValueError):
        return GroundedAnswer("Kết quả phân tích mạng hiện chưa khả dụng.", (), status="deferred_analytics")
    metrics = list(request.analytics or [])
    intent = request.intent
    sm = summary.get("structural_metrics") or {}

    if intent == "ranking" or request.ranking != "none":
        return _ranking(request, nodes)

    if intent == "community" or "community" in metrics:
        communities = sm.get("communities") or []
        if not communities:
            return _text_answer("Chưa có dữ liệu cộng đồng trong kết quả phân tích mạng.")
        top = sorted(communities, key=lambda c: c.get("size", 0), reverse=True)[:3]
        sizes = ", ".join(f"#{c['community']} ({c['size']} nút)" for c in top)
        text = (f"Mạng có {len(communities)} cộng đồng Louvain (modularity {_num(sm.get('modularity'))}). "
                f"Các cộng đồng lớn nhất: {sizes}.")
        return _text_answer(text)

    if intent == "network_core" or "k_core" in metrics:
        names = {n["id"]: n.get("name", n["id"]) for n in nodes.get("nodes", [])}
        core_ids = sm.get("max_core_nodes") or []
        core_names = [names.get(i, i) for i in core_ids]
        text = (f"Lõi k-core cao nhất của mạng có bậc {sm.get('max_core')} gồm {len(core_ids)} nút: "
                + ", ".join(core_names[:8]) + ("." if len(core_names) <= 8 else ", …."))
        return _text_answer(text, core_ids)

    if "small_world" in metrics:
        sw = sm.get("small_world") or {}
        if sw.get("status") == "comparison_available":
            text = (
                "Trên thành phần liên thông lớn nhất, mạng có đặc tính thế giới nhỏ: "
                f"hệ số clustering quan sát {_num(sw.get('observed_clustering'))} so với mạng ngẫu nhiên "
                f"{_num(sw.get('random_mean_clustering'))} (gamma {_num(sw.get('gamma'), 2)}); "
                f"đường đi trung bình {_num(sw.get('observed_average_path_length'))} so với "
                f"{_num(sw.get('random_mean_path_length'))} (sigma {_num(sw.get('sigma'), 2)})."
            )
            return _text_answer(text)

    if "average_path_length" in metrics:
        text = (
            f"Trong thành phần liên thông lớn nhất, đường đi ngắn nhất trung bình là "
            f"{_num(sm.get('average_shortest_path_lcc'))} bước (đường kính {sm.get('diameter_lcc')} bước; "
            f"{sm.get('nodes')} nút, {sm.get('edges')} cạnh)."
        )
        return _text_answer(text)

    if "clustering" in metrics:
        text = (f"Hệ số clustering trung bình của mạng là {_num(sm.get('average_clustering'))}; "
                f"transitivity là {_num(sm.get('transitivity'))}.")
        return _text_answer(text)

    if "components" in metrics:
        sizes = sorted(summary.get("component_sizes") or [], reverse=True)
        text = f"Mạng có {sm.get('components')} thành phần liên thông"
        if sizes:
            text += f"; thành phần lớn nhất có {sizes[0]} nút"
        return _text_answer(text + ".")

    if "degree" in metrics:
        degrees = [n.get("degree", 0) for n in nodes.get("nodes", []) if isinstance(n.get("degree"), (int, float))]
        if degrees:
            text = (f"Bậc trung bình của các nút là {_num(sum(degrees) / len(degrees), 2)}; "
                    f"bậc cao nhất là {max(degrees)} và thấp nhất là {min(degrees)}.")
            return _text_answer(text)

    if "centrality" in metrics:
        return _text_answer("Betweenness/closeness centrality chưa được tính trong bộ kết quả phân tích mạng hiện tại.")

    return _text_answer("Chưa có số liệu phân tích mạng phù hợp cho yêu cầu này.")
