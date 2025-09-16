from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class TraceScreen(BaseModel):
    """Describes the screen captured for a trace step."""

    name: str = Field(..., description="Identifier for the screen, e.g., LoginScreen")
    description: str = Field(..., description="Human description of the screen")
    hierarchy: str = Field(
        ...,
        description=(
            "Dumped UI hierarchy or logical hierarchy describing the screen structure"
        ),
    )
    image: str | None = Field(
        default=None, description="Optional reference to a screenshot for the screen"
    )


class TraceElement(BaseModel):
    """Describes the UI element targeted by the action or assertion."""

    name: str = Field(..., description="Logical name for the element in the trace")
    description: str = Field(..., description="Human description of the element")
    xpath: str = Field(..., description="XPath to the UI element in the hierarchy dump")


class TraceAction(BaseModel):
    """Represents an action or assertion captured in the trace."""

    element: TraceElement = Field(..., description="Element referenced by the step")
    data: Any | None = Field(
        default=None, description="Optional payload for the action, such as input text"
    )
    type: str = Field(..., description="Action type, for example click, text_input, assert")
    status: str = Field(..., description="Execution status reported by the explorer")


class TraceError(BaseModel):
    """Optional error details for a trace step when execution failed."""

    message: str | None = Field(
        default=None, description="High-level error message if the step failed"
    )
    details: dict[str, Any] | None = Field(
        default=None, description="Additional metadata about the error if available"
    )

    model_config = ConfigDict(extra="allow")


class TraceItem(BaseModel):
    """Represents a single step in the explorer trace."""

    screen: TraceScreen = Field(..., description="Screen snapshot associated with the step")
    action: TraceAction = Field(..., description="Action or assertion executed on the step")
    error: TraceError | str | None = Field(
        default=None,
        description="Optional error information; null when the step executed successfully",
    )


class AndroidDSLGraphInput(BaseModel):
    """Input model for the Android DSL generator graph."""

    scenario: str = Field(
        ...,
        description="Test case scenario described step-by-step in natural language",
    )
    trace: list[TraceItem] = Field(
        default_factory=list,
        description=(
            "List of trace items provided by the explorer, including screen snapshots, "
            "actions, and optional errors"
        ),
    )
    # Verification and saving behavior are configured at runner level
    # (see quick_run arguments) and are no longer part of this input model.


class FileDescriptor(BaseModel):
    """Descriptor for a generated file (DSL interface or implementation).

    Unified model used across interface generation and implementation generation
    to avoid duplication and keep a single, consistent shape.
    """

    file_path: str = Field(
        ..., description="Relative path within the Android module (module root as base)"
    )
    content: str = Field(..., description="Kotlin source content")


class DSLFiles(BaseModel):
    """Files returned by the generator node.

    Note: Use an object wrapper instead of a root list to ensure compatibility
    with providers that require JSON Schema with a top-level object for
    structured outputs (e.g., Anthropic tools/response_format).
    """

    files: list[FileDescriptor] = Field(
        default_factory=list,
        description="List of generated file descriptors",
    )


class ImplementationFiles(BaseModel):
    files: list[FileDescriptor] = Field(
        default_factory=list, description="List of generated implementation file descriptors"
    )


class ViewExtractionResult(BaseModel):
    actions_file: FileDescriptor = Field(
        ..., description="Refactored actions implementation descriptor"
    )
    assertions_file: FileDescriptor = Field(
        ..., description="Refactored assertions implementation descriptor"
    )
    view_file: FileDescriptor = Field(..., description="Newly generated view descriptor")


class ViewExtractionFiles(BaseModel):
    files: list[FileDescriptor] = Field(
        default_factory=list,
        description="Collection of refactored implementation descriptors including views",
    )


class ScreensUiAutomatorRewrite(BaseModel):
    content: str = Field(
        ..., description="Updated Kotlin source code for ScreensUiAutomator without file path"
    )


class SuggestedPatch(BaseModel):
    file_path: str = Field(...)
    before: str = Field(...)
    after: str = Field(...)


class DSLChecklistOutput(BaseModel):
    status: Literal["pass", "fail"] = Field(...)
    problems: list[str] = Field(default_factory=list)
    suggested_patches: list[SuggestedPatch] = Field(default_factory=list)


class NodeMetrics(BaseModel):
    node: str = Field(...)
    model: str = Field(...)
    duration_ms: int = Field(..., ge=-1)
    input_tokens: int = Field(0, ge=0)
    output_tokens: int = Field(0, ge=0)
    total_tokens: int = Field(0, ge=0)
    cost_usd: float | None = Field(default=None, ge=0)


class GraphMetrics(BaseModel):
    nodes: dict[str, NodeMetrics] = Field(default_factory=dict)
    total_input_tokens: int = Field(0, ge=0)
    total_output_tokens: int = Field(0, ge=0)
    total_tokens: int = Field(0, ge=0)
    total_cost_usd: float | None = Field(default=None, ge=0)
