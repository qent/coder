from __future__ import annotations

from typing import Any

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.output_parsers import PydanticOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import Runnable
from pydantic import BaseModel

from .logging_setup import get_logger

logger = get_logger()


def make_structured_chain(
    chat_model: BaseChatModel,
    prompt_template: ChatPromptTemplate,
    schema_class: type[BaseModel],
    *,
    node_name: str | None = None,
    model_identifier: str | None = None,
) -> Runnable[Any, Any]:
    """Return a chain that always produces `schema`-typed output.

    - Prefer native structured outputs via `with_structured_output`.
    - Always inject `{format_instructions}` to satisfy prompt placeholders.
    - Fall back to `PydanticOutputParser` when necessary.
    """
    pydantic_output_parser: PydanticOutputParser[Any] = PydanticOutputParser(
        pydantic_object=schema_class
    )
    prompt_with_format_instructions = prompt_template.partial(
        format_instructions=pydantic_output_parser.get_format_instructions()
    )
    try:
        structured_output_chain = chat_model.with_structured_output(schema_class)
        return prompt_with_format_instructions | structured_output_chain
    except (AttributeError, TypeError, NotImplementedError) as error:
        # Expected capability mismatch: log warning and fall back
        logger.warning(
            "structured_output_unsupported node=%s model=%s detail=%s",
            node_name or "unknown",
            model_identifier or "unknown",
            f"{type(error).__name__}: {error}",
        )
        model_or_parser_chain = chat_model | pydantic_output_parser
        return prompt_with_format_instructions | model_or_parser_chain
    except Exception:
        # Do not swallow unexpected exceptions
        logger.exception(
            "failed_to_prepare_structured_chain node=%s model=%s",
            node_name or "unknown",
            model_identifier or "unknown",
        )
        raise
