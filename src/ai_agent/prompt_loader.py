from __future__ import annotations

from pathlib import Path

from langchain_core.prompts import ChatPromptTemplate


def load_prompt_markdown(path: str) -> ChatPromptTemplate:
    text_content = Path(path).read_text(encoding="utf-8")
    # Use Jinja2 to avoid escaping braces in rich markdown prompts
    return ChatPromptTemplate.from_template(text_content, template_format="jinja2")
