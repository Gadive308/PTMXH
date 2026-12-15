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
    replies += [response({"done": True, "response": text, "done_reason": "stop", "prompt_eval_count": 8,
                          "eval_count": 5}) for text in ('hello', '{"number": 1}', '{"number":"x"}')]
    with patch("requests.post", side_effect=replies) as post:
        model = create_model(Settings(model_name="custom", model_timeout_seconds=13))
        assert model.generate_text("Hi") == "hello"
        assert model.generate_json("Number?", Number).number == 1
        with pytest.raises(ValidationError):
            model.generate_json("Number?", Number)
        assert post.call_args.kwargs["timeout"] == 13
        payload = post.call_args.kwargs["json"]
        assert payload["options"]["num_ctx"] == 16384 and payload["options"]["num_predict"] == 1024
        assert payload["model"] == "custom" and payload["format"] == Number.model_json_schema()


def test_transient_retry_budget():
    with patch("requests.post", side_effect=requests.Timeout) as post, patch("time.sleep"):
        assert not create_model(Settings(model_max_retries=2)).health_check()
        assert post.call_count == 3


@pytest.mark.parametrize("window", [4096, 16384])
def test_same_context_and_distinct_reserves(window):
    cfg = Settings(model_context_length=window)
    model = create_model(cfg)
    model._size_verified = True
    with patch("requests.post", return_value=response(dict(done=True, done_reason="stop", response="ok",
                                                          prompt_eval_count=12, eval_count=1))) as post:
        model.generate_text("hello")
        model.answer_chat([], {}, cfg.answer_output_reserve)
        opts = [c.kwargs["json"]["options"] for c in post.call_args_list]
        assert [(o["num_ctx"], o["num_predict"]) for o in opts] == [(window, 1024), (window, 512)]


@pytest.mark.parametrize("bad", [dict(done_reason="length"), dict(eval_count=1025),
                                  dict(prompt_eval_count=4999), dict(prompt_eval_count=None)])
def test_reject_truncated_understanding(bad):
    model = create_model(Settings())
    model._size_verified = True
    model.tokenizer = Mock()
    model.tokenizer.count_prompt.return_value = 5000
    reply = dict(done=True, done_reason="stop", response="ok", prompt_eval_count=5000, eval_count=2)
    with patch("requests.post", return_value=response({**reply, **bad})) as post:
        with pytest.raises(ValueError, match="Incomplete"):
            model.generate_text("a"*6000)
        assert post.call_count == 1


def test_guard_context_and_fallback_before_generation():
    for values in (dict(model_context_length=16385), dict(understanding_output_reserve=16256)):
        with pytest.raises(ValidationError):
            Settings(**values)
    model = create_model(Settings())
    model._size_verified = True
    with patch.object(model.tokenizer, "verify", side_effect=ValueError), patch("requests.post") as post:
        with pytest.raises(ValueError, match="budget"):
            model.generate_text("漢"*6000)
        post.assert_not_called()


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
