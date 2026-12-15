import hashlib
import time
from typing import Protocol, TypeVar
from urllib.parse import urlparse

import requests
from pydantic import BaseModel

from .config import Settings

T = TypeVar("T", bound=BaseModel)


class LanguageModel(Protocol):
    def health_check(self) -> bool: ...
    def generate_text(self, prompt: str) -> str: ...
    def generate_json(self, prompt: str, schema: type[T]) -> T: ...


class OllamaModel:
    def __init__(self, settings: Settings):
        self.settings = settings
        self._size_verified = False

    def _post(self, path: str, payload: dict) -> dict:
        url = self.settings.ollama_base_url.rstrip("/") + path
        for attempt in range(self.settings.model_max_retries + 1):
            try:
                response = requests.post(url, json=payload, timeout=self.settings.model_timeout_seconds)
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

    def _check_model(self):
        self._size_verified = False
        info = self._post("/api/show", {"model": self.settings.model_name})
        metadata = info.get("model_info")
        size = metadata.get("general.parameter_count") if isinstance(metadata, dict) else None
        if type(size) is not int or not 0 < size <= 9_000_000_000:
            raise ValueError("Model requires a verified parameter count of at most 9B")
        self._size_verified = True

    def health_check(self) -> bool:
        try:
            self._check_model()
        except (requests.RequestException, ValueError):
            return False
        return True

    def _generate(self, prompt: str, schema: dict | None = None) -> str:
        if not prompt.strip():
            raise ValueError("Empty prompt")
        if not self._size_verified:
            self._check_model()
        payload = {"model": self.settings.model_name, "prompt": prompt, "stream": False,
                   "options": {"num_ctx": self.settings.model_context_length,
                               "temperature": self.settings.model_temperature}}
        if schema is not None:
            payload["format"] = schema
        reply = self._post("/api/generate", payload)
        text = reply.get("response")
        if reply.get("done") is not True or not isinstance(text, str) or not text.strip():
            raise ValueError("Incomplete or empty Ollama generation")
        return text.strip()

    def generate_text(self, prompt: str) -> str:
        return self._generate(prompt)

    def answer_chat(self, messages: list[dict], schema: dict, output_limit: int) -> dict:
        """One generation attempt using exactly the budgeted chat envelope."""
        if not self._size_verified:
            self._check_model()
        response = requests.post(self.settings.ollama_base_url.rstrip("/") + "/api/chat", json={
            "model": self.settings.model_name, "messages": messages, "stream": False, "format": schema,
            "options": {"num_ctx": self.settings.model_context_length, "num_predict": output_limit,
                        "temperature": 0}}, timeout=self.settings.model_timeout_seconds)
        response.raise_for_status()
        return response.json()

    def generate_json(self, prompt: str, schema: type[T]) -> T:
        return schema.model_validate_json(self._generate(prompt, schema.model_json_schema()), strict=True)


OPENAI_PROVIDERS = frozenset({
    "openai",
    "openai-compatible",
    "openai_compatible",
    "openai_compat",
    "compatible",
})


def _closed_schema(value):
    """Require closed objects for providers that enforce strict JSON schemas."""
    if isinstance(value, dict):
        result = {key: _closed_schema(item) for key, item in value.items()}
        if result.get("type") == "object" or "properties" in result:
            result["additionalProperties"] = False
            if isinstance(result.get("properties"), dict):
                result["required"] = list(result["properties"])
        return result
    if isinstance(value, list):
        return [_closed_schema(item) for item in value]
    return value


def _parameter_count(entry: dict) -> int | None:
    candidates = [
        entry.get("parameter_count"),
        (entry.get("meta") or {}).get("parameter_count"),
        (entry.get("model_info") or {}).get("general.parameter_count"),
    ]
    return next((size for size in candidates if type(size) is int), None)


class OpenAICompatibleModel:
    """Adapter for OpenAI-compatible /v1 chat completions servers."""

    def __init__(self, settings: Settings):
        self.settings = settings
        base = (settings.openai_base_url or settings.ollama_base_url).rstrip("/")
        self.base_url = base if base.endswith("/v1") else base + "/v1"
        self._verified = False
        self.size_verified = False

    def _headers(self) -> dict[str, str]:
        headers = {
            "Content-Type": "application/json",
            "User-Agent": "vnbizgraph/1.0",
        }
        key = self.settings.openai_api_key.get_secret_value()
        if key:
            headers["Authorization"] = f"Bearer {key}"
        if (
            self.settings.openai_session_id
            or urlparse(self.base_url).hostname == "opencode.ai"
        ):
            session = self.settings.openai_session_id or (
                "ses_vnbizgraph_"
                + hashlib.sha256(
                    f"{self.base_url}|{self.settings.model_name}".encode()
                ).hexdigest()[:16]
            )
            headers["x-opencode-session"] = session
        return headers

    def _request(self, method: str, path: str, payload: dict | None = None) -> dict:
        url = self.base_url + path
        for attempt in range(self.settings.model_max_retries + 1):
            try:
                if method == "GET":
                    response = requests.get(
                        url,
                        headers=self._headers(),
                        timeout=self.settings.model_timeout_seconds,
                    )
                else:
                    response = requests.post(
                        url,
                        json=payload,
                        headers=self._headers(),
                        timeout=self.settings.model_timeout_seconds,
                    )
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
                raise ValueError("Invalid OpenAI-compatible response")
            return data
        raise AssertionError("Unreachable retry state")

    def _check_model(self):
        self._verified = False
        self.size_verified = False
        data = self._request("GET", "/models")
        models = data.get("data")
        if not isinstance(models, list):
            raise ValueError("Invalid model list")
        entries = [item for item in models if isinstance(item, dict)]
        entry = next(
            (item for item in entries
             if item.get("id") == self.settings.model_name),
            None,
        )
        if entry is None:
            raise ValueError("Configured model is not available")
        size = _parameter_count(entry)
        if size is not None and not 0 < size <= 9_000_000_000:
            raise ValueError("Model requires a verified parameter count of at most 9B")
        self.size_verified = size is not None
        self._verified = True

    def health_check(self) -> bool:
        try:
            self._check_model()
        except (requests.RequestException, ValueError):
            return False
        return True

    def _chat(self, messages: list[dict], schema: dict | None = None,
              max_tokens: int | None = None, temperature: float | None = None) -> dict:
        payload = {
            "model": self.settings.model_name,
            "messages": messages,
            "stream": False,
            "temperature": (
                self.settings.model_temperature
                if temperature is None else temperature
            ),
        }
        if max_tokens is not None:
            payload["max_tokens"] = max_tokens
        if schema is not None:
            payload["response_format"] = {
                "type": "json_schema",
                "json_schema": {
                    "name": "response",
                    "schema": _closed_schema(schema),
                },
            }
        return self._request("POST", "/chat/completions", payload)

    @staticmethod
    def _parse_choice(data: dict) -> tuple[str, str]:
        choices = data.get("choices")
        if not isinstance(choices, list) or not choices:
            raise ValueError("Missing OpenAI-compatible choices")
        choice = choices[0]
        message = choice.get("message") if isinstance(choice, dict) else None
        content = message.get("content") if isinstance(message, dict) else None
        if not isinstance(content, str):
            raise ValueError("Invalid OpenAI-compatible message")
        finish = choice.get("finish_reason")
        return content.strip(), finish if isinstance(finish, str) else "stop"

    def _generate(self, prompt: str, schema: dict | None = None) -> str:
        if not prompt.strip():
            raise ValueError("Empty prompt")
        if not self._verified:
            self._check_model()
        data = self._chat([{"role": "user", "content": prompt}], schema=schema)
        text, _ = self._parse_choice(data)
        if not text:
            raise ValueError("Empty OpenAI-compatible generation")
        return text

    def generate_text(self, prompt: str) -> str:
        return self._generate(prompt)

    def generate_json(self, prompt: str, schema: type[T]) -> T:
        return schema.model_validate_json(
            self._generate(prompt, schema.model_json_schema()),
            strict=True,
        )

    def answer_chat(self, messages: list[dict], schema: dict, output_limit: int) -> dict:
        """One generation attempt using exactly the budgeted chat envelope."""
        if not self._verified:
            self._check_model()
        data = self._chat(
            messages,
            schema=schema,
            max_tokens=output_limit,
            temperature=0,
        )
        content, finish = self._parse_choice(data)
        usage = data.get("usage") if isinstance(data.get("usage"), dict) else {}
        return {
            "done": True,
            "done_reason": finish,
            "message": {"content": content},
            "prompt_eval_count": usage.get("prompt_tokens"),
            "eval_count": usage.get("completion_tokens"),
        }


def create_model(settings: Settings) -> LanguageModel:
    provider = settings.model_provider.casefold()
    if provider == "ollama":
        return OllamaModel(settings)
    if provider in OPENAI_PROVIDERS:
        return OpenAICompatibleModel(settings)
    raise ValueError(f"Unsupported model provider: {settings.model_provider}")
