from unittest.mock import Mock, patch

import pytest
import requests
from pydantic import BaseModel, ValidationError

from vnbizgraph.chatbot.config import Settings
from vnbizgraph.chatbot.database import GraphConnection
from vnbizgraph.chatbot.models import create_model


class Number(BaseModel):
    number: int


def response(body):
    return Mock(json=Mock(return_value=body))


def test_config_precedence(tmp_path, monkeypatch):
    path = tmp_path / ".env"
    path.write_text("MODEL_NAME=from-file\nMODEL_CONTEXT_LENGTH=2048\n")
    monkeypatch.setenv("MODEL_NAME", "from-process")
    monkeypatch.delenv("MODEL_CONTEXT_LENGTH", raising=False)
    settings = Settings.load(path)
    assert (settings.model_name, settings.model_context_length) == ("from-process", 2048)
    with pytest.raises(ValidationError):
        Settings(model_max_retries=10)
    with pytest.raises(ValueError, match="provider"):
        create_model(Settings(model_provider="missing"))


@pytest.mark.parametrize("size", [None, 0, 9_000_000_001])
def test_disallowed_model(size):
    with patch("requests.post", return_value=response({"model_info": {"general.parameter_count": size}})) as post:
        model = create_model(Settings())
        assert not model.health_check()
        with pytest.raises(ValueError, match="9B"):
            model.generate_text("hello")
        assert all(c.args[0].endswith("/api/show") for c in post.call_args_list)


def test_generation_contract():
    replies = [response({"model_info": {"general.parameter_count": 4_000_000_000}})]
    replies += [response({"done": True, "response": text}) for text in ('hello', '{"number": 1}', '{"number":"x"}')]
    with patch("requests.post", side_effect=replies) as post:
        model = create_model(Settings(model_name="custom", model_timeout_seconds=13))
        assert model.generate_text("Hi") == "hello"
        assert model.generate_json("Number?", Number).number == 1
        with pytest.raises(ValidationError):
            model.generate_json("Number?", Number)
        assert post.call_args.kwargs["timeout"] == 13
        payload = post.call_args.kwargs["json"]
        assert payload["model"] == "custom" and payload["format"] == Number.model_json_schema()


def test_transient_retry_budget():
    with patch("requests.post", side_effect=requests.Timeout) as post, patch("time.sleep"):
        assert not create_model(Settings(model_max_retries=2)).health_check()
        assert post.call_count == 3


def test_permanent_error_not_retried():
    failed = response({})
    failed.raise_for_status.side_effect = requests.HTTPError(response=Mock(status_code=404))
    with patch("requests.post", return_value=failed) as post:
        assert not create_model(Settings()).health_check()
        assert post.call_count == 1


def test_parameter_binding_and_cleanup_on_failure():
    with patch("vnbizgraph.chatbot.database.GraphDatabase.driver") as connect:
        session = connect.return_value.session.return_value.__enter__.return_value
        session.run.side_effect = RuntimeError("query failed")
        name = "a' RETURN 42 //"
        with pytest.raises(RuntimeError), GraphConnection(Settings(max_query_results=3)) as graph:
            graph.entities_named(name)
        query, params = session.run.call_args.args
        assert name not in str(query) and "$name" in str(query)
        assert params == {"name": name, "limit": 3} and query.timeout == 15
        connect.return_value.session.return_value.__exit__.assert_called_once()
        connect.return_value.close.assert_called_once()


def openai_reply(content, finish="stop", prompt=12, completion=4):
    reply = Mock()
    reply.json.return_value = {
        "choices": [{"message": {"content": content}, "finish_reason": finish}],
        "usage": {"prompt_tokens": prompt, "completion_tokens": completion},
    }
    return reply


def test_openai_compatible_provider_contract():
    settings = Settings(
        model_provider="openai-compatible",
        model_name="local-model",
        openai_base_url="http://localhost:1234/v1",
        openai_api_key="secret",
        model_timeout_seconds=9,
    )
    models = response({"data": [{"id": "local-model"}]})
    replies = [
        openai_reply("hello"),
        openai_reply('{"number": 1}'),
        openai_reply('{"buoc_1": "ok"}', prompt=20, completion=3),
    ]
    with patch("requests.get", return_value=models) as get, patch(
        "requests.post", side_effect=replies
    ) as post:
        model = create_model(settings)
        assert model.health_check()
        assert get.call_args.args[0] == "http://localhost:1234/v1/models"
        assert get.call_args.kwargs["headers"]["Authorization"] == "Bearer secret"
        assert model.generate_text("Hi") == "hello"
        assert model.generate_json("Number?", Number).number == 1
        schema = {"type": "object"}
        reply = model.answer_chat([{"role": "user", "content": "x"}], schema, 64)
        assert reply["prompt_eval_count"] == 20
        assert reply["eval_count"] == 3
        assert reply["done"] is True and reply["done_reason"] == "stop"
        payload = post.call_args.kwargs["json"]
        assert post.call_args.args[0].endswith("/v1/chat/completions")
        assert payload["model"] == "local-model"
        assert payload["max_tokens"] == 64 and payload["temperature"] == 0
        assert payload["response_format"]["type"] == "json_schema"
        assert post.call_args.kwargs["timeout"] == 9


def test_openai_provider_reuses_ollama_base_url_without_v1():
    settings = Settings(model_provider="openai", model_name="local-model")
    with patch("requests.get", return_value=response({"data": [{"id": "local-model"}]})) as get:
        model = create_model(settings)
        assert model.health_check()
        assert get.call_args.args[0] == "http://127.0.0.1:11434/v1/models"


def test_openai_provider_enforces_model_list_and_size():
    too_large = response({
        "data": [{"id": "big", "parameter_count": 9_000_000_001}]
    })
    with patch("requests.get", return_value=too_large):
        model = create_model(Settings(model_provider="openai", model_name="big"))
        assert not model.health_check()
        with pytest.raises(ValueError, match="9B"):
            model.generate_text("hello")

    missing = response({"data": [{"id": "other"}]})
    with patch("requests.get", return_value=missing):
        assert not create_model(
            Settings(model_provider="openai", model_name="local-model")
        ).health_check()


def test_openai_env_aliases(tmp_path, monkeypatch):
    path = tmp_path / ".env"
    path.write_text(
        "MODEL_PROVIDER=openai\n"
        "MODEL_BASE_URL=http://localhost:9000/v1\n"
        "MODEL_API_KEY=from-model-key\n"
    )
    for key in ("OPENAI_BASE_URL", "OPENAI_API_KEY", "MODEL_BASE_URL", "MODEL_API_KEY"):
        monkeypatch.delenv(key, raising=False)
    settings = Settings.load(path)
    assert settings.openai_base_url == "http://localhost:9000/v1"
    assert settings.openai_api_key.get_secret_value() == "from-model-key"


def test_openai_session_header_for_opencode_endpoint():
    settings = Settings(
        model_provider="openai",
        model_name="deepseek-v4.1-flash",
        openai_base_url="https://opencode.ai/inference/go/openai/v1",
        openai_session_id="ses_test_123",
    )
    with patch("requests.get", return_value=response({"data": [{"id": "deepseek-v4.1-flash"}]})) as get:
        model = create_model(settings)
        assert model.health_check()
        headers = get.call_args.kwargs["headers"]
        assert headers["x-opencode-session"] == "ses_test_123"
        assert headers["User-Agent"] == "vnbizgraph/1.0"
