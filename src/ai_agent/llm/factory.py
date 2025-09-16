from __future__ import annotations

from dataclasses import dataclass

from langchain_anthropic import ChatAnthropic
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_openai import ChatOpenAI


DEFAULT_CHAT_MODEL_TIMEOUT_S = 120.0


@dataclass(frozen=True)
class ChatModelParams:
    timeout_s: float | None = DEFAULT_CHAT_MODEL_TIMEOUT_S
    max_retries: int | None = None
    max_tokens: int | None = None


def _resolve_timeout_seconds(params: ChatModelParams) -> float:
    return (
        float(params.timeout_s)
        if params.timeout_s is not None
        else DEFAULT_CHAT_MODEL_TIMEOUT_S
    )


def _initialize_openai_chat_model(
    model_name: str,
    *,
    base_api: str | None,
    api_token: str | None,
    params: ChatModelParams,
) -> BaseChatModel:
    # Use explicit constructor fields instead of passing a kwargs dict or env vars
    timeout_seconds = _resolve_timeout_seconds(params)
    return ChatOpenAI(
        model=model_name,
        api_key=api_token,
        base_url=base_api,
        temperature=0.0,
        timeout=timeout_seconds,
        max_retries=int(params.max_retries) if params.max_retries is not None else 0,
        max_tokens=int(params.max_tokens) if params.max_tokens is not None else 8000,
    )


def _initialize_anthropic_chat_model(
    model_name: str,
    *,
    base_api: str | None,
    api_token: str | None,
    params: ChatModelParams,
) -> BaseChatModel:
    # Use explicit constructor fields instead of passing a kwargs dict or env vars
    timeout_seconds = _resolve_timeout_seconds(params)
    return ChatAnthropic(
        model=model_name,
        api_key=api_token,
        base_url=base_api,
        temperature=0.0,
        timeout=timeout_seconds,
        max_retries=int(params.max_retries) if params.max_retries is not None else 0,
        max_tokens=int(params.max_tokens) if params.max_tokens is not None else 8000,
    )


def get_chat_model(
    model_id: str,
    *,
    base_api: str | None,
    api_token: str | None,
    client_params: ChatModelParams | None = None,
) -> BaseChatModel:
    """Return a BaseChatModel for OpenAI or Anthropic.

    Accepts `model_id` with or without a provider prefix (e.g.,
    `openai/gpt-4o` or `gpt-4o`; `anthropic/claude-3-5-haiku-latest` or
    `claude-3-5-haiku-latest`). The provider is inferred and the provider
    prefix is stripped before constructing the concrete client.
    """

    raw_model_identifier = model_id.strip()
    lowercased_identifier = raw_model_identifier.lower()

    # Prefer explicit provider prefix if present: "provider/model"
    provider: str | None = None
    model_name = raw_model_identifier
    if "/" in raw_model_identifier:
        maybe_provider_prefix, _, remaining = raw_model_identifier.partition("/")
        maybe_provider_lower = maybe_provider_prefix.lower().strip()
        if maybe_provider_lower in {"openai", "anthropic"} and remaining:
            provider = maybe_provider_lower
            model_name = remaining.strip()

    # Fallback: infer by substring if no explicit provider prefix
    if provider is None:
        if "openai" in lowercased_identifier:
            provider = "openai"
        elif "anthropic" in lowercased_identifier:
            provider = "anthropic"

    params = client_params or ChatModelParams()

    if provider == "openai":
        return _initialize_openai_chat_model(
            model_name,
            base_api=base_api,
            api_token=api_token,
            params=params,
        )

    if provider == "anthropic":
        return _initialize_anthropic_chat_model(
            model_name,
            base_api=base_api,
            api_token=api_token,
            params=params,
        )

    raise ValueError("Unknown provider: model_id must include 'openai' or 'anthropic'")
