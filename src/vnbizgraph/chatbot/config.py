import os
from pathlib import Path

from dotenv import dotenv_values
from pydantic import BaseModel, ConfigDict, Field, SecretStr


class Settings(BaseModel):
    model_config = ConfigDict(frozen=True, str_strip_whitespace=True, allow_inf_nan=False)

    model_provider: str = Field(default="ollama", min_length=1)
    model_name: str = Field(default="qwen3:4b-instruct", min_length=1)
    model_display_name: str | None = Field(default=None, min_length=1)
    ollama_base_url: str = Field(default="http://127.0.0.1:11434", pattern=r"^https?://[^/\s]+/?$")
    openai_base_url: str | None = Field(default=None, pattern=r"^https?://[^\s]+$")
    openai_api_key: SecretStr = SecretStr("")
    openai_session_id: str | None = Field(default=None, min_length=1, max_length=128)
    model_context_length: int = Field(default=32768, gt=0)
    answer_output_reserve: int = Field(default=512, gt=0)
    context_safety_margin: int = Field(default=128, ge=1)
    memory_budget_tokens: int = Field(default=256, ge=0)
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

    @classmethod
    def load(cls, env_file: Path | None = None):
        path = env_file if env_file is not None else Path(__file__).resolve().parents[3] / ".env"
        values = {str(k).upper(): v for k, v in {**dotenv_values(path), **os.environ}.items()}
        if "OPENAI_BASE_URL" not in values and "MODEL_BASE_URL" in values:
            values["OPENAI_BASE_URL"] = values["MODEL_BASE_URL"]
        if "OPENAI_API_KEY" not in values and "MODEL_API_KEY" in values:
            values["OPENAI_API_KEY"] = values["MODEL_API_KEY"]
        return cls(**{key: values[key.upper()] for key in cls.model_fields if key.upper() in values})
