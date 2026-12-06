import os

import pytest

from vnbizgraph.chatbot.config import Settings
from vnbizgraph.chatbot.models import create_model
from vnbizgraph.chatbot.schema import SchemaManager
from vnbizgraph.chatbot.understanding import Interpretation, QuestionUnderstanding


pytestmark = pytest.mark.skipif(os.getenv("CHATBOT_LIVE_TESTS") != "1", reason="requires local Ollama")


@pytest.fixture(scope="module")
def interpreter():
    settings = Settings.load().model_copy(update={"model_timeout_seconds": 45, "model_max_retries": 0})
    return QuestionUnderstanding(create_model(settings), SchemaManager.load())


@pytest.mark.parametrize("question,intent,mentions,hints,temporal,metric", [
    ("Ai là tổng giám đốc của FPT hiện nay?", "direct_relationship", ["FPT"], ["CEO_OF"], "current", None),
    ("Ai từng giữ chức chủ tịch HĐQT của FPT năm 2015?", "direct_relationship", ["FPT"], ["CHAIRPERSON_OF"], "as_of", None),
    ("Ai sáng lập công ty mẹ của VinFast?", "multi_hop", ["VinFast"], ["FOUNDED", "SUBSIDIARY_OF"], "unspecified", None),
    ("Xep hang 5 doanh nghiep co PageRank cao nhat.", "ranking", [], [], "unspecified", "pagerank"),
    ("Tìm đường nối FPT và VNG trong mạng.", "path_search", ["FPT", "VNG"], [], "unspecified", None),
    ("Ông ấy là ai?", "ambiguous", [], [], "unspecified", None),
    ("Cách nấu canh chua như thế nào?", "out_of_scope", [], [], "unspecified", None),
])
def test_live_meaning(interpreter, question, intent, mentions, hints, temporal, metric):
    result = interpreter.interpret(question)
    print(result.model_dump_json())
    assert Interpretation.model_validate_json(result.model_dump_json()) == result
    assert result.intent == intent
    assert {m.text for m in result.mentions} == set(mentions)
    assert set(result.relationship_hints) == set(hints)
    assert result.temporal.mode == temporal
    if metric:
        assert result.analytics == [metric] and result.limit == 5 and result.ranking == "descending"
    else:
        assert not result.analytics
    if intent != "aggregation":
        assert result.aggregation == "none"
    if intent == "ambiguous":
        assert result.clarification


@pytest.mark.parametrize("question,intent,metric", [
    ("Mạng doanh nghiệp có đặc tính thế giới nhỏ không?", "network_metrics", "small_world"),
    ("Có những cộng đồng nào trong mạng doanh nhân?", "community", "community"),
    ("Công ty nào thuộc lõi k-core của mạng?", "network_core", "k_core"),
])
def test_live_network_requests(interpreter, question, intent, metric):
    result = interpreter.interpret(question)
    print(result.model_dump_json())
    assert Interpretation.model_validate_json(result.model_dump_json()) == result
    assert result.intent == intent and result.analytics == [metric]
    assert not result.mentions and not result.relationship_hints
    assert result.temporal.mode == "unspecified" and result.ranking == "none"
    assert result.expected_label == ("Organization" if intent == "network_core" else None)
