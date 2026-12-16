"""Offline provider contracts. No external HTTP or launcher processes."""
import json
import sys
from types import SimpleNamespace
from unittest.mock import Mock, patch

import pytest
import requests

from test_chatbot_adapters import Number, openai_reply, profile, remote, response
from test_chatbot_context import relation_result
from test_chatbot_orchestrator import core, draft
from vnbizgraph import api
from vnbizgraph.api_models import HealthResponse
from vnbizgraph.chatbot.answers import HybridAnswerGenerator, INSTRUCTIONS
from vnbizgraph.chatbot.config import Settings
from vnbizgraph.chatbot.context_budget import BoundedContextManager
from vnbizgraph.chatbot.models import create_model, OpenAICompatibleModel
from vnbizgraph.chatbot.orchestrator import GraphRAGOrchestrator


@pytest.fixture
def network(monkeypatch):
    get = Mock(return_value=response({"data": [{"id": "local-model", "parameter_count": 4_000_000_000}]}))
    post = Mock(return_value=openai_reply('{"number":1}'))
    monkeypatch.setattr(requests.Session, "get", get)
    monkeypatch.setattr(requests.Session, "post", post)
    monkeypatch.setattr(requests.Session, "request", Mock(side_effect=AssertionError("unexpected HTTP")))
    return get, post


@pytest.mark.parametrize("alias", ["openai", "openai_compatible", "OPENAI-COMPATIBLE", "openai_compat", "compatible"])
def test_factory(alias):
    assert isinstance(create_model(remote(model_provider=alias)), OpenAICompatibleModel)


@pytest.mark.parametrize("change", [
    None, {}, {"context": 131071}, {"input": 130431}, {"output": 4095}, {"input": True},
])
def test_live_limit_profile(network, change):
    entry = {"id": "local-model", "parameter_count": 4_000_000_000}
    if change is not None:
        entry["limit"] = {"context": 131072, "input": 130432, "output": 4096} | change
    network[0].return_value = response({"data": [entry]})
    cfg = remote(model_context_length=131072, openai_capability_profile=profile(require_model_limits=True))
    model = create_model(cfg)
    assert model.health_check() is (change == {})
    if change != {}:
        assert model.failure_reason == "unsupported_context"
        with pytest.raises(ValueError):
            model.generate_json("Hi", Number)
        network[1].assert_not_called()


def test_rate_limited_generation_is_not_replayed(network):
    network[1].return_value.status_code = 429
    model = create_model(remote())
    with pytest.raises(ValueError, match="provider_http_error"):
        model.generate_json("Hi", Number)
    assert network[1].call_count == 1


@pytest.mark.parametrize("count,enforce,threshold,allowed,academic", [
    (4, True, 3, False, True), (9_000_000_000, True, 9_000_000_000, True, True),
    (35_000_000_000, True, 40_000_000_000, True, False), (35_000_000_000, True, 9_000_000_000, False, False),
    (35_000_000_000, False, 9, True, False), (None, False, 9, True, None), (None, True, 9, False, None)])
@pytest.mark.parametrize("local", [False, True])
def test_policy(network, count, enforce, threshold, allowed, academic, local):
    info = {} if count is None else {"general.parameter_count": count}
    entry = {"id": "local-model", "active_parameters": 1, "model_info": info}
    network[0].return_value = response({"data": [entry]})
    cfg = (Settings if local else remote)(max_model_parameters=threshold, enforce_parameter_limit=enforce)
    model = create_model(cfg)
    with patch("requests.post", return_value=response(entry)):
        assert model.health_check() is allowed
    status = model.diagnostics()
    assert status["model_available"] and status["parameter_policy_passed"] is allowed
    assert status["academic_compliant"] is academic
    assert status["parameter_count_verified"] is (count is not None)


@pytest.mark.parametrize("info", [{"meta": []}, {"model_info": "bad"}, {"parameter_count": True},
                                 {"parameter_count": -1}, {"parameter_count": "4B"}, {"parameter_count": 0},
                                 {"parameter_count": 4, "meta": {"parameter_count": 5}},
                                 {"context_length": 4096}])
def test_malformed_metadata_even_experimental(network, info):
    network[0].return_value = response({"data": [dict(info, id="local-model")]})
    assert not create_model(remote(enforce_parameter_limit=False)).health_check()


def test_trust_registry(network):
    cfg = profile(trust_total_metadata=False)
    assert not create_model(remote(openai_capability_profile=cfg)).health_check()
    cfg["total_parameters"] = 4_000_000_000
    assert create_model(remote(openai_capability_profile=cfg)).health_check()
    cfg["total_parameters"] += 1
    assert not create_model(remote(openai_capability_profile=cfg)).health_check()


@pytest.mark.parametrize("url", ["http://example.org/v1", "https://u:test-only@example.org/v1",
                                 "https://example.org/v1?key=test-only", "https://example.org/a#b",
                                 "http://localhost.example.org", "https://example.org/../v1", "https://example.org:65536"])
def test_unsafe_endpoint(url):
    with pytest.raises(ValueError) as exc:
        remote(openai_base_url=url, openai_capability_profile=profile(url=url))
    assert "test-only" not in str(exc.value)


def test_explicit_settings(tmp_path, monkeypatch):
    with pytest.raises(ValueError, match="MODEL_NAME"):
        Settings(model_provider="openai", openai_base_url="https://example.org")
    with pytest.raises(ValueError, match="authentication"):
        remote(openai_api_key="")
    with pytest.raises(ValueError, match="profile"):
        remote(openai_capability_profile=None)
    path = tmp_path / "settings.txt"
    path.write_text("MODEL_PROVIDER=ollama\nOPENAI_API_KEY=file-value\n")
    monkeypatch.setenv("VNBIZGRAPH_CONFIG_FILE", str(path))
    monkeypatch.setenv("MODEL_API_KEY", "process-value")
    assert Settings.load().openai_api_key.get_secret_value() == "process-value"
    monkeypatch.setenv("OPENAI_API_KEY", "conflict-value")
    with pytest.raises(ValueError, match="Conflicting") as exc:
        Settings.load()
    assert "process-value" not in str(exc.value) and "conflict-value" not in str(exc.value)


@pytest.mark.parametrize("limit", [16384, 131072])
def test_context_and_stage_caps(limit, network):
    cfg = remote(model_context_length=limit, auxiliary_output_reserve=80,
                 openai_capability_profile=profile(output_parameter="max_completion_tokens",
                                                  temperature_supported=False))
    model = create_model(cfg)
    for stage in ("understanding", "auxiliary"):
        assert model.generate_json("Hi", Number, stage=stage).number == 1
    model.answer_chat([{"role": "user", "content": "x"}], {}, 512)
    payloads = [c.kwargs["json"] for c in network[1].call_args_list]
    assert [p["max_completion_tokens"] for p in payloads] == [1024, 80, 512]
    assert all("temperature" not in p and p["response_format"]["json_schema"]["strict"] for p in payloads)
    assert model.last_usage.estimated_input_tokens > len(json.dumps(payloads[-1]))
    assert model.last_usage.input_tokens == 12 and model.last_usage.exact_input_tokens is None
    assert model.logical_calls == 3 and model.http_attempts == 4
    with pytest.raises(ValueError):
        remote(model_context_length=131072, openai_capability_profile=profile(verified_context=16384))
    with pytest.raises(ValueError):
        remote(model_context_length=131073)
    with pytest.raises(ValueError):
        remote(openai_capability_profile=profile(max_output=256))


def test_no_history_or_schema_bypass(network, core):
    cfg = remote()
    app = GraphRAGOrchestrator(core[1], cfg)
    r = app.run("ABC là gì?", token_budget=1500)
    assert r.error and r.error.stage == "understanding"
    model = create_model(cfg)
    with pytest.raises(ValueError, match="budget"):
        model.generate_json("x", Number, token_budget=1200)
    with pytest.raises(ValueError, match="budget"):
        model.generate_text("x", token_budget=1200)
    with pytest.raises(ValueError, match="budget"):
        model.answer_chat([], {"enum": ["x"*20000]}, 512)
    with pytest.raises(ValueError, match="budget"):
        create_model(remote(auxiliary_input_budget=20)).generate_json("x", Number, stage="auxiliary")
    with pytest.raises(ValueError, match="budget"):
        create_model(remote(answer_input_budget=1)).answer_chat([], {}, 10)
    local = create_model(Settings())
    local._size_verified = True
    with pytest.raises(ValueError, match="budget"):
        local.generate_json("Hello", Number, token_budget=1152)
    network[1].assert_not_called()


@pytest.mark.parametrize("change", ["length", "absent", "refusal", "empty", "invalid_json", "duplicate",
                                     "invalid_schema", "missing_usage", "bad_usage", "reasoning_only",
                                     "reasoning_unexpected", "wrong_model", "over_budget", "malformed_details"])
def test_invalid_completions(network, change):
    reply = network[1].return_value.json.return_value
    choice = reply["choices"][0]
    msg = choice["message"]
    if change == "length":
        choice["finish_reason"] = "length"
    elif change == "absent":
        del choice["finish_reason"]
    elif change == "refusal":
        msg["refusal"] = "declined"
    elif change == "missing_usage":
        del reply["usage"]
    elif change == "bad_usage":
        reply["usage"]["completion_tokens"] = True
    elif change == "over_budget":
        reply["usage"]["completion_tokens"] = 1025
    elif change == "malformed_details":
        reply["usage"]["completion_tokens_details"] = []
    elif change.startswith("reasoning"):
        msg["reasoning_content"] = "internal"
        if change == "reasoning_only":
            del msg["content"]
    elif change == "wrong_model":
        reply["model"] = "other"
    else:
        msg["content"] = {"empty": " ", "invalid_json": '{"number":', "duplicate": '{"number":1,"number":2}',
                          "invalid_schema": '{"number":"x"}'}[change]
    model = create_model(remote())
    with pytest.raises(ValueError):
        model.generate_json("Hi", Number)
    if change == "missing_usage":
        assert model.last_usage.usage_source == "missing" and model.last_usage.input_tokens is None
    if change == "length":
        assert model.last_usage.truncated
    assert network[1].call_count == 1


def test_explicit_json_object_and_reasoning(network):
    with pytest.raises(ValueError):
        remote(openai_capability_profile=profile(structured_mode="text"))
    cfg = remote(openai_capability_profile=profile(structured_mode="json_object", reasoning=True))
    data = network[1].return_value.json.return_value
    data["choices"][0]["message"]["reasoning_content"] = "private reasoning"
    data["usage"].update(completion_tokens_details={"reasoning_tokens": 3},
                         prompt_tokens_details={"cached_tokens": 7}, total_tokens=16)
    m = create_model(cfg)
    assert m.generate_json("Hi", Number).number == 1
    body = network[1].call_args.kwargs["json"]
    assert body["response_format"] == {"type": "json_object"} and "number" in body["messages"][0]["content"]
    assert (m.last_usage.output_tokens, m.last_usage.reasoning_tokens, m.last_usage.cached_tokens) == (4, 3, 7)


@pytest.mark.parametrize("status,attempts", [(301, 1), (401, 1), (403, 1), (404, 1), (429, 2), (503, 2)])
def test_retry_and_secret_safety(network, status, attempts, caplog):
    cfg = remote()
    network[0].return_value.status_code = status
    model = create_model(cfg)
    with patch("time.sleep"):
        assert not model.health_check()
    assert network[0].call_count == attempts and network[0].call_args.kwargs["allow_redirects"] is False
    network[0].return_value.status_code = 200
    network[1].side_effect = requests.Timeout("test-only")
    with pytest.raises(ValueError) as exc:
        model.answer_chat([], {}, 64)
    assert network[1].call_count == 1 and not network[1].call_args.kwargs["allow_redirects"]
    assert "test-only" not in str(exc.value) + repr(cfg) + cfg.model_dump_json() + str(model.diagnostics()) + caplog.text


@pytest.mark.parametrize("allowed", [True, False])
def test_health(network, allowed):
    cfg = remote(max_model_parameters=9_000_000_000 if allowed else 1)
    req = SimpleNamespace(app=SimpleNamespace(state=SimpleNamespace(settings=cfg, graph=Mock())))
    req.app.state.graph.health_check.return_value = True
    result = api.health(req)
    health = HealthResponse.model_validate_json(result.body)
    assert result.status_code == (200 if allowed else 503)
    assert health.model_available and health.academic_compliant and not health.ollama_model_available
    assert health.parameter_policy_passed is allowed and health.capabilities_verified
    assert b"test-only" not in result.body
    assert network[0].call_args.kwargs["timeout"] == 3


def test_remote_temporal_guard_and_grounding(network, core):
    cfg = remote()
    app = GraphRAGOrchestrator(core[1], cfg)
    network[1].return_value = openai_reply(json.dumps(draft("direct_relationship", ["ABC"], ["ACQUIRED"], 1)))
    r = app.run("ABC đã mua lại công ty nào gần nhất?")
    assert r.status in ("clarification_required", "stage_error")
    core[1]._read.assert_not_called()
    r = relation_result(2)
    r.context = BoundedContextManager(cfg).prepare(r, system_instructions=INSTRUCTIONS)
    for kind in ("valid", "invented", "missing_usage"):
        def respond(url, **options):
            fields = options["json"]["response_format"]["json_schema"]["schema"]["properties"]
            obj = {k: v["enum"][0] for k, v in fields.items()}
            if kind == "invented":
                obj["buoc_1"] = "fabricated"
            reply = openai_reply(json.dumps(obj))
            if kind == "missing_usage":
                del reply.json.return_value["usage"]
            return reply
        network[1].side_effect = respond
        answer = HybridAnswerGenerator(app.understanding.model).generate(r)
        assert answer.method == ("model" if kind == "valid" else "fallback")
        assert len(answer.citations) == 2 and "fabricated" not in answer.text


@pytest.mark.skipif(sys.platform != "win32", reason="Windows lifecycle")
@pytest.mark.parametrize("local", [True, False])
def test_launcher_modes(network, local, monkeypatch, tmp_path):
    from scripts import launcher
    cfg = Settings() if local else remote()
    page = tmp_path / "frontend/dist/index.html"
    page.parent.mkdir(parents=True)
    page.touch()
    monkeypatch.setattr(launcher, "ROOT", tmp_path)
    monkeypatch.setattr(launcher, "URL", "http://127.0.0.1:18010")
    monkeypatch.setenv("MODEL_API_KEY", "test-only")
    monkeypatch.setattr(Settings, "load", lambda: cfg)
    monkeypatch.setattr(launcher, "check_database", Mock())
    monkeypatch.setattr(launcher, "listening", Mock(return_value=False))
    monkeypatch.setattr(launcher, "neo_command", Mock(return_value=[]))
    monkeypatch.setattr(launcher, "wait_until", Mock())
    monkeypatch.setattr(launcher.shutil, "which", Mock(return_value="ollama"))
    monkeypatch.setattr(launcher, "get", Mock(return_value={"version": "mock", "models": [{"name": cfg.model_name}]}))
    started = {}
    def launch(name, args, env, state, records):
        if name == "web":
            assert args[-2:] == ["--port", "18010"]
        started[name] = env.copy()
        state[name] = {}
        return state[name]
    monkeypatch.setattr(launcher, "launch", launch)
    with patch("neo4j.GraphDatabase.driver"):
        launcher.services("run", {}, [])
    assert ("ollama" in started) is local and "MODEL_API_KEY" not in started["neo4j"]
    assert ("MODEL_API_KEY" in started["web"]) is not local
    if local:
        assert started["ollama"]["OLLAMA_CONTEXT_LENGTH"] == "16384"
    else:
        launcher.get.assert_not_called()
