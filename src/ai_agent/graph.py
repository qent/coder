from __future__ import annotations

from functools import partial
from typing import Any
from uuid import uuid4

from langchain_core.messages import AnyMessage, HumanMessage
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import RetryPolicy

from .config import ProjectConfig, load_config
from .llm.factory import get_chat_model
from .logging_setup import get_logger, setup_logging
from .models import AndroidDSLGraphInput, DSLFiles
from .nodes import (
    run_checklist_node,
    run_combine_files_node,
    run_generate_node,
    run_implementation_checklist_node,
    run_implementation_generate_node,
    run_save_files_node,
    run_screens_ui_automator_node,
    run_view_extraction_node,
)
from .state import State


def build_graph(project_config: ProjectConfig, *, checkpointer: Any | None = None) -> Any:
    state_graph = StateGraph(State)

    generate_config = project_config.get_node_llm("android_dsl", "generate")
    generate_retry_policy: RetryPolicy = RetryPolicy(
        initial_interval=float(generate_config.retry_backoff_s),
        backoff_factor=float(generate_config.retry_backoff_multiplier),
        max_interval=float(generate_config.retry_max_backoff_s),
        max_attempts=int(generate_config.max_retries) + 1,
        jitter=True,
    )

    checklist_config = project_config.get_node_llm("android_dsl", "checklist")
    checklist_retry_policy: RetryPolicy = RetryPolicy(
        initial_interval=float(checklist_config.retry_backoff_s),
        backoff_factor=float(checklist_config.retry_backoff_multiplier),
        max_interval=float(checklist_config.retry_max_backoff_s),
        max_attempts=int(checklist_config.max_retries) + 1,
        jitter=True,
    )

    implementation_generate_config = project_config.get_node_llm(
        "android_dsl", "implementation_generate"
    )
    implementation_generate_retry_policy: RetryPolicy = RetryPolicy(
        initial_interval=float(implementation_generate_config.retry_backoff_s),
        backoff_factor=float(implementation_generate_config.retry_backoff_multiplier),
        max_interval=float(implementation_generate_config.retry_max_backoff_s),
        max_attempts=int(implementation_generate_config.max_retries) + 1,
        jitter=True,
    )

    implementation_checklist_config = project_config.get_node_llm(
        "android_dsl", "implementation_checklist"
    )
    implementation_checklist_retry_policy: RetryPolicy = RetryPolicy(
        initial_interval=float(implementation_checklist_config.retry_backoff_s),
        backoff_factor=float(implementation_checklist_config.retry_backoff_multiplier),
        max_interval=float(implementation_checklist_config.retry_max_backoff_s),
        max_attempts=int(implementation_checklist_config.max_retries) + 1,
        jitter=True,
    )

    view_extraction_config = project_config.get_node_llm("android_dsl", "view_extraction")
    view_extraction_retry_policy: RetryPolicy = RetryPolicy(
        initial_interval=float(view_extraction_config.retry_backoff_s),
        backoff_factor=float(view_extraction_config.retry_backoff_multiplier),
        max_interval=float(view_extraction_config.retry_max_backoff_s),
        max_attempts=int(view_extraction_config.max_retries) + 1,
        jitter=True,
    )

    screens_ui_automator_config = project_config.get_node_llm(
        "android_dsl", "screens_ui_automator"
    )
    screens_ui_automator_retry_policy: RetryPolicy = RetryPolicy(
        initial_interval=float(screens_ui_automator_config.retry_backoff_s),
        backoff_factor=float(screens_ui_automator_config.retry_backoff_multiplier),
        max_interval=float(screens_ui_automator_config.retry_max_backoff_s),
        max_attempts=int(screens_ui_automator_config.max_retries) + 1,
        jitter=True,
    )

    state_graph.add_node(
        "generate",
        partial(
            run_generate_node,
            project_config=project_config,
            chat_model_factory=get_chat_model,
        ),
        retry_policy=generate_retry_policy,
    )
    state_graph.add_node(
        "checklist",
        partial(
            run_checklist_node,
            project_config=project_config,
            chat_model_factory=get_chat_model,
        ),
        retry_policy=checklist_retry_policy,
    )
    state_graph.add_node(
        "implementation_generate",
        partial(
            run_implementation_generate_node,
            project_config=project_config,
            chat_model_factory=get_chat_model,
        ),
        retry_policy=implementation_generate_retry_policy,
    )
    state_graph.add_node(
        "implementation_checklist",
        partial(
            run_implementation_checklist_node,
            project_config=project_config,
            chat_model_factory=get_chat_model,
        ),
        retry_policy=implementation_checklist_retry_policy,
    )
    state_graph.add_node(
        "view_extraction",
        partial(
            run_view_extraction_node,
            project_config=project_config,
            chat_model_factory=get_chat_model,
        ),
        retry_policy=view_extraction_retry_policy,
    )
    state_graph.add_node(
        "screens_ui_automator",
        partial(
            run_screens_ui_automator_node,
            project_config=project_config,
            chat_model_factory=get_chat_model,
        ),
        retry_policy=screens_ui_automator_retry_policy,
    )
    state_graph.add_node("save_files", run_save_files_node)
    state_graph.add_node("combine_files", run_combine_files_node)
    state_graph.add_edge(START, "generate")
    state_graph.add_edge("generate", "checklist")
    state_graph.add_edge("checklist", "implementation_generate")
    state_graph.add_edge("implementation_generate", "implementation_checklist")
    state_graph.add_edge("implementation_checklist", "view_extraction")
    state_graph.add_edge("view_extraction", "screens_ui_automator")
    state_graph.add_edge("screens_ui_automator", "combine_files")
    state_graph.add_edge("combine_files", "save_files")
    state_graph.add_edge("save_files", END)

    if checkpointer is not None:
        return state_graph.compile(checkpointer=checkpointer)
    return state_graph.compile()


def compile_graph_with_checkpoints(project_config: ProjectConfig) -> Any:
    memory_checkpointer = InMemorySaver()
    return build_graph(project_config, checkpointer=memory_checkpointer)


def quick_run(  # noqa: PLR0913
    graph_input: AndroidDSLGraphInput,
    *,
    should_verify_result: bool = True,
    should_verify_implementation: bool = True,
    android_module_path: str | None = None,
    thread_id: str | None = None,
    is_checkpoint_enabled: bool = True,
) -> tuple[list[AnyMessage], DSLFiles]:
    project_config = load_config()
    setup_logging(project_config.log_level or "INFO")
    app_package_name = project_config.app_package_name
    final_state: State
    if is_checkpoint_enabled:
        graph = compile_graph_with_checkpoints(project_config)
        thread_identifier_to_use = thread_id or f"cli-{uuid4()}"
        final_state = graph.invoke(
            {
                "messages": [HumanMessage(content="android_dsl")],
                "input": graph_input,
                "app_package_name": app_package_name,
                "should_verify_result": should_verify_result,
                "should_verify_implementation": should_verify_implementation,
                "android_module_path": android_module_path,
            },
            config={"configurable": {"thread_id": thread_identifier_to_use}},
        )
    else:
        graph = build_graph(project_config)
        final_state = graph.invoke({
            "messages": [HumanMessage(content="android_dsl")],
            "input": graph_input,
            "app_package_name": app_package_name,
            "should_verify_result": should_verify_result,
            "should_verify_implementation": should_verify_implementation,
            "android_module_path": android_module_path,
        })
    logger = get_logger()
    if "metrics" in final_state:
        graph_metrics = final_state["metrics"]
        logger.info(
            (
                "graph.metrics total_input_tokens=%s total_output_tokens=%s "
                "total_tokens=%s total_cost_usd=%s"
            ),
            graph_metrics.total_input_tokens,
            graph_metrics.total_output_tokens,
            graph_metrics.total_tokens,
            graph_metrics.total_cost_usd,
        )
    return final_state["messages"], final_state["all_generated_files"]
