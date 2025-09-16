from typing import Any
from unittest.mock import patch

from pydantic import BaseModel

from src.ai_agent.config import ProjectConfig
from src.ai_agent.graph import build_graph
from src.ai_agent.models import (
    AndroidDSLGraphInput,
    DSLChecklistOutput,
    DSLFiles,
    FileDescriptor,
    ImplementationFiles,
    ScreensUiAutomatorRewrite,
    TraceAction,
    TraceElement,
    TraceItem,
    TraceScreen,
    ViewExtractionResult,
)


class FakeChatModel:
    def with_structured_output(self, schema: type[BaseModel]) -> Any:
        class StructuredOutputRunner:
            def __init__(self, schema_type: type[BaseModel]):
                self._schema = schema_type

            def invoke(self, _: dict[str, Any]) -> BaseModel:
                # First node returns DSLFiles (object with files list)
                if self._schema is DSLFiles:
                    return DSLFiles(
                        files=[
                            FileDescriptor(
                                file_path="src/androidTest/java/com/app/qa/dsl/Screens.kt",
                                content="package com.app.qa.dsl\ninterface Screens {}\n",
                            )
                        ]
                    )
                if self._schema is DSLChecklistOutput:
                    return DSLChecklistOutput(status="pass", problems=[], suggested_patches=[])
                if self._schema is ImplementationFiles:
                    return ImplementationFiles(
                        files=[
                            FileDescriptor(
                                file_path="src/androidTest/java/com/app/qa/implementation/login/LoginScreenUiAutomatorActions.kt",
                                content=(
                                    "package com.app.qa.implementation.login\n"
                                    "class LoginScreenUiAutomatorActions"
                                ),
                            ),
                            FileDescriptor(
                                file_path="src/androidTest/java/com/app/qa/implementation/login/LoginScreenUiAutomatorAssertions.kt",
                                content=(
                                    "package com.app.qa.implementation.login\n"
                                    "class LoginScreenUiAutomatorAssertions"
                                ),
                            ),
                            FileDescriptor(
                                file_path="src/androidTest/java/com/app/qa/implementation/ScreensUiAutomator.kt",
                                content=(
                                    "package com.app.qa.implementation\n"
                                    "class ScreensUiAutomator"
                                ),
                            ),
                        ]
                    )
                if self._schema is ViewExtractionResult:
                    return ViewExtractionResult(
                        actions_file=FileDescriptor(
                            file_path="src/androidTest/java/com/app/qa/implementation/login/LoginScreenUiAutomatorActions.kt",
                            content=(
                                "package com.app.qa.implementation.login\n"
                                "class LoginScreenUiAutomatorActionsUpdated"
                            ),
                        ),
                        assertions_file=FileDescriptor(
                            file_path="src/androidTest/java/com/app/qa/implementation/login/LoginScreenUiAutomatorAssertions.kt",
                            content=(
                                "package com.app.qa.implementation.login\n"
                                "class LoginScreenUiAutomatorAssertionsUpdated"
                            ),
                        ),
                        view_file=FileDescriptor(
                            file_path="src/androidTest/java/com/app/qa/implementation/login/LoginScreenUiAutomatorView.kt",
                            content=(
                                "package com.app.qa.implementation.login\n"
                                "class LoginScreenUiAutomatorView"
                            ),
                        ),
                    )
                if self._schema is ScreensUiAutomatorRewrite:
                    return ScreensUiAutomatorRewrite(
                        content=(
                            "package com.app.qa.implementation\n"
                            "class ScreensUiAutomatorRewritten"
                        )
                    )
                return self._schema()  # pragma: no cover

            def __call__(self, _input: Any) -> BaseModel:  # Allow RunnableLambda wrapping
                return self.invoke({})

            async def ainvoke(self, _input: dict[str, Any]) -> BaseModel:
                return self.invoke(_input)

        return StructuredOutputRunner(schema)


def test_graph_structured_outputs() -> None:
    project_config = ProjectConfig(
        project_name="x",
        python="3.11",
        providers=[],
        app_package_name="com.app",
        raw={
            "app_package_name": "com.app",
            "graph_android_dsl_node_generate_llm": {
                "base_api": None,
                "api_token": None,
                "model": "openai/x",
            },
            "graph_android_dsl_node_checklist_llm": {
                "base_api": None,
                "api_token": None,
                "model": "anthropic/x",
            },
            "graph_android_dsl_node_implementation_generate_llm": {
                "base_api": None,
                "api_token": None,
                "model": "openai/x",
            },
            "graph_android_dsl_node_implementation_checklist_llm": {
                "base_api": None,
                "api_token": None,
                "model": "anthropic/x",
            },
            "graph_android_dsl_node_view_extraction_llm": {
                "base_api": None,
                "api_token": None,
                "model": "openai/x",
            },
            "graph_android_dsl_node_screens_ui_automator_llm": {
                "base_api": None,
                "api_token": None,
                "model": "anthropic/x",
            },
        },
    )
    with patch("src.ai_agent.graph.get_chat_model", return_value=FakeChatModel()):
        graph = build_graph(project_config)
        input_state = AndroidDSLGraphInput(
            scenario="User logs in",
            trace=[
                TraceItem(
                    screen=TraceScreen(
                        name="LoginScreen",
                        description="Login screen",
                        hierarchy="LoginScreen -> Form -> submitButton",
                    ),
                    action=TraceAction(
                        element=TraceElement(
                            name="submitButton",
                            description="Submit button",
                            xpath="//button[@id='submit']",
                        ),
                        data=None,
                        type="click",
                        status="executed",
                    ),
                )
            ],
        )
        output_state = graph.invoke({
            "messages": [],
            "input": input_state,
            "app_package_name": "com.app",
            "should_verify_result": True,
            "should_verify_implementation": True,
            "android_module_path": None,
        })
        assert isinstance(output_state["generated_files"], DSLFiles)
        assert isinstance(output_state["all_generated_files"], DSLFiles)
        assert len(output_state["all_generated_files"].files) >= 4
        # When verification is enabled and passes, messages contain at least one AIMessage
        assert len(output_state.get("messages", [])) >= 1
        view_files = output_state.get("view_extraction_files")
        assert view_files is not None
        assert len(view_files.files) == 3
        screens_descriptor = output_state.get("screens_ui_automator_file")
        assert screens_descriptor is not None
        file_paths = [descriptor.file_path for descriptor in output_state["all_generated_files"].files]
        assert file_paths[0].endswith("ScreensUiAutomator.kt")
        assert file_paths[1].endswith("LoginScreenUiAutomatorActions.kt")
        assert file_paths[2].endswith("LoginScreenUiAutomatorAssertions.kt")
        assert file_paths[3].endswith("LoginScreenUiAutomatorView.kt")
        assert file_paths[-1].endswith("Screens.kt")
