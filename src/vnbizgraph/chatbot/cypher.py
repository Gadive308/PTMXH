"""Compile Phase 4.5 plans into bounded reads. Execution accepts plans only."""
from dataclasses import dataclass, field
from datetime import date
import re
from time import perf_counter
from typing import Literal, NotRequired, TypedDict

from neo4j.exceptions import DriverError, Neo4jError

from .config import Settings
from .database import GraphConnection
from .entity_linking import normalize
from .query_planning import QueryPlan
from .schema import SchemaManager


class PlanRejected(ValueError):
    def __init__(self, status, reason):
        super().__init__(reason)
        self.status = status


@dataclass(frozen=True)
class Compiled:
    statement: str
    parameters: dict


class NodeRecord(TypedDict):
    id: str
    name: str
    labels: list[str]
    aliases: NotRequired[list[str] | None]


class EdgeRecord(TypedDict):
    id: str
    type: str
    source: str
    target: str
    event_year: str | None
    temporal_status: list[str] | None
    review_status: str | None
    evidence_ids: list[str] | None


class PathIds(TypedDict):
    nodes: list[str]
    relationships: list[str]


class UncertainPath(TypedDict):
    nodes: list[NodeRecord]
    relationships: list[EdgeRecord]


class Count(TypedDict):
    count: int


RetrievalStatus = Literal["success", "empty", "insufficient_temporal_evidence", "resource_limit",
                          "clarification_required", "unsupported_operation", "deferred_analytics",
                          "invalid_plan", "database_error"]


@dataclass
class Retrieval:
    status: RetrievalStatus
    reason: str = ""
    nodes: list[NodeRecord] = field(default_factory=list)
    relationships: list[EdgeRecord] = field(default_factory=list)
    paths: list[PathIds] = field(default_factory=list)
    aggregation: Count | None = None
    uncertain_paths: list[UncertainPath] = field(default_factory=list)
    existence: Literal["supported", "unknown"] | None = None
    clarification_kind: str | None = None


@dataclass(frozen=True)
class Execution:
    result: Retrieval
    compiled: Compiled | None
    compilation_ms: float
    retrieval_ms: float | None


_TEMPLATES = {"entity_info": "entity_by_id", "direct_relationship": "neighbors", "multi_hop": "typed_path",
              "path_search": "bounded_path", "aggregation": "aggregate", "ranking": "analytics",
              "network_metrics": "analytics", "community": "analytics", "network_core": "analytics"}

# Person-to-organization offices represented in the schema.
_OFFICES = {"CEO_OF", "DEPUTY_CEO_OF", "CFO_OF", "COO_OF", "DIRECTOR_OF", "CHAIRPERSON_OF",
            "VICE_CHAIRPERSON_OF", "BOARD_MEMBER_OF", "PRESIDENT_OF"}


def _require(condition, reason):
    if not condition:
        raise PlanRejected("invalid_plan", reason)


OCCURRENCE_TYPES = frozenset({"FOUNDED", "ACQUIRED", "ACQUIRED_STAKE_IN", "DIVESTED",
                              "MERGED_INTO", "APPOINTED", "DISMISSED", "RESIGNED_FROM"})


def asks_past_occurrence(constraint):
    return constraint.mode == "historical" and normalize(constraint.phrase or "") in {"tung", "da tung", "truoc day"}


def _temporal(constraint, params):
    """Three-valued predicate: null means this path cannot be dated sufficiently."""
    mode = constraint.mode
    if mode == "unspecified":
        return "true"
    if mode == "current":
        # A snapshot saying 'current' has no guaranteed end date or real-time verification.
        return "null"
    if mode == "historical":
        params["this_year"] = date.today().year
        params["occurrences"] = sorted(OCCURRENCE_TYPES) if asks_past_occurrence(constraint) else []
        predicate = """CASE WHEN 'historical' IN coalesce(r.temporal_status, [])
                       OR (r.event_year IS NULL AND type(r) IN $occurrences)
                       OR toInteger(r.event_year) < $this_year THEN true ELSE null END"""
    else:
        phrase = normalize(constraint.phrase or "")
        year = r"(?:nam\s+)?(\d{4})"
        formats = {"range": rf"(?:tu\s+)?{year}\s*(?:den|[-–])\s*{year}",
                   "before": rf"truoc\s+{year}", "after": rf"sau\s+{year}",
                   "since": rf"tu\s+{year}", "until": rf"den\s+{year}",
                   "as_of": rf"(?:(?:vao|tai)\s+)?{year}"}
        match = re.fullmatch(formats[mode], phrase)
        if not match:
            raise PlanRejected("unsupported_operation", "Only explicit year constraints can be compiled")
        params["year"] = int(match[1])
        op = {"as_of": "=", "before": "<", "after": ">", "since": ">=", "until": "<=", "range": ">="}[mode]
        predicate = f"toInteger(r.event_year) {op} $year"
        if mode == "range":
            params["end_year"] = int(match[2])
            _require(params["end_year"] >= params["year"], "Reversed year range")
            predicate += " AND toInteger(r.event_year) <= $end_year"
    return f"all(r IN relationships(p) WHERE {predicate})"


class ControlledCypher:
    def __init__(self, schema: SchemaManager, settings: Settings):
        self.schema = schema
        self.settings = settings

    def compile(self, plan: QueryPlan) -> Compiled:
        try:
            plan = QueryPlan.model_validate_json(plan.model_dump_json())
        except (AttributeError, ValueError, TypeError) as exc:
            raise PlanRejected("invalid_plan", "Malformed structured plan") from exc
        req = plan.request
        _require(plan.limit <= self.settings.max_query_results and plan.max_hops <= self.settings.max_hops,
                 "Plan exceeds configured bounds")
        labels = [req.expected_label, *(m.label for m in req.mentions)]
        _require(all(label is None or self.schema.has_label(label) for label in labels), "Unknown node label")
        hints = set(req.relationship_hints)
        _require(hints <= self.schema.relationship_types, "Unknown relationship type")
        patterns = {p for rel in hints for p in self.schema.patterns_for(rel)}
        if plan.state == "clarification" or req.clarification or req.context_references or req.intent == "ambiguous":
            raise PlanRejected("clarification_required", plan.reason or req.clarification or "Ambiguous request")
        if plan.state != "ready" or req.intent == "out_of_scope":
            raise PlanRejected("unsupported_operation", plan.reason or "Plan is not executable")
        template = "shared_neighbor" if req.shared and req.intent == "multi_hop" else _TEMPLATES.get(req.intent)
        _require(set(plan.allowed_patterns) == patterns and template == plan.template,
                 "Template or allowed patterns conflict with request")
        _require(not req.discover_neighbors or plan.template == "bounded_path", "Invalid discovery template")
        _require(req.limit is None or plan.limit == req.limit, "Requested limit changed")
        _require(tuple(req.mentions) == tuple(link.mention for link in plan.links), "Mention/link mismatch")
        for link in plan.links:
            if link.status != "resolved":
                raise PlanRejected("clarification_required", "Unresolved entity")
            _require(len(link.candidates) == 1 and link.resolved.id and link.resolved.labels
                     and set(link.resolved.labels) <= self.schema.labels
                     and (not link.mention.label or link.mention.label in link.resolved.labels), "Invalid linked entity")
        ids = list(plan.entity_ids)
        _require(ids == [link.resolved.id for link in plan.links], "Entity bindings differ from links")
        if plan.template == "analytics":
            raise PlanRejected("deferred_analytics", "Planned for Phase 6")
        if req.ranking != "none" or req.analytics or req.aggregation not in ("none", "count"):
            raise PlanRejected("unsupported_operation", "Missing supported measure, grouping or ranking semantics")
        _require((plan.template == "aggregate") == (req.aggregation == "count"), "Aggregation mismatch")
        _require((plan.count_target is not None) == (plan.template == "aggregate"), "Missing or unexpected count target")
        if req.asks_existence:
            _require(req.intent == "direct_relationship" and len(ids) == 2 and req.expected_label is None,
                     "Existence check requires two bound endpoints")
        bounded = plan.template == "bounded_path" or (plan.count_target == "path" and not plan.steps)
        _require(bounded == (plan.path_direction == "both"), "Path direction mismatch")
        if plan.count_target == "path":
            _require(len(ids) == len(set(ids)) == 2 and req.hops == plan.max_hops,
                     "Path count requires two distinct endpoints and explicit depth")
        params = {"ids": ids, "limit": plan.limit, "expected": req.expected_label}
        expected = "($expected IS NULL OR $expected IN labels(n))"
        if plan.template == "entity_by_id" or (plan.count_target == "node" and not ids and not hints):
            _require(not plan.steps and not hints and plan.max_hops == 0 and not req.hops, "Unexpected traversal")
            if req.temporal.mode != "unspecified":
                raise PlanRejected("insufficient_temporal_evidence", "Entity records have no validity interval")
            statement = "MATCH (n:VNBusinessEntity) WHERE " + expected
            if plan.template == "aggregate":
                return Compiled(statement + " RETURN count(n) AS value, 0 AS unknown", params)
            _require(ids, "Entity lookup requires IDs")
            params["bindings"] = [{"id": l.resolved.id, "labels": l.resolved.labels} for l in plan.links]
            base = (statement + " AND any(b IN $bindings WHERE n.id=b.id "
                    "AND all(x IN b.labels WHERE x IN labels(n)))")
            node_return = base + (" RETURN true AS supported, null AS priority, "
                                  "[n{.id,.name,.aliases,labels:labels(n)}] AS nodes, null AS edges")
            if req.intent != "entity_info" or hints or plan.steps:
                return Compiled(node_return, params)
            params["first_labels"] = list(plan.links[0].resolved.labels)
            params["highlight_limit"] = 8
            highlight = (
                "MATCH (a:VNBusinessEntity)-[r]-(m:VNBusinessEntity) "
                "WHERE a.id=$ids[0] AND all(x IN $first_labels WHERE x IN labels(a)) "
                "AND r.dataset='vnbizgraph' "
                "WITH a, r, m, CASE type(r) WHEN 'CEO_OF' THEN 0 "
                "WHEN 'CHAIRPERSON_OF' THEN 1 WHEN 'FOUNDED' THEN 2 "
                "WHEN 'SUBSIDIARY_OF' THEN 3 WHEN 'OWNS' THEN 4 "
                "WHEN 'LISTED_ON' THEN 5 ELSE 10 END AS priority "
                "ORDER BY priority, r.id "
                "WITH a, type(r) AS rel, priority, collect({r: r, m: m})[0..2] AS pairs "
                "UNWIND pairs AS pair "
                "WITH a, priority, pair.r AS r, pair.m AS m "
                "RETURN true AS supported, priority, "
                "[a{.id,.name,.aliases,labels:labels(a)}, m{.id,.name,labels:labels(m)}] AS nodes, "
                "[r{.id,type:type(r),source:startNode(r).id,target:endNode(r).id,"
                ".event_year,.temporal_status,.review_status,.evidence_ids}] AS edges "
                "ORDER BY priority, r.id LIMIT $highlight_limit"
            )
            return Compiled(node_return + " UNION ALL " + highlight, params)

        conditions = ["all(r IN relationships(p) WHERE r.dataset='vnbizgraph')", expected]
        if plan.distinct_endpoints:
            _require(plan.template == "aggregate" and not ids and hints == {"SUBSIDIARY_OF"}
                     and plan.max_hops == 1, "Invalid population constraint")
            conditions.append("a <> n")
        if ids:
            params["first_labels"] = plan.links[0].resolved.labels
            conditions += ["a.id=$ids[0]", "all(x IN $first_labels WHERE x IN labels(a))"]
        if len(ids) == 2:
            params["last_labels"] = plan.links[1].resolved.labels
            conditions += ["n.id=$ids[1]", "all(x IN $last_labels WHERE x IN labels(n))"]
        _require(len(ids) <= 2 and plan.max_hops >= 1, "Invalid traversal bounds")
        if plan.template == "shared_neighbor":
            founder = req.shared == "founder"
            anchor_label, middle_label = ("Organization", "Person") if founder else ("Person", "Organization")
            _require(len(set(ids)) == len(ids) == 2 and plan.max_hops == req.hops == 2 and not plan.steps
                     and req.expected_label == middle_label and all(anchor_label in l.resolved.labels for l in plan.links)
                     and hints == (set() if req.shared == "affiliation" else {"FOUNDED"}), "Invalid shared role")
            types = _OFFICES if req.shared == "affiliation" else {"FOUNDED"}
            params["roles"] = sorted(rel for s, rel, t in self.schema.pattern_counts
                                     if rel in types and "Person" in s and "Organization" in t)
            middle = "(m:VNBusinessEntity)"
            pattern = "(a:VNBusinessEntity)" + (f"<-[x]-{middle}-[y]->" if founder else f"-[x]->{middle}<-[y]-") + "(n:VNBusinessEntity)"
            conditions[conditions.index(expected)] = "$expected IN labels(m)"
            conditions += ["type(x) IN $roles", "type(y) IN $roles"]
        elif plan.template == "bounded_path" or (plan.template == "aggregate" and not plan.steps):
            _require(not plan.steps, "Unexpected fixed steps")
            if plan.template == "bounded_path" or (plan.count_target == "path" and len(ids) == 2):
                endpoints = 1 if req.discover_neighbors else 2
                _require(len(ids) == len(set(ids)) == endpoints and (not req.hops or req.hops == plan.max_hops), "Invalid path endpoints or bound")
                if req.discover_neighbors:
                    _require(not hints and req.hops == plan.max_hops, "Discovery requires explicit depth")
                    conditions.append("n <> a")
                # Neo4j requires a literal depth. Select a predeclared fragment by validated bound.
                depth = ("1..1", "1..2", "1..3", "1..4")[plan.max_hops - 1]
                pattern = f"(a:VNBusinessEntity)-[*{depth}]-(n:VNBusinessEntity)"
            elif not ids and plan.max_hops == 1 and (len(hints) == 1 or plan.count_target == "relationship"):
                pattern = "(a:VNBusinessEntity)-[edge]->(n:VNBusinessEntity)"
            elif ids and not hints and plan.count_target == "relationship" and plan.max_hops == 1:
                pattern = "(a:VNBusinessEntity)-[edge]-(n:VNBusinessEntity)"
            else:
                raise PlanRejected("unsupported_operation", "Count requires a defined population or typed steps")
            permitted = patterns if hints else self.schema.pattern_counts
            params["patterns"] = [{"s": s, "t": t, "rel": rel} for s,rel,t in sorted(permitted)]
            conditions.append("all(r IN relationships(p) WHERE any(b IN $patterns WHERE type(r)=b.rel "
                              "AND all(x IN b.s WHERE x IN labels(startNode(r))) "
                              "AND all(x IN b.t WHERE x IN labels(endNode(r)))))")
            if hints:
                params["types"] = sorted(hints)
                conditions.append("all(t IN $types WHERE any(r IN relationships(p) WHERE type(r)=t))")
        else:
            _require(ids and len(plan.steps) == plan.max_hops and {s.relationship for s in plan.steps} == hints,
                     "Missing bound anchor or mismatched steps")
            _require(plan.template != "neighbors" or plan.max_hops == 1, "Direct plan requires one step")
            _require(plan.template != "typed_path" or plan.max_hops >= 2, "Multi-hop plan requires multiple steps")
            pattern = "(a:VNBusinessEntity)"
            previous = set(plan.links[0].resolved.labels)
            for i, step in enumerate(plan.steps):
                s, t = step.stored_source, step.stored_target
                _require((s, step.relationship, t) in patterns, "Invalid stored direction or endpoint labels")
                outgoing = step.direction == "outgoing"
                start, end = (s,t) if outgoing else (t,s)
                _require(previous == set(start), "Disconnected step or incorrect anchor label")
                previous = set(end)
                node = "n" if i+1 == len(plan.steps) else f"v{i}"
                connector = f"-[r{i}]->" if outgoing else f"<-[r{i}]-"
                pattern += connector + f"({node}:VNBusinessEntity)"
                params[f"type{i}"] = step.relationship
                params[f"labels{i}"] = end
                conditions += [f"type(r{i})=$type{i}", f"all(x IN $labels{i} WHERE x IN labels({node}))"]
            _require(not req.expected_label or req.expected_label in previous, "Wrong final label")
            _require(len(ids) != 2 or previous == set(plan.links[1].resolved.labels), "Wrong final endpoint")
        if plan.template == "aggregate":
            if plan.count_target == "node":
                raise PlanRejected("unsupported_operation", "A relationship count needs a directed endpoint or unit")
            if plan.count_target == "relationship" and plan.max_hops != 1:
                raise PlanRejected("unsupported_operation", "Specify which relationship in the path to count")
            if not ids and plan.count_target == "relationship" and req.expected_label not in (None, "VNBusinessEntity"):
                applicable = patterns or self.schema.pattern_counts
                if not all(req.expected_label in source and req.expected_label in target
                           for source, _, target in applicable):
                    raise PlanRejected("clarification_required", "Specify which endpoint the label restricts")
            if plan.count_target in ("source", "target"):
                if plan.steps:
                    reached = "target" if plan.steps[-1].direction == "outgoing" else "source"
                    _require(plan.count_target == reached, "Count role conflicts with the selected endpoint")
                elif req.expected_label:
                    side = 0 if plan.count_target == "source" else 2
                    _require(any(req.expected_label in pattern[side] for pattern in patterns), "Incompatible count label")
                if not ids and plan.count_target == "source":
                    conditions[conditions.index(expected)] = "($expected IS NULL OR $expected IN labels(a))"
        base = "MATCH p=" + pattern + " WHERE " + " AND ".join(conditions)
        verdict = _temporal(req.temporal, params)
        base += " WITH p,n," + verdict + " AS supported WHERE supported OR supported IS NULL"
        if req.discover_neighbors:
            base += " LIMIT $limit"
        if plan.template == "aggregate":
            unit = {"source": "startNode(last(relationships(p))).id", "target": "endNode(last(relationships(p))).id",
                    "relationship": "last(relationships(p)).id", "path": "p"}[plan.count_target]
            if plan.count_target == "path":
                params["budget"] = self.settings.max_query_results
                base += " WITH p,supported LIMIT $budget + 1"
                return Compiled(base + " RETURN count(*) > $budget AS over_budget, "
                                "count(DISTINCT CASE WHEN supported THEN p END) AS value, "
                                "count(CASE WHEN supported IS NULL THEN 1 END) AS unknown", params)
            return Compiled(base + f" RETURN count(DISTINCT CASE WHEN supported THEN {unit} END) AS value, "
                            "count(CASE WHEN supported IS NULL THEN 1 END) AS unknown", params)
        return Compiled(base + " RETURN supported, [v IN nodes(p) | v{.id,.name,labels:labels(v)}] AS nodes, "
                        "[r IN relationships(p) | r{.id,type:type(r),source:startNode(r).id,target:endNode(r).id,"
                        ".event_year,.temporal_status,.review_status,.evidence_ids}] AS edges "
                        "ORDER BY (supported IS NULL), length(p) LIMIT $limit", params)

    def execute(self, graph: GraphConnection, plan: QueryPlan) -> Retrieval:
        return self.execute_detailed(graph, plan).result

    def execute_detailed(self, graph: GraphConnection, plan: QueryPlan) -> Execution:
        started = perf_counter()
        try:
            compiled = self.compile(plan)
        except PlanRejected as exc:
            result = Retrieval(exc.status, str(exc), clarification_kind=getattr(plan, "clarification_kind", None))
            return Execution(result, None, (perf_counter() - started) * 1000, None)
        read_start = perf_counter()
        try:
            rows = graph._read(compiled.statement, compiled.parameters)
        except (Neo4jError, DriverError, OSError):
            result = Retrieval("database_error", "Neo4j read failed")
        else:
            result = self._collect(plan, rows)
        return Execution(result, compiled, (read_start - started) * 1000, (perf_counter() - read_start) * 1000)

    @staticmethod
    def _collect(plan, rows) -> Retrieval:
        nodes, edges, paths = {}, {}, []
        uncertain_paths = []
        for row in rows:
            if "value" in row:
                if row.get("over_budget"):
                    return Retrieval("resource_limit", "Số đường vượt ngân sách đếm. Vui lòng giảm số bước tối đa.")
                if row["unknown"]:
                    return Retrieval("insufficient_temporal_evidence", "Cannot establish an exact count")
                return Retrieval("success", aggregation={"count": row["value"]})
            if row.get("supported", True) is None:
                uncertain_paths.append({"nodes": row["nodes"], "relationships": row["edges"] or []})
                continue
            nodes.update((n["id"], n) for n in row["nodes"])
            row_edges = row.get("edges") or []
            edges.update((r["id"], r) for r in row_edges)
            if row_edges:
                paths.append({"nodes": [n["id"] for n in row["nodes"]],
                              "relationships": [r["id"] for r in row_edges]})
        status = "success" if nodes else "insufficient_temporal_evidence" if uncertain_paths else "empty"
        reason = "Some candidate paths lack temporal support" if uncertain_paths else ""
        if status == "empty":
            reason = "Không tìm thấy bằng chứng phù hợp trong đồ thị."
        existence = None
        if plan.request.asks_existence:
            existence = "supported" if paths else "unknown"
        return Retrieval(status, reason, list(nodes.values()), list(edges.values()), paths,
                         uncertain_paths=uncertain_paths, existence=existence)
