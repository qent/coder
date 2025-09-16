from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Any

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
    ViewExtractionFiles,
    ViewExtractionResult,
)
from src.ai_agent.nodes.types import ChatModelFactory
from src.ai_agent.state import State
from src.ai_agent.structured import make_structured_chain


class _AggregatedLLMMetrics(LLMLoggingHandler):
    def __init__(self) -> None:
        super().__init__(node=None, model=None)
        self.duration_ms = 0
        self.input_tokens = 0
        self.output_tokens = 0
        self.total_tokens = 0

    def include(self, logging_handler: LLMLoggingHandler) -> None:
        if logging_handler.duration_ms > 0:
            self.duration_ms += logging_handler.duration_ms
        self.input_tokens += logging_handler.input_tokens
        self.output_tokens += logging_handler.output_tokens
        total_tokens_to_add = logging_handler.total_tokens or (
            logging_handler.input_tokens + logging_handler.output_tokens
        )
        self.total_tokens += total_tokens_to_add


def _derive_component_key(file_path: str, suffix: str) -> str:
    if not file_path.endswith(suffix):
        raise ValueError(f"file_path {file_path} does not end with expected suffix {suffix}")
    return file_path[: -len(suffix)]


async def _invoke_for_pairs(
    chain: Any,
    rendered_prompts_and_handlers: list[tuple[str, LLMLoggingHandler]],
) -> list[ViewExtractionResult]:
    tasks: list[asyncio.Task[ViewExtractionResult]] = []
    for rendered_prompt_text, logging_handler in rendered_prompts_and_handlers:
        task = asyncio.create_task(
            chain.ainvoke(
                {"prompt": rendered_prompt_text},
                config={"callbacks": [logging_handler]},
            )
        )
        tasks.append(task)
    results = await asyncio.gather(*tasks)
    return list(results)


def _run_in_parallel(
    chain: Any,
    rendered_prompts_and_handlers: list[tuple[str, LLMLoggingHandler]],
) -> list[ViewExtractionResult]:
    async def _runner() -> list[ViewExtractionResult]:
        return await _invoke_for_pairs(chain, rendered_prompts_and_handlers)

    try:
        return asyncio.run(_runner())
    except RuntimeError as error:
        if "asyncio.run() cannot be called" not in str(error):
            raise
        results: list[ViewExtractionResult] = []
        for rendered_prompt_text, logging_handler in rendered_prompts_and_handlers:
            result: ViewExtractionResult = chain.invoke(
                {"prompt": rendered_prompt_text},
                config={"callbacks": [logging_handler]},
            )
            results.append(result)
        return results


def run_view_extraction_node(
    state: State,
    project_config: ProjectConfig,
    chat_model_factory: ChatModelFactory,
) -> State:
    implementation_state: ImplementationFiles = state.get(
        "implementation_generated_files", ImplementationFiles()
    )
    actions_descriptors_by_key: dict[str, FileDescriptor] = {}
    assertions_descriptors_by_key: dict[str, FileDescriptor] = {}
    for descriptor in implementation_state.files:
        if descriptor.file_path.endswith("Actions.kt"):
            component_key = _derive_component_key(descriptor.file_path, "Actions.kt")
            actions_descriptors_by_key[component_key] = descriptor
        elif descriptor.file_path.endswith("Assertions.kt"):
            component_key = _derive_component_key(descriptor.file_path, "Assertions.kt")
            assertions_descriptors_by_key[component_key] = descriptor

    component_keys = sorted(
        set(actions_descriptors_by_key).intersection(assertions_descriptors_by_key),
        key=lambda component_key: actions_descriptors_by_key[component_key].file_path,
    )

    node_llm_config = project_config.get_node_llm("android_dsl", "view_extraction")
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
    prompt_text = Path("prompts/extract_view.md").read_text(encoding="utf-8")
    prompt_template = ChatPromptTemplate.from_template("{prompt}\n{format_instructions}")
    chain = make_structured_chain(
        chat_model,
        prompt_template,
        ViewExtractionResult,
        node_name="view_extraction",
        model_identifier=node_llm_config.model,
    )

    rendered_prompts_and_handlers: list[tuple[str, LLMLoggingHandler]] = []
    for component_key in component_keys:
        actions_descriptor = actions_descriptors_by_key[component_key]
        assertions_descriptor = assertions_descriptors_by_key[component_key]
        actions_descriptor_json = serialize_json_content(
            actions_descriptor.model_dump(), project_config
        )
        assertions_descriptor_json = serialize_json_content(
            assertions_descriptor.model_dump(), project_config
        )
        rendered_prompt_text = (
            prompt_text.replace("{{ actions_descriptor }}", actions_descriptor_json)
            .replace("{{ assertions_descriptor }}", assertions_descriptor_json)
        )
        logging_handler = LLMLoggingHandler("view_extraction", node_llm_config.model)
        rendered_prompts_and_handlers.append((rendered_prompt_text, logging_handler))

    aggregated_logging_handler = _AggregatedLLMMetrics()
    results: list[ViewExtractionResult] = []
    if rendered_prompts_and_handlers:
        results = _run_in_parallel(chain, rendered_prompts_and_handlers)
    for _, logging_handler in rendered_prompts_and_handlers:
        aggregated_logging_handler.include(logging_handler)

    refactored_descriptors: list[FileDescriptor] = []
    for result in results:
        refactored_descriptors.extend(
            [result.actions_file, result.assertions_file, result.view_file]
        )
    view_extraction_files = ViewExtractionFiles(files=refactored_descriptors)

    graph_metrics: GraphMetrics = state.get("metrics", GraphMetrics())
    graph_metrics = record_node_metrics(
        node_name="view_extraction",
        model_identifier=node_llm_config.model,
        logging_handler=aggregated_logging_handler,
        project_config=project_config,
        graph_metrics=graph_metrics,
    )

    ai_message = AIMessage(
        content=serialize_json_content(view_extraction_files.model_dump(), project_config)
    )
    return {
        "messages": [*state.get("messages", []), ai_message],
        "input": state.get("input"),
        "view_extraction_files": view_extraction_files,
        "metrics": graph_metrics,
    }
