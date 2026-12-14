import json
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient

from vnbizgraph import api
from vnbizgraph.api_models import HealthResponse
from vnbizgraph.chatbot.contracts import (
    AnswerCoverage,
    GraphView,
    GroundedAnswer,
)
from vnbizgraph.chatbot.service import ChatResponse


NODE = {
    "id": "org-1",
    "name": "ABC",
    "labels": ["VNBusinessEntity", "Organization"],
}

PERSON = {
    "id": "person-1",
    "name": "Nguyễn Văn A",
    "labels": ["VNBusinessEntity", "Person"],
}

EDGE = {
    "id": "edge-1",
    "source": "person-1",
    "target": "org-1",
    "type": "FOUNDED",
    "event_year": None,
    "temporal_status": [],
    "review_status": "accepted_rule_unreviewed",
    "evidence_ids": ["ev-1"],
}


@pytest.fixture
def client(monkeypatch):
    graph = Mock()
    chatbot = Mock()

    graph.health_check.return_value = True

    monkeypatch.setattr(
        api.app.state,
        "graph",
        graph,
        raising=False,
    )

    monkeypatch.setattr(
        api.app.state,
        "chatbot",
        chatbot,
        raising=False,
    )

    monkeypatch.setattr(
        api.app.state,
        "settings",
        SimpleNamespace(model_name="qwen3:4b-instruct"),
        raising=False,
    )

    monkeypatch.setattr(
        api,
        "model_available",
        lambda settings: True,
    )

    # Deliberately avoid running the live lifespan.
    test_client = TestClient(api.app)

    yield test_client, graph, chatbot

    test_client.close()


def test_openapi_contract(client):
    c, _, _ = client

    expected = {
        "/api/health": ("get", "HealthResponse"),
        "/api/chat": ("post", "ChatResponse"),
        "/api/session/reset": ("post", "ResetResponse"),
        "/api/analytics": ("get", "AnalyticsResponse"),
        "/api/analytics/nodes": (
            "get", "NodeAnalyticsResponse"
        ),
        "/api/entities/search": (
            "get", "EntitySearchResponse"
        ),
        "/api/graph/neighbors": (
            "get", "NeighborsResponse"
        ),
        "/api/graph/evidence": (
            "get", "GraphEvidenceResponse"
        ),
        "/api/graph/portrait": (
            "get", "NodePortraitResponse"
        ),
        "/api/graph/portrait/overview": (
            "get", "PortraitOverviewResponse"
        ),
    }

    response = c.get("/openapi.json")
    assert response.status_code == 200

    spec = response.json()
    assert set(spec["paths"]) == set(expected)

    for path, (method, model) in expected.items():
        schema = (
            spec["paths"][path][method]
            ["responses"]["200"]["content"]
            ["application/json"]["schema"]
        )

        assert schema["$ref"] == (
            f"#/components/schemas/{model}"
        )


@pytest.mark.parametrize("ready", [True, False])
def test_health(client, ready):
    c, graph, _ = client

    graph.health_check.return_value = ready

    response = c.get("/api/health")

    assert response.status_code == (
        200 if ready else 503
    )

    data = HealthResponse.model_validate(response.json())

    assert data.status == (
        "ready" if ready else "degraded"
    )


def test_chat_and_reset(client):
    c, _, chatbot = client

    view = GraphView(
        nodes=(NODE,),
        relationships=(),
        paths=(),
        uncertain_paths=(),
        at_row_limit=False,
        graph_status="success",
        evidence_state="not_applicable",
        path_evidence=(),
        selected_evidence=(),
        references=(),
        citations=(),
        coverage=AnswerCoverage(),
        context_truncated=False,
        evidence_limits=(),
        evidence_issues=(),
        edge_evidence=(),
        context_outcome="unavailable",
        row_limit=None,
        max_hops=None,
        binding_ids=("org-1",),
        count=None,
        count_unit=None,
    )

    chatbot.ask.return_value = ChatResponse(
        question="ABC là tổ chức nào?",
        resolved_question="ABC là tổ chức nào?",
        answer=GroundedAnswer(
            text="ABC là một tổ chức trong đồ thị.",
            cited_evidence_ids=(),
        ),
        graph=view,
    )

    response = c.post(
        "/api/chat",
        json={
            "session_id": "test-session",
            "question": "ABC là tổ chức nào?",
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["answer"]["status"] == "success"
    assert data["graph"]["nodes"][0]["id"] == "org-1"
    assert data["graph"]["schema_version"] == 1

    chatbot.ask.assert_called_once_with(
        "test-session",
        "ABC là tổ chức nào?",
    )

    response = c.post(
        "/api/session/reset",
        json={"session_id": "test-session"},
    )

    assert response.status_code == 200
    assert response.json()["status"] == "success"

    chatbot.reset.assert_called_once_with("test-session")


@pytest.mark.parametrize("payload", [
    {"session_id": "test", "question": ""},
    {"session_id": "", "question": "ABC"},
    {"session_id": "test", "question": "   "},
    {"session_id": "test"},
    {"session_id": "test", "question": "a" * 2001},
    {
        "session_id": "test",
        "question": "ABC",
        "extra": "invalid",
    },
])
def test_invalid_chat_requests(client, payload):
    c, _, chatbot = client

    response = c.post("/api/chat", json=payload)

    assert response.status_code == 422
    chatbot.ask.assert_not_called()


def test_analytics(client):
    c, _, _ = client

    summary = c.get("/api/analytics")
    nodes = c.get("/api/analytics/nodes")

    assert summary.status_code == 200
    assert nodes.status_code == 200

    a = summary.json()
    n = nodes.json()

    assert a["snapshot"] == n["snapshot"]
    assert a["nodes"] == len(n["nodes"])
    assert len({x["id"] for x in n["nodes"]}) == a["nodes"]

    assert sum(a["component_sizes"]) == a["nodes"]
    assert sum(a["community_sizes"]) == a["nodes"]

    assert sum(
        x["pagerank"] for x in n["nodes"]
    ) == pytest.approx(1.0)


def test_analytics_snapshot_mismatch(
    client, monkeypatch, tmp_path
):
    c, _, _ = client

    results = tmp_path / "results"
    results.mkdir()

    (results / "network_analysis.json").write_text(
        json.dumps({"snapshot": "snapshot-a"})
    )

    (results / "node_metrics.json").write_text(
        json.dumps({"snapshot": "snapshot-b"})
    )

    monkeypatch.setattr(api, "ROOT", tmp_path)

    assert c.get("/api/analytics").status_code == 503
    assert c.get("/api/analytics/nodes").status_code == 503


def test_entity_search(client):
    c, graph, _ = client

    graph.entity_directory.return_value = [
        NODE,
        PERSON,
    ]

    response = c.get(
        "/api/entities/search",
        params={"q": "Nguyen Van A"},
    )

    assert response.status_code == 200

    data = response.json()

    assert data["total"] == 1
    assert data["items"][0]["id"] == "person-1"
    assert data["items"][0]["name"] == "Nguyễn Văn A"


def test_graph_neighbors(client):
    c, graph, _ = client

    graph.entity_by_id.return_value = [NODE]

    graph._read.return_value = [{
        "node": PERSON,
        "relationship": EDGE,
    }]

    response = c.get(
        "/api/graph/neighbors",
        params={
            "entity_id": "org-1",
            "relationship_type": "FOUNDED",
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["center_id"] == "org-1"
    assert len(data["nodes"]) == 2
    assert len(data["relationships"]) == 1

    edge = data["relationships"][0]

    assert edge["source"] == "person-1"
    assert edge["target"] == "org-1"

    params = graph._read.call_args.args[1]

    assert params["relationship_type"] == "FOUNDED"
    assert params["entity_id"] == "org-1"


def test_graph_evidence(client):
    c, graph, _ = client

    graph._read.return_value = [
        {"relationship": EDGE}
    ]

    record = {
        "id": "ev-1",
        "raw_excerpt": "Synthetic founder evidence",
        "text": "Synthetic founder evidence",
        "language": "en",
        "page_id": 1,
        "title": "Synthetic test",
        "url": "https://en.wikipedia.org/wiki/ABC",
        "revision_id": 2,
        "revision_url": (
            "https://en.wikipedia.org/w/index.php?oldid=2"
        ),
        "retrieved_at": "2026-01-01T00:00:00+00:00",
        "locator": "infobox.founder",
        "method": "test_fixture",
        "attributes": {},
    }

    graph.relationship_evidence.return_value = [{
        "id": "edge-1",
        "source": "person-1",
        "target": "org-1",
        "type": "FOUNDED",
        "oversized": False,
        "records": json.dumps([record]),
    }]

    response = c.get(
        "/api/graph/evidence",
        params={
            "relationship_id": "edge-1",
            "limit": 1,
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["evidence_state"] == "available"
    assert len(data["selected_evidence"]) == 1
    assert not data["evidence_issues"]

    evidence = data["selected_evidence"][0]

    assert evidence["evidence_id"] == "ev-1"
    assert evidence["relationship_id"] == "edge-1"


@pytest.mark.parametrize("path,params", [
    (
        "/api/graph/neighbors",
        {"entity_id": "missing"},
    ),
    (
        "/api/graph/evidence",
        {"relationship_id": "missing"},
    ),
])
def test_missing_graph_resource(client, path, params):
    c, graph, _ = client

    graph.entity_by_id.return_value = []
    graph._read.return_value = []

    assert c.get(path, params=params).status_code == 404

def test_portrait_unknown_entity(client):
    c, graph, _ = client
    graph._read.return_value = []

    response = c.get(
        "/api/graph/portrait",
        params={"entity_id": "missing"},
    )

    assert response.status_code == 404
