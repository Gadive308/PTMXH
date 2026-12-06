"""Check the core boundary without sending untrusted statements to a database."""
import os
from time import monotonic, sleep
from unittest.mock import Mock, patch

import pytest
from neo4j import READ_ACCESS
from neo4j.exceptions import Neo4jError

from test_chatbot_planning import planner, request
from vnbizgraph.chatbot.config import Settings
from vnbizgraph.chatbot.cypher import ControlledCypher
from vnbizgraph.chatbot.database import GraphConnection
from vnbizgraph.chatbot.inspect_core import CoreInspector


@pytest.mark.parametrize("change", ["label", "relationship", "operation", "depth", "limit"])
def test_rejected_plan_never_reads(planner, change):
    plan = planner.plan(request("direct_relationship", ["ABC"], ["CEO_OF"], hops=1))
    if change in {"label", "relationship"}:
        fields = {"expected_label": "unregistered label"} if change == "label" else {
            "relationship_hints": ["unregistered type"]}
        plan = plan.model_copy(update={"request": plan.request.model_copy(update=fields)})
    else:
        plan = plan.model_copy(update={"operation": {"template": "write"}, "depth": {"max_hops": 4},
                                       "limit": {"limit": 11}}[change])
    graph = Mock()
    result = ControlledCypher(planner.schema, planner.settings).execute(graph, plan)
    assert result.status == "invalid_plan"
    graph._read.assert_not_called()


def test_compiler_execution_supplies_timeout_and_bounds(planner):
    plan = planner.plan(request("path_search", ["ABC", "DEF"], hops=3, limit=2))
    with patch("vnbizgraph.chatbot.database.GraphDatabase.driver") as factory, GraphConnection(planner.settings) as g:
        session = factory.return_value.session
        run = session.return_value.__enter__.return_value.run
        run.return_value.data.return_value = []
        compiler = ControlledCypher(planner.schema, planner.settings)
        assert compiler.execute(g, "RETURN 1").status == "invalid_plan"
        run.assert_not_called()
        assert compiler.execute(g, plan).status == "empty"
        query, params = run.call_args.args
        assert query.timeout == planner.settings.query_timeout_seconds
        assert session.call_args.kwargs["default_access_mode"] == READ_ACCESS
        assert "[*1..3]" in str(query) and "LIMIT $limit" in str(query)
        assert "ABC" not in str(query) and params["ids"] == ["ABC", "DEF"] and params["limit"] == 2


def test_interpretation_failure_has_no_compiled_read():
    graph = Mock()
    graph.entity_directory.return_value = []
    inspector = CoreInspector(graph, Settings())
    with patch.object(inspector.understanding.model, "generate_json") as generate:
        result = inspector.inspect("x" * 2001)
        generate.assert_not_called()
    assert result["error"] == dict(stage="understanding", type="ValueError", cause="ValueError")
    assert result["compiled"] is result["retrieval"] is None
    graph._read.assert_not_called()


@pytest.mark.skipif(os.getenv("CHATBOT_LIVE_TESTS") != "1", reason="requires local Neo4j")
def test_live_server_expires_idle_read_transaction():
    # A small read and an idle client verify server enforcement without an expensive query.
    with GraphConnection(Settings.load()) as graph:
        with graph._driver.session(database=graph.settings.neo4j_database, default_access_mode=READ_ACCESS) as session:
            with pytest.raises(Neo4jError) as error:
                with session.begin_transaction(timeout=1) as tx:
                    assert tx.run("RETURN 1 AS value").single()["value"] == 1
                    deadline = monotonic() + 8
                    while monotonic() < deadline:
                        sleep(0.4)
                        tx.run("RETURN 1").consume()
            assert "TransactionTimedOut" in error.value.code
