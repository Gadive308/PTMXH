import time
from typing import Protocol, TypeVar

import requests
from pydantic import BaseModel

from .config import Settings
from .runner_tokens import RunnerTokens, TOKENIZER_ERRORS, render_prompt

T = TypeVar("T", bound=BaseModel)


class LanguageModel(Protocol):
    def health_check(self) -> bool: ...
    def generate_text(self, prompt: str) -> str: ...
    def generate_json(self, prompt: str, schema: type[T]) -> T: ...


class OllamaModel:
    def __init__(self, settings: Settings):
        self.settings = settings
        self.tokenizer = RunnerTokens(settings)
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
        reserve = self.settings.understanding_output_reserve
        available = self.settings.model_context_length - reserve - self.settings.context_safety_margin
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
        reply = self._post("/api/generate", payload)
        text = reply.get("response")
        used, generated = reply.get("prompt_eval_count"), reply.get("eval_count")
        if (reply.get("done") is not True or reply.get("done_reason") != "stop"
                or type(used) is not int or not 0 < used <= min(bound, available)
                or (exact is not None and used != exact)
                or type(generated) is not int or not 0 < generated <= reserve
                or not isinstance(text, str) or not text.strip()):
            raise ValueError("Incomplete or empty Ollama generation")
        return text.strip()

    def generate_text(self, prompt: str) -> str:
        return self._generate(prompt)

    def answer_chat(self, messages: list[dict], schema: dict, output_limit: int) -> dict:
        """One generation attempt using exactly the budgeted chat envelope."""
        if type(output_limit) is not int or not 0 < output_limit < self.settings.model_context_length - self.settings.context_safety_margin:
            raise ValueError("Invalid answer output reservation")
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


def create_model(settings: Settings) -> LanguageModel:
    if settings.model_provider.casefold() == "ollama":
        return OllamaModel(settings)
    raise ValueError(f"Unsupported model provider: {settings.model_provider}")
