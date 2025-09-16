from __future__ import annotations

from typing import Protocol

from langchain_core.language_models.chat_models import BaseChatModel

from src.ai_agent.llm.factory import ChatModelParams


class ChatModelFactory(Protocol):
    def __call__(
        self,
        model_id: str,
        *,
        base_api: str | None,
        api_token: str | None,
        client_params: ChatModelParams | None = None,
    ) -> BaseChatModel: ...
