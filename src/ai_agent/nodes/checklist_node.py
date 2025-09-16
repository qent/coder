from __future__ import annotations

from pathlib import Path

from langchain_core.messages import AIMessage
from langchain_core.prompts import ChatPromptTemplate

from src.ai_agent.callbacks import LLMLoggingHandler
from src.ai_agent.config import ProjectConfig
from src.ai_agent.json_serialization import serialize_json_content
from src.ai_agent.llm.factory import ChatModelParams
from src.ai_agent.metrics import record_node_metrics
from src.ai_agent.models import DSLChecklistOutput, GraphMetrics
from src.ai_agent.nodes.types import ChatModelFactory
from src.ai_agent.state import State
from src.ai_agent.structured import make_structured_chain


def run_checklist_node(
    state: State,
    project_config: ProjectConfig,
    chat_model_factory: ChatModelFactory,
) -> State:
    if not state.get("should_verify_result", True):
        return state

    node_llm_config = project_config.get_node_llm("android_dsl", "checklist")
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
    prompt_text = Path("prompts/dsl_checklist.md").read_text(encoding="utf-8")
    files_list = [file.model_dump() for file in state["generated_files"].files]
    app_package_name = state["app_package_name"]
    app_package_path = app_package_name.replace(".", "/")
    context_text = serialize_json_content(files_list, project_config)

    rendered_prompt_text = (
        prompt_text.replace("{{ context }}", context_text)
        .replace("{{app_package_name}}", app_package_name)
        .replace("{{app_package_path}}", app_package_path)
    )
    prompt_template = ChatPromptTemplate.from_template("{prompt}\n{format_instructions}")

    chain = make_structured_chain(
        chat_model,
        prompt_template,
        DSLChecklistOutput,
        node_name="checklist",
        model_identifier=node_llm_config.model,
    )

    logging_handler = LLMLoggingHandler("checklist", node_llm_config.model)
    result: DSLChecklistOutput = chain.invoke(
        {"prompt": rendered_prompt_text},
        config={"callbacks": [logging_handler]},
    )

    ai_message = AIMessage(
        content=serialize_json_content(result.model_dump(), project_config)
    )
    if result.status == "fail":
        _messages = [*state.get("messages", []), ai_message]
        problems_text = "\n".join(result.problems or [])
        error_message = (
            f"DSL verification failed:\n{problems_text}"
            if problems_text
            else "DSL verification failed"
        )
        raise RuntimeError(error_message)

    graph_metrics: GraphMetrics = state.get("metrics", GraphMetrics())
    graph_metrics = record_node_metrics(
        node_name="checklist",
        model_identifier=node_llm_config.model,
        logging_handler=logging_handler,
        project_config=project_config,
        graph_metrics=graph_metrics,
    )
    return {
        "messages": [*state.get("messages", []), ai_message],
        "input": state["input"],
        "checklist_result": result,
        "metrics": graph_metrics,
    }
