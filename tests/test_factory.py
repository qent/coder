from langchain_core.language_models.chat_models import BaseChatModel

from src.ai_agent.llm.factory import get_chat_model


def test_openai_selection() -> None:
    chat_model_instance = get_chat_model("openai/gpt-5.1", base_api=None, api_token="t")
    assert isinstance(chat_model_instance, BaseChatModel)


def test_anthropic_selection() -> None:
    chat_model_instance = get_chat_model(
        "anthropic/claude-3-5-haiku-latest", base_api=None, api_token="t"
    )
    assert isinstance(chat_model_instance, BaseChatModel)
