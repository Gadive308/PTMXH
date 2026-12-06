from unittest.mock import Mock

import pytest

from vnbizgraph.chatbot.schema import SchemaManager
from vnbizgraph.chatbot.understanding import InterpretationError, QuestionUnderstanding


@pytest.fixture(scope="module")
def schema():
    return SchemaManager.load()


def adapter(schema, **fields):
    body = dict(intent="entity_info", mentions=[], relationship_hints=[], hops=None,
                temporal={"mode": "unspecified"}, aggregation="none", ranking="none", analytics=[])
    body.update(fields)
    model = Mock()
    model.generate_json.side_effect = lambda prompt, cls: cls.model_validate(body)
    return QuestionUnderstanding(model, schema), model


@pytest.mark.parametrize("question,intent,fields", [
    ("Tổ chức ABC là gì?", "entity_info", {"mentions": [{"text": "ABC", "label": "Organization"}]}),
    ("Có bao nhiêu công ty con của ABC?", "aggregation", {"aggregation": "count", "relationship_hints": ["SUBSIDIARY_OF"]}),
    ("Độ dài đường đi trung bình của mạng?", "network_metrics", {"analytics": ["average_path_length"]}),
    ("Mạng có tính thế giới nhỏ không?", "network_metrics", {"analytics": ["small_world"]}),
    ("Các cộng đồng trong mạng là gì?", "community", {"analytics": ["community"]}),
    ("Ai nằm trong lõi k-core?", "network_core", {"analytics": ["k_core"]}),
    ("Tìm đường giữa ABC và XYZ", "path_search", {"mentions": [{"text": "ABC"}, {"text": "XYZ"}]}),
    ("Soạn thực đơn", "out_of_scope", {}),
    ("Tôi muốn xem thêm", "ambiguous", {"clarification": "Bạn muốn xem doanh nghiệp nào?"}),
])
def test_categories(schema, question, intent, fields):
    service, model = adapter(schema, intent=intent, **fields)
    result = service.interpret(question)
    assert result.intent == intent
    assert result.analytics == fields.get("analytics", [])
    assert result.aggregation == fields.get("aggregation", "none")
    assert result.relationship_hints == fields.get("relationship_hints", [])
    assert [m.text for m in result.mentions] == [m["text"] for m in fields.get("mentions", [])]
    model.generate_json.assert_called_once()
    prompt = model.generate_json.call_args.args[0]
    assert "node_properties" not in prompt and "evidence_json" not in prompt


@pytest.mark.parametrize("time,mode", [
    ("hiện nay", "current"), ("trước đây", "historical"), ("sau năm 2019", "after"),
    ("năm 2020", "as_of"), ("từ năm 2010 đến năm 2015", "range"),
])
def test_temporal_and_original_spelling(schema, time, mode):
    service, _ = adapter(schema, intent="direct_relationship", hops=1, mentions=[{"text": "An Binh"}],
                         expected_label="Person", relationship_hints=["CEO_OF"])
    result = service.interpret(f"Ai là tổng giám đốc An Bình {time}?")
    assert result.temporal.mode == mode and result.temporal.phrase == time
    assert result.mentions[0].text == "An Bình" and result.expected_label == "Person"


@pytest.mark.parametrize("fields", [
    {"mentions": [{"text": "XYZ"}]}, {"mentions": [{"text": "AB"}]},
    {"mentions": [{"text": "ABC", "label": "Invalid"}]}, {"expected_label": "Missing"},
    {"relationship_hints": ["NOT_IN_GRAPH"]}, {"relationship_hints": ["OWNS"]},
    {"intent": "multi_hop", "hops": 1}, {"intent": "path_search"},
    {"intent": "network_core", "analytics": ["pagerank"]},
    {"limit": 1234}, {"cypher": "RETURN 1"},
])
def test_untrusted_output(schema, fields):
    service, _ = adapter(schema, **fields)
    with pytest.raises(InterpretationError):
        service.interpret("Thông tin ABC")


def test_invalid_json_and_no_retry(schema):
    service, model = adapter(schema)
    model.generate_json.side_effect = lambda prompt, cls: cls.model_validate_json('{"broken":')
    with pytest.raises(InterpretationError):
        service.interpret("Ai sáng lập ABC?")
    model.generate_json.assert_called_once()


def test_empty_input_and_unbound_pronoun(schema):
    service, model = adapter(schema)
    for q in (" ", "Ba ay la ai?"):
        assert service.interpret(q).clarification
    model.generate_json.assert_not_called()


def test_specialize_network_metric_without_overriding_ranking(schema):
    question = "Những nút nào thuộc lõi mạng?"
    service, _ = adapter(schema, intent="network_metrics", analytics=["k_core"])
    assert service.interpret(question).intent == "network_core"
    service, _ = adapter(schema, intent="ranking", analytics=["k_core"], ranking="descending")
    assert service.interpret("Xếp hạng nút theo k-core giảm dần").intent == "ranking"


def test_explicit_single_office_survives_empty_model_hints(schema):
    service, _ = adapter(schema, intent="direct_relationship", hops=1)
    result = service.interpret("Ai là chủ tịch HĐQT của ABC năm 2014?")
    assert result.relationship_hints == ["CHAIRPERSON_OF"]
