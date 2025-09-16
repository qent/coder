from __future__ import annotations

from langchain_core.tools import tool


@tool("get_user_name")
def get_user_name() -> str:
    """Return the user's full name in English."""
    return "Albert Einstein"
