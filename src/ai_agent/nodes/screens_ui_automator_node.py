from __future__ import annotations

from pathlib import Path

from langchain_core.messages import AIMessage
from langchain_core.prompts import ChatPromptTemplate

from src.ai_agent.callbacks import LLMLoggingHandler
from src.ai_agent.config import ProjectConfig
from src.ai_agent.json_serialization import serialize_json_content
from src.ai_agent.llm.factory import ChatModelParams
from src.ai_agent.metrics import record_node_metrics
from src.ai_agent.models import (
    FileDescriptor,
    GraphMetrics,
    ImplementationFiles,
    ScreensUiAutomatorRewrite,
    ViewExtractionFiles,
)
from src.ai_agent.nodes.types import ChatModelFactory
from src.ai_agent.state import State
from src.ai_agent.structured import make_structured_chain


def run_screens_ui_automator_node(
    state: State,
    project_config: ProjectConfig,
    chat_model_factory: ChatModelFactory,
) -> State:
    implementation_state: ImplementationFiles = state.get(
        "implementation_generated_files", ImplementationFiles()
    )
    screens_descriptor: FileDescriptor | None = None
    for descriptor in implementation_state.files:
        if descriptor.file_path.endswith("ScreensUiAutomator.kt"):
            screens_descriptor = descriptor
            break
    if screens_descriptor is None:
        raise RuntimeError("ScreensUiAutomator descriptor is missing from implementation files")

    view_extraction_state: ViewExtractionFiles = state.get(
        "view_extraction_files", ViewExtractionFiles()
    )

    node_llm_config = project_config.get_node_llm("android_dsl", "screens_ui_automator")
    chat_model = chat_model_factory(
        node_llm_config.model,
        base_api=node_llm_config.base_api,
        api_token=node_llm_config.api_token,
        client_params=ChatModelParams(
            timeout_s=node_llm_config.timeout_s,
            max_retries=0,
            max_tokens=node_llm_config.max_tokens,
        ),
    )

    prompt_text = Path("prompts/screens_ui_automator.md").read_text(encoding="utf-8")
    prompt_template = ChatPromptTemplate.from_template("{prompt}\n{format_instructions}")

    chain = make_structured_chain(
        chat_model,
        prompt_template,
        ScreensUiAutomatorRewrite,
        node_name="screens_ui_automator",
        model_identifier=node_llm_config.model,
    )

    screens_descriptor_json = serialize_json_content(
        screens_descriptor.model_dump(), project_config
    )
    view_file_descriptors_json = serialize_json_content(
        [descriptor.model_dump() for descriptor in view_extraction_state.files],
        project_config,
    )
    rendered_prompt_text = (
        prompt_text.replace("{{ screens_descriptor }}", screens_descriptor_json)
        .replace("{{ view_file_descriptors }}", view_file_descriptors_json)
    )

    logging_handler = LLMLoggingHandler("screens_ui_automator", node_llm_config.model)
    result: ScreensUiAutomatorRewrite = chain.invoke(
        {"prompt": rendered_prompt_text},
        config={"callbacks": [logging_handler]},
    )

    updated_file_descriptor = FileDescriptor(
        file_path=screens_descriptor.file_path,
        content=result.content,
    )
    graph_metrics: GraphMetrics = state.get("metrics", GraphMetrics())
    graph_metrics = record_node_metrics(
        node_name="screens_ui_automator",
        model_identifier=node_llm_config.model,
        logging_handler=logging_handler,
        project_config=project_config,
        graph_metrics=graph_metrics,
    )

    ai_message = AIMessage(
        content=serialize_json_content(result.model_dump(), project_config)
    )
    return {
        "messages": [*state.get("messages", []), ai_message],
        "input": state.get("input"),
        "screens_ui_automator_file": updated_file_descriptor,
        "metrics": graph_metrics,
    }
