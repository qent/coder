from __future__ import annotations

from typing import Annotated, TypedDict

from langchain_core.messages import AnyMessage

from .models import (
    AndroidDSLGraphInput,
    DSLChecklistOutput,
    DSLFiles,
    FileDescriptor,
    GraphMetrics,
    ImplementationFiles,
    ViewExtractionFiles,
)


class State(TypedDict, total=False):
    messages: Annotated[list[AnyMessage], "conversation thread"]
    input: AndroidDSLGraphInput
    app_package_name: str
    generated_files: DSLFiles
    checklist_result: DSLChecklistOutput
    implementation_generated_files: ImplementationFiles
    implementation_checklist_result: DSLChecklistOutput
    view_extraction_files: ViewExtractionFiles
    screens_ui_automator_file: FileDescriptor
    all_generated_files: DSLFiles
    metrics: GraphMetrics
    should_verify_result: bool
    should_verify_implementation: bool
    android_module_path: str | None
