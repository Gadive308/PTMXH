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
