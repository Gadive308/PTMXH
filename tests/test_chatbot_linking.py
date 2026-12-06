import os
from unittest.mock import Mock

import pytest

from vnbizgraph.chatbot.config import Settings
from vnbizgraph.chatbot.database import GraphConnection
from vnbizgraph.chatbot.entity_linking import EntityLinker
from vnbizgraph.chatbot.understanding import Mention


def test_linking():
    graph = Mock()
    graph.entity_directory.return_value = [
        dict(id="1", name="Đông Hải", aliases=["DH", "ĐH"], labels=["Organization"]),
        dict(id="2", name="Khác", aliases=["DH"], labels=["Person"])]
    linker = EntityLinker(graph, Settings())
    results = linker.link_all(Mention(text=s) for s in ["Đông Hải", "dong hai", "DH", "ĐH", "Dong Haii", "XX"])
    assert [r.status for r in results] == ["resolved", "resolved", "ambiguous", "resolved", "resolved", "not_found"]
    assert [r.resolved.method for r in results if r.resolved] == ["exact_name", "normalized", "exact_alias", "fuzzy"]
    assert linker.link(Mention(text="DH", label="Person")).resolved.id == "2"
    graph.entity_directory.assert_called_once()


def test_fuzzy_near_ties_require_clarification():
    graph = Mock()
    graph.entity_directory.return_value = [dict(id=n, name=n, aliases=[], labels=["Organization"])
                                          for n in ("Delta Vina", "Delta Vino")]
    loose = EntityLinker(graph, Settings(fuzzy_threshold=85, fuzzy_margin=3))
    tight = EntityLinker(graph, Settings(fuzzy_threshold=95))
    mention = Mention(text="Delta Vinu")
    assert len(loose.link(mention).candidates) == 2 and loose.link(mention).resolved is None
    assert tight.link(mention).status == "not_found"


@pytest.mark.skipif(os.getenv("CHATBOT_LIVE_TESTS") != "1", reason="requires local Neo4j")
def test_live_linking():
    settings = Settings.load()
    with GraphConnection(settings) as graph:
        linker = EntityLinker(graph, settings)
        result = linker.link(Mention(text="Alain Kittler", label="Person")).resolved
        assert graph.entity_by_id(result.id)[0]["name"] == result.name == "Alain Kittler"
        assert graph.entity_by_id("x' RETURN 1 //") == []
        print(result.id, result.method)
