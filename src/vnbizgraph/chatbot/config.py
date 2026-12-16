import json
import os
import re
from pathlib import Path
from typing import Literal
from urllib.parse import urlsplit

from dotenv import dotenv_values
from pydantic import BaseModel, ConfigDict, Field, SecretStr, model_validator

MAX_CONTEXT_LENGTH = 16384
DEFAULT_HISTORY_TURNS = 16


OPENAI_PROVIDERS = frozenset({"openai", "openai-compatible", "openai_compatible", "openai_compat", "compatible"})
ACADEMIC_LIMIT = 9_000_000_000
REMOTE_MAX_CONTEXT = 131072
API_KEYS = {"OPENAI_API_KEY", "MODEL_API_KEY"}


def local_environment():
    return {k: os.environ[k] for k in os.environ if k.upper() not in API_KEYS}


def _normalize(source):
    result = {}
    aliases = {"MODEL_BASE_URL": "OPENAI_BASE_URL", "MODEL_API_KEY": "OPENAI_API_KEY"}
    for key, value in source.items():
        name = aliases.get(key.upper(), key.upper())
        if name in result and result[name] != value:
            raise ValueError("Conflicting configuration aliases")
        result[name] = value
    return result


def _strict_schema(schema):
    # Optional draft fields are nullable. Require an explicit null on the wire.
    if isinstance(schema, list):
        return [_strict_schema(item) for item in schema]
    if not isinstance(schema, dict):
        return schema
    result = {key: _strict_schema(value) for key, value in schema.items() if key != "default"}
    if result.get("type") == "object" and "properties" in result:
        result.update(required=list(result["properties"]), additionalProperties=False)
    return result


class EndpointProfile(BaseModel):
    """Owner-reviewed evidence for one deployment. No credentials in this file."""
    model_config = ConfigDict(frozen=True, extra="forbid", strict=True, hide_input_in_errors=True)
    base_url: str
    model_id: str
    verification_reference: str = Field(min_length=1)
    advertised_context: int = Field(gt=0)
    verified_context: int = Field(gt=0)
    max_output: int = Field(gt=0)
    require_model_limits: bool = False
    total_parameters: int | None = Field(default=None, gt=0)
    trust_total_metadata: bool = False
    auth: Literal["bearer", "none"] = "bearer"
    structured_mode: Literal["json_schema", "json_object"]
    output_parameter: Literal["max_tokens", "max_completion_tokens"]
    temperature_supported: bool = True
    reasoning: bool = False
    # Reviewed upper bound for serialization and hidden template tokens.
    tokens_per_byte: int = Field(ge=1)
    framing_tokens: int = Field(gt=0)

    def estimate(self, payload):
        return self.framing_tokens + self.tokens_per_byte * len(json.dumps(payload, ensure_ascii=True).encode())


class Settings(BaseModel):
    model_config = ConfigDict(frozen=True, str_strip_whitespace=True, allow_inf_nan=False, hide_input_in_errors=True)

    model_provider: str = Field(default="ollama", min_length=1)
    model_name: str = Field(default="qwen3:4b-instruct", min_length=1)
    snapshot_analytics_answers: bool = False
    model_display_name: str | None = Field(default=None, min_length=1)
    ollama_base_url: str = Field(default="http://127.0.0.1:11434", pattern=r"^https?://[^/\s]+/?$")
    openai_base_url: str | None = None
    openai_api_key: SecretStr = Field(default=SecretStr(""), exclude=True, repr=False)
    openai_session_id: str | None = Field(default=None, pattern=r"^[A-Za-z0-9_-]{1,128}$", exclude=True, repr=False)
    openai_capability_profile: EndpointProfile | None = None
    enforce_parameter_limit: bool = True
    max_model_parameters: int = Field(default=ACADEMIC_LIMIT, gt=0)
    model_health_timeout_seconds: float = Field(default=3, gt=0)
    model_context_length: int = Field(default=MAX_CONTEXT_LENGTH, gt=0, le=REMOTE_MAX_CONTEXT)
    understanding_output_reserve: int = Field(default=1024, gt=0)
    auxiliary_output_reserve: int = Field(default=1024, gt=0)
    understanding_input_budget: int | None = Field(default=None, gt=0)
    auxiliary_input_budget: int | None = Field(default=None, gt=0)
    answer_input_budget: int | None = Field(default=None, gt=0)
    answer_output_reserve: int = Field(default=512, gt=0)
    context_safety_margin: int = Field(default=128, ge=1)
    memory_budget_tokens: int = Field(default=6144, ge=0, le=REMOTE_MAX_CONTEXT)
    session_history_turns: int = Field(default=DEFAULT_HISTORY_TURNS, ge=1, le=DEFAULT_HISTORY_TURNS)
    model_temperature: float = Field(default=0.1, ge=0, le=2)
    model_timeout_seconds: float = Field(default=120, gt=0)
    model_max_retries: int = Field(default=1, ge=0, le=3)
    neo4j_uri: str = "bolt://127.0.0.1:17687"
    neo4j_user: str = "neo4j"
    neo4j_password: SecretStr = SecretStr("")
    neo4j_database: str = Field(default="neo4j", min_length=1)
    query_timeout_seconds: float = Field(default=15, gt=0)
    max_query_results: int = Field(default=100, ge=1, le=100)
    max_hops: int = Field(default=4, ge=1, le=4)
    fuzzy_threshold: float = Field(default=90, ge=0, le=100)
    fuzzy_margin: float = Field(default=5, ge=0, le=100)

    @property
    def remote(self):
        return self.model_provider.casefold() in OPENAI_PROVIDERS

    def payload(self, messages, schema, reserve, stage):
        payload = {"model": self.model_name, "messages": messages, "stream": False,
                   self.openai_capability_profile.output_parameter: reserve}
        if self.openai_capability_profile.temperature_supported:
            payload["temperature"] = 0 if stage == "answer" else self.model_temperature
        if schema is not None:
            mode = self.openai_capability_profile.structured_mode
            payload["response_format"] = {"type": mode}
            if mode == "json_schema":
                payload["response_format"]["json_schema"] = {
                    "name": "response", "schema": _strict_schema(schema), "strict": True}
            else:
                instruction = "Return only a JSON object matching this schema: " + json.dumps(schema, ensure_ascii=False)
                payload["messages"] = [{"role": "system", "content": instruction}, *messages]
        return payload

    def estimate(self, messages, schema, reserve, stage):
        return self.openai_capability_profile.estimate(self.payload(messages, schema, reserve, stage))

    def budget(self, stage, cap=None, reserve=None):
        if cap is not None and (type(cap) is not int or cap < 1):
            raise ValueError("token_budget must be a positive integer")
        window = min(self.model_context_length, cap or self.model_context_length)
        if reserve is None:
            reserve = getattr(self, stage + "_output_reserve")
        if type(reserve) is not int or reserve < 1:
            raise ValueError("reserved_output_tokens must be a positive integer")
        limit = getattr(self, stage + "_input_budget")
        return window, reserve, min(limit or window, window - reserve - self.context_safety_margin)

    @model_validator(mode="after")
    def validate_reserves(self):
        reserves = (self.understanding_output_reserve, self.answer_output_reserve, self.auxiliary_output_reserve)
        if max(reserves) + self.context_safety_margin >= self.model_context_length:
            raise ValueError("Output reserve and safety margin must leave room for input")
        if not self.remote:
            parts = urlsplit(self.ollama_base_url)
            if (not parts.hostname or parts.username is not None or parts.port == 0
                    or "?" in self.ollama_base_url or "#" in self.ollama_base_url or "\\" in self.ollama_base_url
                    or (parts.scheme == "http" and parts.hostname not in ("localhost", "127.0.0.1", "::1"))):
                raise ValueError("Invalid Ollama origin")
            if max(self.model_context_length, self.memory_budget_tokens) > MAX_CONTEXT_LENGTH:
                raise ValueError("Unsupported local context")
            return self
        if "model_name" not in self.model_fields_set or not self.openai_base_url:
            raise ValueError("Remote provider requires explicit MODEL_NAME and OPENAI_BASE_URL")
        url = self.openai_base_url
        if not re.fullmatch(r"https?://[a-zA-Z0-9.\-:\[\]]+(?:/[a-zA-Z0-9._~-]+)*/?", url):
            raise ValueError("Invalid API root")
        parts = urlsplit(url)
        local = parts.hostname in ("localhost", "127.0.0.1", "::1")
        if (not parts.hostname or parts.port == 0 or (parts.scheme != "https" and not local)
                or any(segment in (".", "..") for segment in parts.path.split("/"))):
            raise ValueError("Invalid API origin")
        profile = self.openai_capability_profile
        if (not profile or not profile.verification_reference.strip() or profile.model_id != self.model_name
                or profile.base_url != url.rstrip("/")):
            raise ValueError("A matching verified endpoint profile is required")
        if (self.model_context_length > min(profile.verified_context, profile.advertised_context)
                or max(reserves) > profile.max_output):
            raise ValueError("Unsupported remote context or output reservation")
        key = self.openai_api_key.get_secret_value()
        if key and (key == self.model_name or key in url.split("/")):
            raise ValueError("Invalid credential placement")
        if (profile.auth == "none" and (key or not local)) or (
                profile.auth == "bearer" and not re.fullmatch(r"[!-~]+", key)):
            raise ValueError("Invalid API authentication configuration")
        return self

    @classmethod
    def load(cls, env_file: Path | None = None):
        root = Path(__file__).resolve().parents[3]
        external = os.getenv("VNBIZGRAPH_CONFIG_FILE") if env_file is None else None
        path = env_file or (Path(external) if external else root / ".env")
        if external and not path.is_file():
            raise ValueError("Configuration file not found")
        skip = env_file is None and not external and os.getenv("VNBIZGRAPH_IGNORE_DOTENV") == "1"
        file = {} if skip else _normalize(dotenv_values(path, interpolate=False))
        names = {field.upper() for field in cls.model_fields} | {"MODEL_BASE_URL", "MODEL_API_KEY"}
        process = _normalize({k: os.environ[k] for k in os.environ if k.upper() in names})
        values = {**file, **process}
        if external and not values.get("MODEL_PROVIDER"):
            raise ValueError("Explicit configuration file requires MODEL_PROVIDER")
        fields = {k: values[k.upper()] for k in cls.model_fields if k.upper() in values}
        for name in ("openai_base_url", "openai_capability_profile", "understanding_input_budget",
                     "answer_input_budget", "auxiliary_input_budget"):
            if fields.get(name) == "":
                fields.pop(name)
        profile = fields.get("openai_capability_profile")
        if profile:
            try:
                fields["openai_capability_profile"] = EndpointProfile.model_validate_json(
                    (root / profile).read_text(encoding="utf-8-sig"))
            except (ValueError, OSError):
                raise ValueError("Invalid capability profile file") from None
        return cls(**fields)
