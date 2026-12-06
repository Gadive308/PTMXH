"""Frontend projection of one retrieval and its answer, without another database read."""
from .contracts import AnswerCoverage, GraphView


class RetrievalGraphSerializer:
    def project(self, result):
        data, bundle, answer = result.retrieval, result.evidence, result.answer
        nodes = {n["id"]: n for n in data.nodes} if data else {}
        edges = {r["id"]: r for r in data.relationships} if data else {}
        uncertain = []
        for path in data.uncertain_paths if data else ():
            nodes.update((n["id"], n) for n in path["nodes"])
            edges.update((e["id"], e) for e in path["relationships"])
            uncertain.append({"nodes": [n["id"] for n in path["nodes"]],
                              "relationships": [e["id"] for e in path["relationships"]]})
        count = data.aggregation if data and data.status == "success" else None
        return GraphView(nodes=tuple(nodes[k] for k in sorted(nodes)),
                         relationships=tuple(edges[k] for k in sorted(edges)),
                         paths=tuple(data.paths) if data else (), uncertain_paths=tuple(uncertain),
                         at_row_limit=result.at_row_limit, graph_status=result.status,
                         evidence_state=bundle.state if bundle else "not_applicable",
                         path_evidence=bundle.paths if bundle else (), references=bundle.references if bundle else (),
                         selected_evidence=bundle.selected if bundle else (),
                         citations=answer.citations if answer else (), coverage=answer.coverage if answer else AnswerCoverage(),
                         context_truncated=bool(result.context and result.context.truncated),
                         evidence_limits=bundle.limitations if bundle else (),
                         evidence_issues=bundle.issues if bundle else (), edge_evidence=bundle.edges if bundle else (),
                         context_outcome=result.context.diagnostics.outcome if result.context and result.context.diagnostics else "unavailable",
                         row_limit=result.plan.limit if result.plan else None,
                         max_hops=result.plan.max_hops if result.plan else None,
                         binding_ids=result.plan.entity_ids if result.plan else (),
                         count=count["count"] if count is not None else None,
                         count_unit=result.plan.count_target if count is not None else None)
