from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from pydantic import BaseModel

from src.ai_agent.state import State


def run_save_files_node(state: State) -> State:
    android_module_root = state.get("android_module_path")
    if not android_module_root:
        return state

    if state.get("should_verify_result", True) and "checklist_result" in state:
        if state["checklist_result"].status != "pass":
            return state

    if (
        state.get("should_verify_implementation", True)
        and "implementation_checklist_result" in state
    ):
        if state["implementation_checklist_result"].status != "pass":
            return state

    def write_all_files(file_descriptors: list[dict[str, Any]] | list[Any]) -> None:
        for descriptor in file_descriptors:
            if isinstance(descriptor, BaseModel):
                data = descriptor.model_dump()
            else:
                data = descriptor
            file_path = data["file_path"]
            content_text = data["content"]
            absolute_path = Path(os.path.join(android_module_root, file_path))
            absolute_path.parent.mkdir(parents=True, exist_ok=True)
            current_content = None
            if absolute_path.exists():
                try:
                    current_content = absolute_path.read_text(encoding="utf-8")
                except Exception:
                    current_content = None
            if current_content == content_text:
                continue
            absolute_path.write_text(content_text, encoding="utf-8")

    if "all_generated_files" in state:
        write_all_files(state["all_generated_files"].files)
    return state
