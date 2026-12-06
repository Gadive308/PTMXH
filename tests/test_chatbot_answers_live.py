import os

import pytest

from scripts.evaluate_chatbot_answers import load_cases, run_case
from vnbizgraph.chatbot.config import Settings
from vnbizgraph.chatbot.database import GraphConnection
from vnbizgraph.chatbot.orchestrator import GraphRAGOrchestrator


pytestmark = pytest.mark.skipif(os.getenv("CHATBOT_LIVE_TESTS") != "1", reason="local Neo4j and Ollama")


@pytest.fixture(scope="module")
def runtime():
    settings = Settings.load()
    with GraphConnection(settings) as graph:
        yield graph, GraphRAGOrchestrator(graph, settings)


@pytest.mark.parametrize("case", load_cases("known") + load_cases("unseen"), ids=lambda c: c["id"])
def test_answer_against_independent_reference(runtime, case):
    row = run_case(*runtime, case)
    assert not row["failures"], (row["failures"], row["answer"]["validation"], row["answer"]["text"])


@pytest.mark.parametrize("word", ["công ty", "công ti"])
def test_company_spelling_end_to_end(runtime, word):
    _, core = runtime

    question = f"VinFast là {word} con của {word} nào?"
    result = core.answer(question)

    assert result.status == "success"
    assert result.answer.status == "success"
    assert "SUBSIDIARY_OF" in result.understanding.relationship_hints
    assert "Tập đoàn Vingroup" in result.answer.text
