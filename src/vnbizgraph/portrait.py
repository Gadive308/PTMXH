"""Read-only entity profile ("graph portrait") assembled from Neo4j and analytics."""
import json
import threading
from datetime import datetime, timezone

from neo4j.exceptions import DriverError, Neo4jError
from pydantic import BaseModel

from .chatbot.config import Settings
from .chatbot.models import create_model

SCHEMA_VERSION = 1
OVERVIEW_CACHE: dict[tuple[str, str], "PortraitOverviewResponse"] = {}
_CACHE_LOCK = threading.Lock()


class PortraitPage(BaseModel):
    language: str
    page_id: int | None = None
    title: str | None = None
    url: str | None = None
    revision_id: int | None = None
    revision_url: str | None = None


class PortraitIdentity(BaseModel):
    id: str
    name: str
    labels: list[str]
    entity_type: str
    aliases: list[str]
    pages: list[PortraitPage]
    identity_status: str | None
    identity_method: str | None
    in_vietnam_scope: bool | None
    merged_ids: list[str]
    snapshot: str | None


class PortraitMetrics(BaseModel):
    degree: int
    in_degree: int
    out_degree: int
    pagerank: float | None
    pagerank_rank: int | None
    pagerank_percentile: float | None
    degree_percentile: float | None
    same_type_pagerank_percentile: float | None
    community_pagerank_percentile: float | None
    community: int | None
    core_number: int | None
    local_core_number: int | None
    cross_community: int
    neighborhood_diversity: int


class PortraitEntity(BaseModel):
    id: str
    name: str
    labels: list[str]


class PortraitCommunity(BaseModel):
    id: int | None
    size: int | None
    internal_edges: int | None
    max_local_core: int | None
    central_nodes: list[PortraitEntity]
    cross_community_connections: int


class PortraitRelationship(BaseModel):
    id: str
    type: str
    direction: str
    source: str
    target: str
    neighbor: PortraitEntity
    event_year: str | None
    temporal_status: list[str]
    review_status: str | None
    evidence_count: int


class PortraitGroup(BaseModel):
    type: str
    direction: str
    count: int


class PortraitPathEdge(BaseModel):
    id: str
    type: str
    source: str
    target: str


class PortraitPath(BaseModel):
    hop: int
    target: PortraitEntity
    intermediates: list[PortraitEntity]
    edges: list[PortraitPathEdge]


class PortraitHop(BaseModel):
    hop: int
    distinct_nodes: int


class PortraitMultihop(BaseModel):
    hop_distribution: list[PortraitHop]
    paths: list[PortraitPath]


class PortraitTimelineEvent(BaseModel):
    relationship_id: str
    event_year: str
    type: str
    direction: str
    neighbor: PortraitEntity
    review_status: str | None
    temporal_status: list[str]


class PortraitDataQuality(BaseModel):
    relationship_count: int
    relationships_with_evidence: int
    relationships_without_evidence: int
    relationships_with_event_year: int
    by_review_status: dict[str, int]
    missing_identity_fields: list[str]
    limitations: list[str]


class NodePortraitResponse(BaseModel):
    schema_version: int
    snapshot: str
    generated_at: str
    identity: PortraitIdentity
    metrics: PortraitMetrics
    community: PortraitCommunity
    relationships: list[PortraitRelationship]
    relationship_groups: list[PortraitGroup]
    relationship_total: int
    relationships_truncated: bool
    multihop: PortraitMultihop
    timeline: list[PortraitTimelineEvent]
    data_quality: PortraitDataQuality


class PortraitOverviewResponse(BaseModel):
    schema_version: int
    entity_id: str
    status: str
    overview: str
    model: str
    generated_at: str
    cached: bool
    limitations: list[str]


def _entity_type(labels: list[str]) -> str:
    if "Person" in labels:
        return "Person"
    if "Organization" in labels:
        return "Organization"
    return "Other"


def _entity(row_id, name, labels) -> PortraitEntity:
    return PortraitEntity(
        id=row_id,
        name=name or row_id,
        labels=list(labels or []),
    )


def _parse_pages(raw) -> list[PortraitPage]:
    if not raw:
        return []
    try:
        records = json.loads(raw) if isinstance(raw, str) else raw
    except (TypeError, ValueError):
        return []
    if not isinstance(records, list):
        return []
    pages = []
    for record in records:
        if not isinstance(record, dict):
            continue
        pages.append(PortraitPage(
            language=str(record.get("language") or ""),
            page_id=record.get("page_id"),
            title=record.get("title"),
            url=record.get("url"),
            revision_id=record.get("revision_id"),
            revision_url=record.get("revision_url"),
        ))
    return pages


def _percentile(values: list[float], value: float | None) -> float | None:
    if value is None or not values:
        return None
    lower = sum(1 for item in values if item < value)
    return round(lower / len(values) * 100, 2)


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _read(graph, statement: str, parameters: dict):
    return graph._read(statement, parameters)


def _identity_rows(graph, entity_id: str):
    return _read(graph, """
    MATCH (n:VNBusinessEntity {id: $entity_id})
    RETURN n.id AS id, n.name AS name, labels(n) AS labels,
           n.aliases AS aliases, n.pages_json AS pages_json,
           n.identity_status AS identity_status,
           n.identity_method AS identity_method,
           n.in_vietnam_scope AS in_vietnam_scope,
           n.merged_ids AS merged_ids,
           n.snapshot AS snapshot
    LIMIT 1
    """, {"entity_id": entity_id})


def _edge_rows(graph, entity_id: str, limit: int):
    return _read(graph, """
    MATCH (a:VNBusinessEntity {id: $entity_id})-[r]-(b:VNBusinessEntity)
    WHERE r.dataset = 'vnbizgraph'
    RETURN r.id AS id, type(r) AS type,
           startNode(r).id AS source, endNode(r).id AS target,
           startNode(r).id = $entity_id AS outgoing,
           r.event_year AS event_year,
           r.temporal_status AS temporal_status,
           r.review_status AS review_status,
           CASE WHEN r.evidence_ids IS NULL THEN 0
                ELSE size(r.evidence_ids) END AS evidence_count,
           b.id AS neighbor_id, b.name AS neighbor_name,
           labels(b) AS neighbor_labels
    ORDER BY id
    LIMIT $edge_limit
    """, {"entity_id": entity_id, "edge_limit": limit})


def _group_rows(graph, entity_id: str):
    return _read(graph, """
    MATCH (a:VNBusinessEntity {id: $entity_id})-[r]-(b:VNBusinessEntity)
    WHERE r.dataset = 'vnbizgraph'
    RETURN type(r) AS type, startNode(r).id = $entity_id AS outgoing,
           count(*) AS count
    """, {"entity_id": entity_id})


def _quality_rows(graph, entity_id: str):
    return _read(graph, """
    MATCH (a:VNBusinessEntity {id: $entity_id})-[r]-(b:VNBusinessEntity)
    WHERE r.dataset = 'vnbizgraph'
    RETURN r.review_status AS review_status, count(*) AS count,
           sum(CASE WHEN r.evidence_ids IS NULL OR size(r.evidence_ids) = 0
                    THEN 1 ELSE 0 END) AS missing_evidence,
           sum(CASE WHEN r.event_year IS NULL OR r.event_year = ''
                    THEN 0 ELSE 1 END) AS with_year
    """, {"entity_id": entity_id})


def _neighbor_ids(graph, entity_id: str):
    return _read(graph, """
    MATCH (a:VNBusinessEntity {id: $entity_id})-[r]-(b:VNBusinessEntity)
    WHERE r.dataset = 'vnbizgraph'
    RETURN DISTINCT b.id AS id
    """, {"entity_id": entity_id})


def _hop_rows(graph, entity_id: str, hops: int):
    return _read(graph, f"""
    MATCH (a:VNBusinessEntity {{id: $entity_id}})
    MATCH (b:VNBusinessEntity)
    MATCH p = shortestPath((a)-[*1..{hops}]-(b))
    WHERE b <> a
      AND all(r IN relationships(p) WHERE r.dataset = 'vnbizgraph')
    RETURN length(p) AS hop, count(*) AS count
    ORDER BY hop
    """, {"entity_id": entity_id})


def _path_rows(graph, entity_id: str, hops: int, limit: int):
    return _read(graph, f"""
    MATCH p = (a:VNBusinessEntity {{id: $entity_id}})-[*2..{hops}]-(b:VNBusinessEntity)
    WHERE b <> a AND all(r IN relationships(p) WHERE r.dataset = 'vnbizgraph')
    RETURN length(p) AS hop,
           b.id AS target_id, b.name AS target_name,
           labels(b) AS target_labels,
           [n IN nodes(p)[1..-1] | {{id: n.id, name: n.name,
                                    labels: labels(n)}}] AS intermediates,
           [r IN relationships(p) | {{id: r.id, type: type(r),
                                      source: startNode(r).id,
                                      target: endNode(r).id}}] AS edges
    ORDER BY hop, target_id
    LIMIT $path_limit
    """, {"entity_id": entity_id, "path_limit": limit})


def _timeline_rows(graph, entity_id: str, limit: int):
    return _read(graph, """
    MATCH (a:VNBusinessEntity {id: $entity_id})-[r]-(b:VNBusinessEntity)
    WHERE r.dataset = 'vnbizgraph'
      AND r.event_year IS NOT NULL AND r.event_year <> ''
    RETURN r.id AS id, r.event_year AS event_year, type(r) AS type,
           startNode(r).id = $entity_id AS outgoing,
           r.review_status AS review_status,
           r.temporal_status AS temporal_status,
           b.id AS neighbor_id, b.name AS neighbor_name,
           labels(b) AS neighbor_labels
    ORDER BY event_year, id
    LIMIT $row_limit
    """, {"entity_id": entity_id, "row_limit": limit})


def _evidence_excerpts(graph, relationship_ids: list[str]) -> dict[str, str]:
    if not relationship_ids:
        return {}
    rows = _read(graph, """
    MATCH (s:VNBusinessEntity)-[r]->(t:VNBusinessEntity)
    WHERE r.id IN $ids
    RETURN r.id AS id, r.evidence_json AS evidence_json
    """, {"ids": relationship_ids})
    excerpts = {}
    for row in rows:
        raw = row.get("evidence_json")
        try:
            records = json.loads(raw) if isinstance(raw, str) else raw
        except (TypeError, ValueError):
            continue
        if not isinstance(records, list):
            continue
        for record in records:
            if not isinstance(record, dict):
                continue
            text = record.get("text") or record.get("raw_excerpt")
            if isinstance(text, str) and text.strip():
                excerpts[row["id"]] = " ".join(text.split())[:280]
                break
    return excerpts


def _metrics(metric: dict | None, nodes: list[dict], entity_type: str,
             community: int | None, degree: int, in_degree: int,
             out_degree: int, cross_community: int,
             neighborhood_diversity: int) -> PortraitMetrics:
    pagerank_values = [n["pagerank"] for n in nodes if isinstance(n.get("pagerank"), (int, float))]
    degree_values = [n["degree"] for n in nodes if isinstance(n.get("degree"), (int, float))]
    pagerank = metric.get("pagerank") if metric else None
    same_type = [n["pagerank"] for n in nodes
                 if n.get("type") == entity_type and isinstance(n.get("pagerank"), (int, float))]
    same_community = [n["pagerank"] for n in nodes
                      if community is not None and n.get("community") == community
                      and isinstance(n.get("pagerank"), (int, float))]
    return PortraitMetrics(
        degree=degree,
        in_degree=in_degree,
        out_degree=out_degree,
        pagerank=pagerank,
        pagerank_rank=metric.get("rank") if metric else None,
        pagerank_percentile=_percentile(pagerank_values, pagerank),
        degree_percentile=_percentile(degree_values, metric.get("degree") if metric else None),
        same_type_pagerank_percentile=_percentile(same_type, pagerank),
        community_pagerank_percentile=_percentile(same_community, pagerank),
        community=community,
        core_number=metric.get("core_number") if metric else None,
        local_core_number=metric.get("local_core_number") if metric else None,
        cross_community=cross_community,
        neighborhood_diversity=neighborhood_diversity,
    )


def build_portrait(graph, entity_id: str, nodes: list[dict], summary: dict,
                   *, relationship_limit: int = 200, hops: int = 3,
                   path_limit: int = 8, timeline_limit: int = 100) -> NodePortraitResponse:
    identity_rows = _identity_rows(graph, entity_id)
    if not identity_rows:
        raise LookupError(entity_id)
    row = identity_rows[0]
    metric_map = {n["id"]: n for n in nodes}
    metric = metric_map.get(entity_id)
    labels = list(row.get("labels") or [])
    entity_type = _entity_type(labels)

    def to_relationship(edge) -> PortraitRelationship:
        neighbor_id = edge["neighbor_id"]
        return PortraitRelationship(
            id=edge["id"],
            type=edge["type"],
            direction="outgoing" if edge["outgoing"] else "incoming",
            source=edge["source"],
            target=edge["target"],
            neighbor=_entity(neighbor_id, edge.get("neighbor_name"),
                             edge.get("neighbor_labels")),
            event_year=edge.get("event_year"),
            temporal_status=list(edge.get("temporal_status") or []),
            review_status=edge.get("review_status"),
            evidence_count=int(edge.get("evidence_count") or 0),
        )

    relationships = [to_relationship(edge)
                     for edge in _edge_rows(graph, entity_id, relationship_limit)]

    groups = [
        PortraitGroup(
            type=group["type"],
            direction="outgoing" if group["outgoing"] else "incoming",
            count=int(group["count"]),
        )
        for group in _group_rows(graph, entity_id)
    ]
    relationship_total = sum(group.count for group in groups)
    in_degree = sum(group.count for group in groups if group.direction == "incoming")
    out_degree = relationship_total - in_degree

    quality_rows = _quality_rows(graph, entity_id)
    by_review: dict[str, int] = {}
    missing_evidence = 0
    with_year = 0
    for quality in quality_rows:
        status = quality.get("review_status") or "unknown"
        by_review[status] = by_review.get(status, 0) + int(quality["count"])
        missing_evidence += int(quality.get("missing_evidence") or 0)
        with_year += int(quality.get("with_year") or 0)

    neighbor_rows = _neighbor_ids(graph, entity_id)
    community_id = metric.get("community") if metric else None
    cross_community = 0
    if community_id is not None:
        cross_community = sum(
            1 for neighbor in neighbor_rows
            if (neighbor_metric := metric_map.get(neighbor["id"]))
            and neighbor_metric.get("community") != community_id
        )

    hop_counts = {}
    if hops > 1:
        hop_counts = {
            int(row["hop"]): int(row["count"])
            for row in _hop_rows(graph, entity_id, hops)
        }
    hop_distribution = [
        PortraitHop(hop=hop, distinct_nodes=hop_counts.get(
            hop, len(neighbor_rows) if hop == 1 else 0))
        for hop in range(1, hops + 1)
    ]

    paths = []
    if path_limit > 0 and hops >= 2:
        for path in _path_rows(graph, entity_id, hops, path_limit):
            paths.append(PortraitPath(
                hop=int(path["hop"]),
                target=_entity(path["target_id"], path.get("target_name"),
                               path.get("target_labels")),
                intermediates=[_entity(item["id"], item.get("name"),
                                       item.get("labels"))
                               for item in path.get("intermediates") or []],
                edges=[PortraitPathEdge(**edge) for edge in path.get("edges") or []],
            ))

    timeline = []
    if timeline_limit > 0:
        timeline = [
            PortraitTimelineEvent(
                relationship_id=event["id"],
                event_year=str(event["event_year"]),
                type=event["type"],
                direction="outgoing" if event["outgoing"] else "incoming",
                neighbor=_entity(event["neighbor_id"], event.get("neighbor_name"),
                                 event.get("neighbor_labels")),
                review_status=event.get("review_status"),
                temporal_status=list(event.get("temporal_status") or []),
            )
            for event in _timeline_rows(graph, entity_id, timeline_limit)
        ]

    community_records = (
        summary.get("structural_metrics", {}).get("communities", [])
    )
    community_record = next(
        (item for item in community_records
         if item.get("community") == community_id),
        None,
    )
    central_nodes = [
        _entity(node["id"], node.get("name"),
                [kind for kind in (node.get("type"),) if kind])
        for node in (metric_map.get(node_id) for node_id in
                     (community_record or {}).get("central_nodes", []))
        if node
    ]
    community = PortraitCommunity(
        id=community_id,
        size=community_record.get("size") if community_record else None,
        internal_edges=community_record.get("internal_edges") if community_record else None,
        max_local_core=community_record.get("max_local_core") if community_record else None,
        central_nodes=central_nodes[:8],
        cross_community_connections=cross_community,
    )

    missing_fields = []
    for field in ("aliases", "pages_json", "identity_status", "merged_ids"):
        value = row.get(field)
        if not value:
            missing_fields.append(field)

    limitations = []
    if not metric:
        limitations.append("node_metrics_missing")
    if len(relationships) < relationship_total:
        limitations.append("relationship_list_truncated")
    if hops > 1:
        limitations.append("multihop_sampled")
    limitations.append("extended_centrality_not_computed")
    limitations.append("review_status_rule_based")

    identity = PortraitIdentity(
        id=row["id"],
        name=row.get("name") or row["id"],
        labels=labels,
        entity_type=entity_type,
        aliases=list(row.get("aliases") or []),
        pages=_parse_pages(row.get("pages_json")),
        identity_status=row.get("identity_status"),
        identity_method=row.get("identity_method"),
        in_vietnam_scope=row.get("in_vietnam_scope"),
        merged_ids=list(row.get("merged_ids") or []),
        snapshot=row.get("snapshot"),
    )

    return NodePortraitResponse(
        schema_version=SCHEMA_VERSION,
        snapshot=summary["snapshot"],
        generated_at=_now(),
        identity=identity,
        metrics=_metrics(metric, nodes, entity_type, community_id,
                         relationship_total, in_degree, out_degree,
                         cross_community, len({g.type for g in groups})),
        community=community,
        relationships=relationships,
        relationship_groups=sorted(groups, key=lambda g: (g.direction, -g.count, g.type)),
        relationship_total=relationship_total,
        relationships_truncated=len(relationships) < relationship_total,
        multihop=PortraitMultihop(hop_distribution=hop_distribution, paths=paths),
        timeline=timeline,
        data_quality=PortraitDataQuality(
            relationship_count=relationship_total,
            relationships_with_evidence=relationship_total - missing_evidence,
            relationships_without_evidence=missing_evidence,
            relationships_with_event_year=with_year,
            by_review_status=by_review,
            missing_identity_fields=missing_fields,
            limitations=limitations,
        ),
    )


def _overview_prompt(portrait: NodePortraitResponse,
                     excerpts: dict[str, str]) -> str:
    identity = portrait.identity
    metrics = portrait.metrics
    community = portrait.community
    lines = [
        "Bạn là trợ lý phân tích mạng lưới doanh nhân và doanh nghiệp Việt Nam.",
        "Viết một tổng quan 120-180 từ bằng tiếng Việt về thực thể dưới đây.",
        "Chỉ dùng dữ liệu được cung cấp. Không suy đoán quan hệ sở hữu, ảnh hưởng",
        "hoặc nhân quả ngoài dữ liệu. Nêu số liệu cụ thể và nói rõ khi dữ liệu thiếu.",
        "",
        f"Tên: {identity.name}",
        f"Loại: {identity.entity_type}",
        f"Bí danh: {', '.join(identity.aliases[:6]) or 'không có'}",
        f"PageRank: {metrics.pagerank} (hạng {metrics.pagerank_rank}, "
        f"percentile {metrics.pagerank_percentile})",
        f"Bậc: {metrics.degree} (vào {metrics.in_degree}, ra {metrics.out_degree}), "
        f"k-core {metrics.core_number}",
        f"Mã cộng đồng: {community.id}; quy mô cộng đồng: {community.size} thành viên; "
        f"kết nối ra ngoài cộng đồng: {community.cross_community_connections}",
        "Quan hệ tiêu biểu:",
    ]
    for relationship in portrait.relationships[:14]:
        direction = "đến" if relationship.direction == "incoming" else "đi"
        year = f", năm {relationship.event_year}" if relationship.event_year else ""
        lines.append(
            f"- {relationship.type} {direction} {relationship.neighbor.name}"
            f"{year}; chứng cứ {relationship.evidence_count}"
        )
    if excerpts:
        lines.append("Trích nguồn:")
        for excerpt in list(excerpts.values())[:6]:
            lines.append(f'- "{excerpt}"')
    lines.append("")
    lines.append(
        "Trả về chỉ đoạn văn tổng quan, không mở đầu bằng lời chào, "
        "không thêm danh sách."
    )
    return "\n".join(lines)


def build_overview(graph, entity_id: str, nodes: list[dict], summary: dict,
                   settings: Settings) -> PortraitOverviewResponse:
    snapshot = summary["snapshot"]
    cache_key = (snapshot, entity_id)
    with _CACHE_LOCK:
        cached = OVERVIEW_CACHE.get(cache_key)
    if cached is not None:
        return cached.model_copy(update={"cached": True})

    portrait = build_portrait(
        graph, entity_id, nodes, summary,
        relationship_limit=40, hops=1, path_limit=0, timeline_limit=0,
    )
    excerpts = _evidence_excerpts(
        graph, [item.id for item in portrait.relationships[:8] if item.evidence_count],
    )
    limitations = []
    try:
        model = create_model(settings)
        if not model.health_check():
            raise ValueError("model unavailable")
        overview = model.generate_text(_overview_prompt(portrait, excerpts))
    except (DriverError, Neo4jError, OSError, ValueError) as exc:
        return PortraitOverviewResponse(
            schema_version=SCHEMA_VERSION,
            entity_id=entity_id,
            status="unavailable",
            overview="",
            model=settings.model_name,
            generated_at=_now(),
            cached=False,
            limitations=[f"overview_unavailable: {type(exc).__name__}"],
        )

    result = PortraitOverviewResponse(
        schema_version=SCHEMA_VERSION,
        entity_id=entity_id,
        status="success",
        overview=overview,
        model=settings.model_name,
        generated_at=_now(),
        cached=False,
        limitations=[],
    )
    with _CACHE_LOCK:
        OVERVIEW_CACHE[cache_key] = result
    return result
