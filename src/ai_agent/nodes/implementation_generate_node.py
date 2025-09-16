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
    AndroidDSLGraphInput,
    GraphMetrics,
    ImplementationFiles,
)
from src.ai_agent.nodes.types import ChatModelFactory
from src.ai_agent.state import State
from src.ai_agent.structured import make_structured_chain


def run_implementation_generate_node(
    state: State,
    project_config: ProjectConfig,
    chat_model_factory: ChatModelFactory,
) -> State:
    node_llm_config = project_config.get_node_llm("android_dsl", "implementation_generate")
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
    prompt_text = Path("prompts/implementation_generate.md").read_text(encoding="utf-8")

    graph_input: AndroidDSLGraphInput = state["input"]
    app_package_name = state["app_package_name"]
    app_package_path = app_package_name.replace(".", "/")
    trace_json = serialize_json_content(
        [item.model_dump() for item in graph_input.trace],
        project_config,
    )
    dsl_files_list = [file.model_dump() for file in state["generated_files"].files]
    dsl_files_json = serialize_json_content(dsl_files_list, project_config)
    context_text = (
        f"Scenario:\n{graph_input.scenario}\n\nTrace JSON:\n{trace_json}\n\n"
        f"Test with DSL interfaces:\n{dsl_files_json}"
    )

    rendered_prompt_text = (
        prompt_text.replace("{{ context }}", context_text)
        .replace("{{app_package_name}}", app_package_name)
        .replace("{{app_package_path}}", app_package_path)
    )
    prompt_template = ChatPromptTemplate.from_template("{prompt}\n{format_instructions}")

    chain = make_structured_chain(
        chat_model,
        prompt_template,
        ImplementationFiles,
        node_name="implementation_generate",
        model_identifier=node_llm_config.model,
    )
    logging_handler = LLMLoggingHandler("implementation_generate", node_llm_config.model)
    result: ImplementationFiles = chain.invoke(
        {"prompt": rendered_prompt_text},
        config={"callbacks": [logging_handler]},
    )

    ai_message = AIMessage(
        content=serialize_json_content(result.model_dump(), project_config)
    )

    graph_metrics: GraphMetrics = state.get("metrics", GraphMetrics())
    graph_metrics = record_node_metrics(
        node_name="implementation_generate",
        model_identifier=node_llm_config.model,
        logging_handler=logging_handler,
        project_config=project_config,
        graph_metrics=graph_metrics,
    )
    return {
        "messages": [*state.get("messages", []), ai_message],
        "input": graph_input,
        "implementation_generated_files": result,
        "metrics": graph_metrics,
    }
