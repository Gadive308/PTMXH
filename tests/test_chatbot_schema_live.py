import os

import pytest

from vnbizgraph.chatbot.config import Settings
from vnbizgraph.chatbot.database import GraphConnection
from vnbizgraph.chatbot.schema import SchemaManager


@pytest.mark.skipif(os.getenv("CHATBOT_LIVE_TESTS") != "1", reason="requires local Neo4j")
def test_export_matches_live_schema():
    schema = SchemaManager.load()
    with GraphConnection(Settings.load()) as graph:
        assert schema.verify_live(graph) == {}
