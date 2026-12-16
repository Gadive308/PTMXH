import json
import time
from dataclasses import dataclass
from typing import Protocol, TypeVar
from urllib.parse import urlparse

import requests
from pydantic import BaseModel

from .config import ACADEMIC_LIMIT, OPENAI_PROVIDERS, Settings
from .runner_tokens import RunnerTokens, TOKENIZER_ERRORS, render_prompt

T = TypeVar("T", bound=BaseModel)


class LanguageModel(Protocol):
    def health_check(self) -> bool: ...
    def generate_text(self, prompt: str) -> str: ...
    def generate_json(self, prompt: str, schema: type[T], *, stage="understanding", token_budget=None) -> T: ...


@dataclass
class Usage:
    stage: str
    counting_method: str
    estimated_input_tokens: int
    exact_input_tokens: int | None = None
    input_tokens: int | None = None
    output_tokens: int | None = None
    reasoning_tokens: int | None = None
    cached_tokens: int | None = None
    usage_source: str = "missing"
    finish_reason: str | None = None
    truncated: bool | None = None

    def record(self, reason, used, generated):
        self.finish_reason = reason if reason in ("stop", "length", "content_filter") else None
        self.truncated = None if self.finish_reason is None else reason == "length"
        if all(type(n) is int and n > 0 for n in (used, generated)):
            self.input_tokens, self.output_tokens = used, generated
            self.usage_source = "provider_reported"


def _unique_fields(items):
    obj = dict(items)
    if len(obj) != len(items):
        raise ValueError("duplicate_field")
    return obj


def _parameter_count(entry, profile=None):
    counts = []
    for obj, key in ((entry, "parameter_count"), (entry.get("meta", {}), "parameter_count"),
                     (entry.get("model_info", {}), "general.parameter_count")):
        if not isinstance(obj, dict):
            raise ValueError("invalid_parameter_metadata")
        if key in obj:
            n = obj[key]
            if type(n) is not int or n <= 0:
                raise ValueError("invalid_parameter_metadata")
            counts.append(n)
    if profile and profile.total_parameters is not None:
        counts.append(profile.total_parameters)
    if len(set(counts)) > 1:
        raise ValueError("conflicting_parameter_metadata")
    if profile and not profile.trust_total_metadata:
        return profile.total_parameters
    return counts[0] if counts else None


class ModelAdapter:
    tokenizer = None
    local_verified = False

    def __init__(self, settings):
        self.settings = settings
        self._size_verified = False
        self.logical_calls = self.http_attempts = 0
        self.last_usage = None
        self.usage_by_stage = {}
        self.available = False
        self.parameter_count = None
        self.failure_reason = None

    def _check_model(self):
        self._size_verified = self.available = False
        self.parameter_count = self.failure_reason = None
        self.local_verified = False
        entry = self._lookup()
        self.available = True
        try:
            self.parameter_count = _parameter_count(entry, self.settings.openai_capability_profile
                                                    if self.settings.remote else None)
        except ValueError:
            self.failure_reason = "invalid_parameter_metadata"
            raise ValueError("Invalid parameter metadata (9B policy)") from None
        if self.settings.enforce_parameter_limit and (
                self.parameter_count is None or self.parameter_count > self.settings.max_model_parameters):
            self.failure_reason = "unverified_parameters" if self.parameter_count is None else "parameter_limit"
            raise ValueError("Model failed configured parameter limit (academic threshold 9B)")
        self._checked_at = time.monotonic()
        self._size_verified = True

    def health_check(self) -> bool:
        try:
            self._check_model()
        except (requests.RequestException, ValueError, OSError):
            self.failure_reason = self.failure_reason or "model_unavailable"
            return False
        return True

    def diagnostics(self):
        cfg, size = self.settings, self.parameter_count
        profile = cfg.openai_capability_profile if cfg.remote else None
        return dict(provider=cfg.model_provider, model=cfg.model_name, model_available=self.available,
                    enforce_parameter_limit=cfg.enforce_parameter_limit, max_model_parameters=cfg.max_model_parameters,
                    parameter_count=size, parameter_count_verified=size is not None,
                    parameter_policy_passed=self._size_verified,
                    academic_compliant=size <= ACADEMIC_LIMIT if size is not None else None,
                    configured_context_length=cfg.model_context_length,
                    advertised_context=profile.advertised_context if profile else None,
                    verified_endpoint_context=profile.verified_context if profile else None,
                    effective_context_length=cfg.model_context_length if self._size_verified else None,
                    capabilities_verified=self.available and (profile is not None or self.local_verified),
                    failure_reason=self.failure_reason)

    def _begin(self, usage):
        self.logical_calls += 1
        self.last_usage = usage
        self.usage_by_stage[usage.stage] = usage

    def generate_text(self, prompt, *, token_budget=None):
        return self._generate(prompt, token_budget=token_budget)

    def generate_json(self, prompt, schema: type[T], *, stage="understanding", token_budget=None) -> T:
        text = self._generate(prompt, schema.model_json_schema(), stage, token_budget)
        if not self.settings.remote:
            return schema.model_validate_json(text, strict=True)
        try:
            json.loads(text, object_pairs_hook=_unique_fields)
            return schema.model_validate_json(text, strict=True)
        except (ValueError, RecursionError):
            raise ValueError("invalid_structured_output") from None


class OllamaModel(ModelAdapter):
    def __init__(self, settings: Settings):
        super().__init__(settings)
        self.tokenizer = RunnerTokens(settings)

    def _post(self, path: str, payload: dict) -> dict:
        url = self.settings.ollama_base_url.rstrip("/") + path
        for attempt in range(self.settings.model_max_retries + 1):
            try:
                self.http_attempts += 1
                response = requests.post(url, json=payload, timeout=self.settings.model_timeout_seconds,
                                         allow_redirects=False)
                if response.is_redirect is True:
                    raise ValueError("Unexpected Ollama redirect")
                response.raise_for_status()
            except (requests.ConnectionError, requests.Timeout, requests.HTTPError) as exc:
                if isinstance(exc, requests.HTTPError) and exc.response.status_code not in (429, 502, 503, 504):
                    raise
                if attempt == self.settings.model_max_retries:
                    raise
                time.sleep(0.25 * 2**attempt)
                continue
            data = response.json()
            if not isinstance(data, dict) or data.get("error"):
                raise ValueError("Invalid Ollama response")
            return data
        raise AssertionError("Unreachable retry state")

    def _lookup(self):
        info = self._post("/api/show", {"model": self.settings.model_name})
        capabilities = info.get("capabilities", ["completion"])
        if not isinstance(capabilities, list) or "completion" not in capabilities:
            self.failure_reason = "unsupported_generation"
            raise ValueError("Local generation unavailable")
        metadata = info.get("model_info", {})
        if isinstance(metadata, dict):
            architecture = metadata.get("general.architecture")
            limit = metadata.get(f"{architecture}.context_length")
            if limit is not None:
                if type(limit) is not int or self.settings.model_context_length > limit:
                    self.failure_reason = "unsupported_context"
                    raise ValueError("Unsupported local context")
                self.local_verified = "capabilities" in info
        return info

    def _generate(self, prompt, schema=None, stage="understanding", token_budget=None):
        if not prompt.strip():
            raise ValueError("Empty prompt")
        if not self._size_verified:
            self._check_model()
        _, reserve, available = self.settings.budget(stage, token_budget)
        if available <= 0:
            raise ValueError("Understanding input exceeds context budget")
        bound = len(render_prompt(prompt).encode("utf-8")) + 1
        exact = None
        if bound > available or self.tokenizer.runner:
            try:
                self.tokenizer.verify()
                exact = self.tokenizer.count_prompt(prompt)
            except TOKENIZER_ERRORS:
                self.tokenizer.runner = None
        if (exact if exact is not None else bound) > available:
            raise ValueError("Understanding input exceeds context budget")
        payload = {"model": self.settings.model_name, "prompt": prompt, "stream": False,
                   "options": {"num_ctx": self.settings.model_context_length, "num_predict": reserve,
                               "temperature": self.settings.model_temperature}}
        if schema is not None:
            payload["format"] = schema
        self._begin(Usage(stage, "native_runner_exact" if exact else "estimated_utf8", bound, exact))
        reply = self._post("/api/generate", payload)
        text = reply.get("response")
        used, generated = reply.get("prompt_eval_count"), reply.get("eval_count")
        self.last_usage.record(reply.get("done_reason"), used, generated)
        if (reply.get("done") is not True or reply.get("done_reason") != "stop"
                or type(used) is not int or not 0 < used <= min(bound, available)
                or (exact is not None and used != exact)
                or type(generated) is not int or not 0 < generated <= reserve
                or not isinstance(text, str) or not text.strip()):
            raise ValueError("Incomplete or empty Ollama generation")
        return text.strip()

    def answer_chat(self, messages: list[dict], schema: dict, output_limit: int, *, token_budget=None, exact=None) -> dict:
        """One generation attempt using exactly the budgeted chat envelope."""
        if type(output_limit) is not int or not 0 < output_limit < self.settings.model_context_length - self.settings.context_safety_margin:
            raise ValueError("Invalid answer output reservation")
        if not self._size_verified:
            self._check_model()
        from .context_budget import estimate_input
        _, _, available = self.settings.budget("answer", token_budget, output_limit)
        if messages:
            if len(messages) != 2 or [m["role"] for m in messages] != ["system", "user"]:
                raise ValueError("Unexpected answer envelope")
            system, user = (m["content"] for m in messages)
            bound = estimate_input(system, user)
            if exact is None and bound > available:
                try:
                    self.tokenizer.verify()
                    exact = self.tokenizer.count(system, user)
                except TOKENIZER_ERRORS:
                    self.tokenizer.runner = None
            if (exact if exact is not None else bound) > available:
                raise ValueError("Answer exceeds context budget")
        else:
            bound = estimate_input("", "")
        self._begin(Usage("answer", "native_runner_exact" if exact else "estimated_utf8", bound, exact))
        self.http_attempts += 1
        response = requests.post(self.settings.ollama_base_url.rstrip("/") + "/api/chat", json={
            "model": self.settings.model_name, "messages": messages, "stream": False, "format": schema,
            "options": {"num_ctx": self.settings.model_context_length, "num_predict": output_limit,
                        "temperature": 0}}, timeout=self.settings.model_timeout_seconds, allow_redirects=False)
        response.raise_for_status()
        if response.is_redirect is True:
            raise ValueError("Unexpected Ollama redirect")
        reply = response.json()
        if isinstance(reply, dict):
            self.last_usage.record(reply.get("done_reason"), reply.get("prompt_eval_count"), reply.get("eval_count"))
        return reply


class OpenAICompatibleModel(ModelAdapter):
    """Chat completions at an explicit, owner-verified API root."""

    def __init__(self, settings: Settings):
        super().__init__(settings)
        self.base_url = settings.openai_base_url.rstrip("/")
        self.profile = settings.openai_capability_profile

    def _headers(self) -> dict[str, str]:
        headers = {
            "Content-Type": "application/json",
            "User-Agent": "vnbizgraph/1.0",
        }
        key = self.settings.openai_api_key.get_secret_value()
        if key:
            headers["Authorization"] = f"Bearer {key}"
        if self.settings.openai_session_id and urlparse(self.base_url).hostname == "opencode.ai":
            headers["x-opencode-session"] = self.settings.openai_session_id
        return headers

    def _request(self, method: str, path: str, payload: dict | None = None) -> dict:
        url = self.base_url + path
        retries = self.settings.model_max_retries if method == "GET" else 0
        for attempt in range(retries + 1):
            self.http_attempts += 1
            try:
                with requests.Session() as session:
                    session.trust_env = False
                    options = dict(headers=self._headers(), timeout=self.settings.model_timeout_seconds,
                                   allow_redirects=False)
                    response = (session.get(url, **options) if method == "GET"
                                else session.post(url, json=payload, **options))
                    code = response.status_code
                    if code == 200:
                        data = response.json(object_pairs_hook=_unique_fields)
                        if not isinstance(data, dict) or data.get("error"):
                            raise ValueError("Invalid provider response")
                        return data
                    retryable = code in (429, 502, 503, 504)
                    reason = "authentication_failed" if code in (401, 403) else "provider_http_error"
            except (requests.ConnectionError, requests.Timeout):
                retryable, reason = True, "provider_unreachable"
            except (requests.RequestException, ValueError, RecursionError, OSError):
                retryable, reason = False, "invalid_provider_response"
            if not retryable or attempt == retries:
                self.failure_reason = reason
                raise ValueError(reason)
            time.sleep(0.25 * 2**attempt)

    def _lookup(self):
        models = self._request("GET", "/models").get("data")
        if not isinstance(models, list):
            raise ValueError("Invalid model list")
        entries = [m for m in models if isinstance(m, dict) and m.get("id") == self.settings.model_name]
        if len(entries) != 1:
            raise ValueError("Configured model is not uniquely available")
        if self.profile.require_model_limits:
            limits = entries[0].get("limit")
            stages = ("understanding", "answer", "auxiliary")
            required = {
                "context": self.settings.model_context_length,
                "input": max(self.settings.budget(stage)[2] for stage in stages),
                "output": self.profile.max_output,
            }
            if not isinstance(limits, dict) or any(
                type(limits.get(key)) is not int or limits[key] < minimum
                for key, minimum in required.items()
            ):
                self.failure_reason = "unsupported_context"
                raise ValueError("Endpoint limits missing or below profile requirements")
        for name in ("context_length", "max_context_length"):
            if name in entries[0]:
                limit = entries[0][name]
                if type(limit) is not int or limit < self.settings.model_context_length:
                    self.failure_reason = "unsupported_context"
                    raise ValueError("Endpoint context mismatch")
        return entries[0]

    def _parse_choice(self, data):
        choices = data.get("choices")
        if (not isinstance(choices, list) or len(choices) != 1 or not isinstance(choices[0], dict)
                or data.get("model", self.settings.model_name) != self.settings.model_name):
            raise ValueError("invalid_completion")
        choice = choices[0]
        message, finish = choice.get("message"), choice.get("finish_reason")
        usage = data.get("usage")
        meter = self.last_usage
        meter.record(finish, None, None)
        if (finish != "stop" or not isinstance(message, dict) or message.get("refusal")
                or message.get("tool_calls") or message.get("function_call")
                or message.get("role", "assistant") != "assistant"
                or not isinstance(message.get("content"), str) or not message["content"].strip()):
            raise ValueError("incomplete_generation")
        for field in ("reasoning_content", "reasoning"):
            if message.get(field) is not None and (
                    not self.profile.reasoning or not isinstance(message[field], str)):
                raise ValueError("unsupported_reasoning")
        if not isinstance(usage, dict):
            raise ValueError("missing_usage")
        meter.record(finish, usage.get("prompt_tokens"), usage.get("completion_tokens"))
        if "total_tokens" in usage and (type(usage["total_tokens"]) is not int or meter.input_tokens is None
                                        or usage["total_tokens"] != meter.input_tokens + meter.output_tokens):
            raise ValueError("invalid_usage")
        if meter.input_tokens is None:
            raise ValueError("invalid_usage")
        for parent, key, attr, total in (
                ("prompt_tokens_details", "cached_tokens", "cached_tokens", meter.input_tokens),
                ("completion_tokens_details", "reasoning_tokens", "reasoning_tokens", meter.output_tokens)):
            details = usage.get(parent, {})
            if not isinstance(details, dict):
                raise ValueError("invalid_usage")
            if key in details:
                count = details[key]
                if type(count) is not int or not 0 <= count <= total:
                    raise ValueError("invalid_usage")
                setattr(meter, attr, count)
        if meter.reasoning_tokens and not self.profile.reasoning:
            raise ValueError("unsupported_reasoning")
        content = message["content"].strip()
        key = self.settings.openai_api_key.get_secret_value()
        if (key and key in content) or "<think>" in content or "</think>" in content:
            raise ValueError("invalid_final_content")
        return content

    def _chat(self, messages, schema, stage, token_budget, output_limit=None):
        _, reserve, available = self.settings.budget(stage, token_budget, output_limit)
        payload = self.settings.payload(messages, schema, reserve, stage)
        estimate = self.profile.estimate(payload)
        if estimate > available or reserve > self.profile.max_output:
            raise ValueError("request_over_budget")
        if not self._size_verified or time.monotonic() - self._checked_at > 60:
            self._check_model()
        self._begin(Usage(stage, "estimated_profile_bytes", estimate))
        content = self._parse_choice(self._request("POST", "/chat/completions", payload))
        if self.last_usage.input_tokens > estimate or self.last_usage.output_tokens > reserve:
            raise ValueError("token_mismatch")
        return content

    def _generate(self, prompt, schema=None, stage="understanding", token_budget=None):
        if not prompt.strip():
            raise ValueError("Empty prompt")
        return self._chat([{"role": "user", "content": prompt}], schema, stage, token_budget)

    def answer_chat(self, messages, schema, output_limit, *, token_budget=None, exact=None):
        content = self._chat(messages, schema, "answer", token_budget, output_limit)
        return {"done": True, "done_reason": self.last_usage.finish_reason, "message": {"content": content},
                "prompt_eval_count": self.last_usage.input_tokens, "eval_count": self.last_usage.output_tokens}


def create_model(settings: Settings) -> LanguageModel:
    provider = settings.model_provider.casefold()
    if provider == "ollama":
        return OllamaModel(settings)
    if provider in OPENAI_PROVIDERS:
        return OpenAICompatibleModel(settings)
    raise ValueError("Unsupported model provider")
