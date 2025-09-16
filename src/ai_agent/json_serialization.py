from __future__ import annotations

import json
from typing import Any

from src.ai_agent.config import ProjectConfig

_COMPACT_SEPARATORS = (",", ":")


def serialize_json_content(
    data: Any,
    project_config: ProjectConfig,
    indent: int = 2,
) -> str:
    """Serialize data to JSON for prompts or message logs.

    Uses compact separators when `is_prompt_context_compaction_enabled` is true.
    """
    if project_config.is_prompt_context_compaction_enabled:
        return json.dumps(data, ensure_ascii=False, separators=_COMPACT_SEPARATORS)
    return json.dumps(data, ensure_ascii=False, indent=indent)
