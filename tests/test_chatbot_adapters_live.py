import os
from typing import Literal

import pytest
from pydantic import BaseModel

from vnbizgraph.chatbot.config import Settings
from vnbizgraph.chatbot.database import GraphConnection
from vnbizgraph.chatbot.models import create_model

pytestmark = pytest.mark.skipif(os.getenv("CHATBOT_LIVE_TESTS") != "1", reason="requires local Ollama and Neo4j")


class Reply(BaseModel):
    answer: Literal["xin chào"]


def test_live_model():
    model = create_model(Settings.load())
    assert model.health_check()
    assert model.generate_text("Chỉ trả lời bằng lời chào ngắn bằng tiếng Việt.").strip()
    assert model.generate_json('Trả về JSON có trường answer bằng "xin chào".', Reply).answer == "xin chào"


def test_live_graph():
    with GraphConnection(Settings.load()) as graph:
        assert graph.health_check()
        rows = graph.entities_named("Alain Kittler")
        assert rows and all(r["name"] == "Alain Kittler" and r["id"] for r in rows)
        assert graph.entities_named("x' RETURN 42 //") == []
