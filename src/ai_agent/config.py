from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field, ValidationError

from .logging_setup import get_logger

logger = get_logger()


class NodeLLMConfig(BaseModel):
    base_api: str | None = Field(default=None)
    api_token: str | None = Field(default=None)
    model: str
    # Retry/timeout policy
    timeout_s: float | None = Field(default=None, description="Per-call timeout in seconds")
    max_tokens: int = Field(
        default=8000, ge=1, description="Maximum output tokens for the chat model"
    )
    max_retries: int = Field(default=0, ge=0, description="Retries for node invocation")
    retry_backoff_s: float = Field(default=1.0, gt=0, description="Initial backoff seconds")
    retry_backoff_multiplier: float = Field(
        default=2.0, gt=1.0, description="Exponential backoff multiplier"
    )
    retry_max_backoff_s: float = Field(default=30.0, gt=0, description="Max backoff seconds")

    @staticmethod
    def _resolve_environment_placeholder(value: str | None) -> str | None:
        if not value or not isinstance(value, str):
            return value
        if value.startswith("env:"):
            return os.getenv(value.split(":", 1)[1])
        return value

    @classmethod
    def from_raw(cls, raw: dict[str, Any]) -> NodeLLMConfig:
        return cls(
            base_api=cls._resolve_environment_placeholder(raw.get("base_api")),
            api_token=cls._resolve_environment_placeholder(raw.get("api_token")),
            model=raw["model"],
            timeout_s=raw.get("timeout_s"),
            max_tokens=int(raw.get("max_tokens", 8000) or 8000),
            max_retries=raw.get("max_retries", 0) or 0,
            retry_backoff_s=float(raw.get("retry_backoff_s", 1.0)),
            retry_backoff_multiplier=float(raw.get("retry_backoff_multiplier", 2.0)),
            retry_max_backoff_s=float(raw.get("retry_max_backoff_s", 30.0)),
        )


class ModelSpec(BaseModel):
    name: str
    input_per_1k_usd: float = Field(0.0, ge=0)
    output_per_1k_usd: float = Field(0.0, ge=0)


class ProviderConfig(BaseModel):
    name: str
    models: list[ModelSpec] = Field(default_factory=list)


class ProjectConfig(BaseModel):
    project_name: str
    python: str
    providers: list[ProviderConfig] = Field(default_factory=list)
    raw: dict[str, Any] = Field(default_factory=dict)
    log_level: str | None = Field(
        default=None, description="Logger level: DEBUG/INFO/WARNING/ERROR"
    )
    is_prompt_context_compaction_enabled: bool = Field(
        default=False,
        description="Enable compact JSON formatting for prompts and AI messages",
    )
    app_package_name: str = Field(
        min_length=1,
        description="Root Android application package name used for generated code",
    )

    def get_model_cost(self, model_id: str) -> ModelSpec | None:
        """Return ModelSpec with pricing for the given model id.

        Supports either `provider/model` or bare `model` names. If a provider
        prefix is present, it is used to narrow the search.
        """
        raw_model_identifier = model_id.strip()
        provider_name: str | None = None
        short_model_name = raw_model_identifier
        if "/" in raw_model_identifier:
            maybe_provider_name, _, remaining_model_name = raw_model_identifier.partition("/")
            if maybe_provider_name and remaining_model_name:
                provider_name, short_model_name = (
                    maybe_provider_name.strip().lower(),
                    remaining_model_name.strip(),
                )
        # Prefer provider-specific match
        for provider_config in self.providers:
            if provider_name is not None and provider_config.name.lower() != provider_name:
                continue
            for model_spec in provider_config.models:
                if model_spec.name == short_model_name:
                    return model_spec
        # Fallback: search by full id equality pattern "provider/name"
        for provider_config in self.providers:
            full_identifier = f"{provider_config.name}/{short_model_name}"
            for model_spec in provider_config.models:
                if raw_model_identifier in {full_identifier, model_spec.name}:
                    return model_spec
        return None

    def get_node_llm(self, graph_name: str, node_name: str) -> NodeLLMConfig:
        config_key = f"graph_{graph_name}_node_{node_name}_llm"
        if config_key not in self.raw:
            raise KeyError(f"Missing LLM config for {config_key}")
        return NodeLLMConfig.from_raw(self.raw[config_key])


def load_config(path: str | Path = "config.json") -> ProjectConfig:
    json_data = json.loads(Path(path).read_text(encoding="utf-8"))
    try:
        project_config = ProjectConfig(**{**json_data, "raw": json_data})
    except ValidationError as validation_error:
        logger.exception("invalid_config_json")
        raise RuntimeError(f"Invalid config.json: {validation_error}") from validation_error
    return project_config
