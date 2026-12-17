import json
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request
from fastapi.encoders import jsonable_encoder
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field

from .storage import ROOT
from .chatbot.config import Settings
from .chatbot.database import GraphConnection
from .chatbot.models import create_model
from .chatbot.orchestrator import GraphRAGOrchestrator
from .chatbot.service import ChatbotService, ChatResponse
from .api_models import (
    HealthResponse,
    ResetResponse,
    EntitySearchResponse,
    NeighborsResponse,
    GraphEvidenceResponse,
    NodeAnalyticsResponse,
    AnalyticsResponse,
)

logger = logging.getLogger(__name__)


class SessionRequest(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True,
    )

    session_id: str = Field(
        min_length=1,
        max_length=128,
    )


class ChatRequest(SessionRequest):
    question: str = Field(
        min_length=1,
        max_length=2000,
    )


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = Settings.load()
    graph = GraphConnection(settings)

    try:
        orchestrator = GraphRAGOrchestrator(
            graph, settings
        )

        app.state.settings = settings
        app.state.graph = graph
        app.state.chatbot = ChatbotService(
            orchestrator
        )

        yield

    finally:
        graph.close()


app = FastAPI(
    title="VN BizGraph API",
    description="GraphRAG and Network Analytics",
    version="1.0.0",
    lifespan=lifespan,
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:5174",
        "http://127.0.0.1:5174",
    ],
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)


def model_available(settings):
    probe = create_model(settings.model_copy(update={
        "model_timeout_seconds": min(settings.model_health_timeout_seconds, settings.model_timeout_seconds),
        "model_max_retries": 0,
    }))
    probe.health_check()
    return probe.diagnostics()


@app.get("/api/health", response_model=HealthResponse, responses={503: {"model": HealthResponse}})
def health(request: Request):
    settings = request.app.state.settings

    neo4j_ok = request.app.state.graph.health_check()
    status = model_available(settings)
    # Accept legacy boolean probes as well as full provider diagnostics.
    if isinstance(status, bool):
        status = dict(provider="ollama", model_available=status, parameter_policy_passed=status)
    ollama_ok = status["provider"].casefold() == "ollama" and status["model_available"]
    ready = neo4j_ok and status["model_available"] and status["parameter_policy_passed"]
    if not neo4j_ok and not status.get("failure_reason"):
        status["failure_reason"] = "database_unavailable"

    return JSONResponse(
        status_code=200 if ready else 503,
        content={
            "status": "ready" if ready else "degraded",
            "neo4j": neo4j_ok,
            **status,
            "ollama_model_available": ollama_ok,
            "model": settings.model_name,
            "display_model": getattr(settings, "model_display_name", None) or settings.model_name,
            "model_size_verified": status.get("parameter_count_verified", False),
            "api_version": "1.0.0",
        },
    )


@app.post("/api/chat", response_model=ChatResponse)
def chat(payload: ChatRequest, request: Request):
    try:
        result = request.app.state.chatbot.ask(
            payload.session_id,
            payload.question,
        )

        return jsonable_encoder(result.to_dict())

    except Exception:
        logger.error("Chat request failed")

        raise HTTPException(
            status_code=500,
            detail="Chatbot processing failed",
        ) from None


@app.post("/api/session/reset", response_model=ResetResponse)
def reset_session(
    payload: SessionRequest,
    request: Request,
):
    request.app.state.chatbot.reset(
        payload.session_id
    )

    return {
        "status": "success",
        "session_id": payload.session_id,
    }


def load_analytics():
    try:
        summary = json.loads(
            (ROOT / "results/network_analysis.json")
            .read_text(encoding="utf-8-sig")
        )

        nodes = json.loads(
            (ROOT / "results/node_metrics.json")
            .read_text(encoding="utf-8-sig")
        )

    except (OSError, ValueError):
        raise HTTPException(
            status_code=503,
            detail="Analytics results unavailable",
        )

    if (
        not summary.get("snapshot")
        or summary["snapshot"] != nodes.get("snapshot")
    ):
        raise HTTPException(
            status_code=503,
            detail="Analytics snapshot mismatch",
        )

    return summary, nodes


@app.get("/api/analytics", response_model=AnalyticsResponse)
def analytics():
    summary, _ = load_analytics()
    return summary


@app.get("/api/analytics/nodes", response_model=NodeAnalyticsResponse)
def analytics_nodes():
    _, nodes = load_analytics()
    return nodes

# Graph Explorer API

import unicodedata
from fastapi import Query


def normalize_search(text: str) -> str:
    text = text.casefold().replace("đ", "d")
    text = unicodedata.normalize("NFD", text)

    return "".join(
        char for char in text
        if unicodedata.category(char) != "Mn"
    ).strip()


@app.get("/api/entities/search", response_model=EntitySearchResponse)
def search_entities(
    request: Request,
    q: str = Query(..., min_length=1, max_length=100),
    limit: int = Query(20, ge=1, le=50),
):
    keyword = normalize_search(q)

    if not keyword:
        raise HTTPException(
            status_code=422,
            detail="Search keyword cannot be empty",
        )

    directory = request.app.state.graph.entity_directory()
    matches = []

    for entity in directory:
        name = normalize_search(entity["name"])

        aliases = [
            normalize_search(alias)
            for alias in (entity.get("aliases") or [])
            if isinstance(alias, str)
        ]

        candidates = [name, *aliases]

        if keyword in candidates:
            rank = 0
        elif any(x.startswith(keyword) for x in candidates):
            rank = 1
        elif any(keyword in x for x in candidates):
            rank = 2
        else:
            continue

        matches.append((rank, entity))

    matches.sort(
        key=lambda x: (
            x[0],
            normalize_search(x[1]["name"]),
            x[1]["id"],
        )
    )

    return {
        "query": q,
        "total": len(matches),
        "limit": limit,
        "has_more": len(matches) > limit,
        "items": [
            entity for _, entity in matches[:limit]
        ],
    }


@app.get("/api/graph/neighbors", response_model=NeighborsResponse)
def graph_neighbors(
    request: Request,
    entity_id: str = Query(..., min_length=1, max_length=256),
    limit: int = Query(30, ge=1, le=100),
    relationship_type: str | None = Query(
        None, min_length=1, max_length=64
    ),
):
    graph = request.app.state.graph

    center = graph.entity_by_id(entity_id)

    if not center:
        raise HTTPException(
            status_code=404,
            detail="Entity not found",
        )

    statement = """
    MATCH (a:VNBusinessEntity {id: $entity_id})
          -[r]-(b:VNBusinessEntity)
    WHERE r.dataset = 'vnbizgraph'
      AND (
          $relationship_type IS NULL
          OR type(r) = $relationship_type
      )
    RETURN DISTINCT
        {
            id: b.id,
            name: b.name,
            labels: labels(b)
        } AS node,
        {
            id: r.id,
            type: type(r),
            source: startNode(r).id,
            target: endNode(r).id
        } AS relationship
    ORDER BY relationship.id
    LIMIT $row_limit
    """

    rows = graph._read(
        statement,
        {
            "entity_id": entity_id,
            "relationship_type": relationship_type,
            "row_limit": limit + 1,
        },
    )

    has_more = len(rows) > limit
    rows = rows[:limit]

    nodes = {center[0]["id"]: center[0]}
    relationships = {}

    for row in rows:
        node = row["node"]
        relationship = row["relationship"]

        nodes[node["id"]] = node
        relationships[relationship["id"]] = relationship

    return {
        "schema_version": 1,
        "center_id": entity_id,
        "nodes": list(nodes.values()),
        "relationships": list(relationships.values()),
        "relationship_type": relationship_type,
        "limit": limit,
        "has_more": has_more,
    }
# Graph Explorer Evidence API

from types import SimpleNamespace

from neo4j.exceptions import DriverError, Neo4jError

from .chatbot.cypher import Retrieval
from .chatbot.evidence import GraphEvidenceManager
from .chatbot.understanding import Temporal


@app.get("/api/graph/evidence", response_model=GraphEvidenceResponse)
def graph_evidence(
    request: Request,
    relationship_id: str = Query(
        ..., min_length=1, max_length=256
    ),
    limit: int = Query(12, ge=1, le=12),
):
    graph = request.app.state.graph

    statement = """
    MATCH (s:VNBusinessEntity)-[r]->(t:VNBusinessEntity)
    WHERE r.dataset = 'vnbizgraph'
      AND r.id = $relationship_id

    RETURN r {
        .id,
        type: type(r),
        source: s.id,
        target: t.id,
        .event_year,
        .temporal_status,
        .review_status,
        .evidence_ids
    } AS relationship

    LIMIT 2
    """

    try:
        rows = graph._read(
            statement,
            {"relationship_id": relationship_id},
        )
    except (Neo4jError, DriverError, OSError):
        raise HTTPException(
            status_code=503,
            detail="Graph database unavailable",
        )

    if not rows:
        raise HTTPException(
            status_code=404,
            detail="Relationship not found",
        )

    if len(rows) != 1:
        raise HTTPException(
            status_code=409,
            detail="Ambiguous relationship ID",
        )

    edge = rows[0]["relationship"]

    retrieval = Retrieval(
        status="success",
        relationships=[edge],
    )

    # Adapt a single-edge lookup to the existing
    # evidence manager without invoking GraphRAG.

    result = SimpleNamespace(
        retrieval=retrieval,
        question="",
        status="success",
        at_row_limit=False,
        understanding=SimpleNamespace(
            temporal=Temporal(
                mode="unspecified",
                phrase=None,
            )
        ),
    )

    manager = GraphEvidenceManager(graph)

    bundle = manager.bundle(
        result,
        limit=limit,
    )

    if any(
        issue.kind == "lookup_error"
        for issue in bundle.issues
    ):
        raise HTTPException(
            status_code=503,
            detail="Evidence lookup failed",
        )

    return jsonable_encoder({
        "schema_version": 1,
        "relationship": edge,
        "evidence_state": bundle.state,
        "selected_evidence": bundle.selected,
        "references": bundle.references,
        "evidence_issues": bundle.issues,
        "edge_evidence": bundle.edges,
        "limitations": bundle.limitations,
        "evaluated_at": bundle.evaluated_at,
        "temporal_scope": "unspecified",
        "limit": limit,
    })

# Entity Profile API

from .portrait import (
    NodePortraitResponse,
    PortraitOverviewResponse,
    build_overview,
    build_portrait,
)


@app.get(
    "/api/graph/portrait",
    response_model=NodePortraitResponse,
)
def graph_portrait(
    request: Request,
    entity_id: str = Query(
        ..., min_length=1, max_length=256
    ),
    relationship_limit: int = Query(200, ge=1, le=500),
    hops: int = Query(3, ge=1, le=4),
):
    graph = request.app.state.graph

    try:
        summary, node_data = load_analytics()
        return build_portrait(
            graph,
            entity_id,
            node_data["nodes"],
            summary,
            relationship_limit=relationship_limit,
            hops=hops,
        )
    except LookupError:
        raise HTTPException(
            status_code=404,
            detail="Entity not found",
        )
    except (Neo4jError, DriverError, OSError):
        raise HTTPException(
            status_code=503,
            detail="Graph database unavailable",
        )


@app.get(
    "/api/graph/portrait/overview",
    response_model=PortraitOverviewResponse,
)
def graph_portrait_overview(
    request: Request,
    entity_id: str = Query(
        ..., min_length=1, max_length=256
    ),
):
    graph = request.app.state.graph

    try:
        summary, node_data = load_analytics()
        return build_overview(
            graph,
            entity_id,
            node_data["nodes"],
            summary,
            request.app.state.settings,
        )
    except LookupError:
        raise HTTPException(
            status_code=404,
            detail="Entity not found",
        )
    except (Neo4jError, DriverError, OSError):
        raise HTTPException(
            status_code=503,
            detail="Graph database unavailable",
        )
