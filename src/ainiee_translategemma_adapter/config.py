from __future__ import annotations

import json

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    upstream_base_url: str = Field(default="http://127.0.0.1:8000/v1")
    upstream_model: str = Field(default="Infomaniak-AI/vllm-translategemma-4b-it")
    request_timeout_seconds: float = Field(default=120)
    language_map_json: str = Field(default="{}")

    @property
    def upstream_chat_completions_url(self) -> str:
        return f"{self.upstream_base_url.rstrip('/')}/chat/completions"

    @property
    def upstream_models_url(self) -> str:
        return f"{self.upstream_base_url.rstrip('/')}/models"

    @property
    def language_map(self) -> dict[str, str]:
        try:
            parsed = json.loads(self.language_map_json or "{}")
        except json.JSONDecodeError as exc:
            raise ValueError("LANGUAGE_MAP_JSON must be a JSON object") from exc

        if not isinstance(parsed, dict) or not all(
            isinstance(key, str) and isinstance(value, str)
            for key, value in parsed.items()
        ):
            raise ValueError("LANGUAGE_MAP_JSON must be a JSON object with string keys and values")

        return parsed
