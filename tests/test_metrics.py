from __future__ import annotations

import pytest

from src.ai_agent.callbacks import LLMLoggingHandler
from src.ai_agent.config import ModelSpec, ProjectConfig, ProviderConfig
from src.ai_agent.metrics import record_node_metrics
from src.ai_agent.models import GraphMetrics, NodeMetrics

# Test constants to avoid magic numbers
PROVIDER = "openai"
MODEL_NAME = "x"
MODEL_IDENTIFIER = f"{PROVIDER}/{MODEL_NAME}"

PRICED_INPUT_RATE_PER_1K = 3.0
PRICED_OUTPUT_RATE_PER_1K = 6.0
PRICED_INPUT_TOKENS = 100
PRICED_OUTPUT_TOKENS = 50
PRICED_TOTAL_TOKENS = PRICED_INPUT_TOKENS + PRICED_OUTPUT_TOKENS
PRICED_DURATION_MS = 123
PRICED_EXPECTED_COST_USD = (
    PRICED_INPUT_TOKENS * PRICED_INPUT_RATE_PER_1K
    + PRICED_OUTPUT_TOKENS * PRICED_OUTPUT_RATE_PER_1K
) / 1000.0

UNPRICED_INPUT_TOKENS = 10
UNPRICED_OUTPUT_TOKENS = 20

AGG_INPUT_RATE_PER_1K = 1.0
AGG_OUTPUT_RATE_PER_1K = 2.0
AGG_INPUT_TOKENS_1 = 100
AGG_OUTPUT_TOKENS_1 = 50
AGG_INPUT_TOKENS_2 = 10
AGG_OUTPUT_TOKENS_2 = 20
AGG_TOTAL_INPUT_TOKENS = AGG_INPUT_TOKENS_1 + AGG_INPUT_TOKENS_2
AGG_TOTAL_OUTPUT_TOKENS = AGG_OUTPUT_TOKENS_1 + AGG_OUTPUT_TOKENS_2
AGG_TOTAL_TOKENS = AGG_TOTAL_INPUT_TOKENS + AGG_TOTAL_OUTPUT_TOKENS
AGG_EXPECTED_COST_USD = (
    (AGG_INPUT_TOKENS_1 * AGG_INPUT_RATE_PER_1K + AGG_OUTPUT_TOKENS_1 * AGG_OUTPUT_RATE_PER_1K)
    + (AGG_INPUT_TOKENS_2 * AGG_INPUT_RATE_PER_1K + AGG_OUTPUT_TOKENS_2 * AGG_OUTPUT_RATE_PER_1K)
) / 1000.0


def test_record_node_metrics_priced() -> None:
    project_config = ProjectConfig(
        project_name="proj",
        python="3.11",
        providers=[
            ProviderConfig(
                name=PROVIDER,
                models=[
                    ModelSpec(
                        name=MODEL_NAME,
                        input_per_1k_usd=PRICED_INPUT_RATE_PER_1K,
                        output_per_1k_usd=PRICED_OUTPUT_RATE_PER_1K,
                    )
                ],
            )
        ],
        app_package_name="com.test.app",
        raw={"app_package_name": "com.test.app"},
    )
    graph_metrics = GraphMetrics()
    handler = LLMLoggingHandler(node="draft", model=MODEL_IDENTIFIER)
    handler.input_tokens = PRICED_INPUT_TOKENS
    handler.output_tokens = PRICED_OUTPUT_TOKENS
    handler.total_tokens = 0  # force fallback to sum
    handler.duration_ms = PRICED_DURATION_MS

    graph_metrics = record_node_metrics(
        node_name="draft",
        model_identifier=MODEL_IDENTIFIER,
        logging_handler=handler,
        project_config=project_config,
        graph_metrics=graph_metrics,
    )

    assert "draft" in graph_metrics.nodes
    node_metrics: NodeMetrics = graph_metrics.nodes["draft"]
    assert node_metrics.input_tokens == PRICED_INPUT_TOKENS
    assert node_metrics.output_tokens == PRICED_OUTPUT_TOKENS
    assert node_metrics.total_tokens == PRICED_TOTAL_TOKENS
    assert node_metrics.duration_ms == PRICED_DURATION_MS
    assert node_metrics.cost_usd == pytest.approx(PRICED_EXPECTED_COST_USD)

    assert graph_metrics.total_input_tokens == PRICED_INPUT_TOKENS
    assert graph_metrics.total_output_tokens == PRICED_OUTPUT_TOKENS
    assert graph_metrics.total_tokens == PRICED_TOTAL_TOKENS
    assert graph_metrics.total_cost_usd == pytest.approx(PRICED_EXPECTED_COST_USD)


def test_record_node_metrics_unpriced() -> None:
    project_config = ProjectConfig(
        project_name="proj",
        python="3.11",
        providers=[],
        app_package_name="com.test.app",
        raw={"app_package_name": "com.test.app"},
    )
    graph_metrics = GraphMetrics()
    handler = LLMLoggingHandler(node="draft", model=MODEL_IDENTIFIER)
    handler.input_tokens = UNPRICED_INPUT_TOKENS
    handler.output_tokens = UNPRICED_OUTPUT_TOKENS
    handler.total_tokens = 0
    handler.duration_ms = 10

    graph_metrics = record_node_metrics(
        node_name="draft",
        model_identifier=MODEL_IDENTIFIER,
        logging_handler=handler,
        project_config=project_config,
        graph_metrics=graph_metrics,
    )

    node_metrics = graph_metrics.nodes["draft"]
    assert node_metrics.cost_usd is None
    assert graph_metrics.total_cost_usd is None


def test_record_node_metrics_aggregate_multiple() -> None:
    project_config = ProjectConfig(
        project_name="proj",
        python="3.11",
        providers=[
            ProviderConfig(
                name=PROVIDER,
                models=[
                    ModelSpec(
                        name=MODEL_NAME,
                        input_per_1k_usd=AGG_INPUT_RATE_PER_1K,
                        output_per_1k_usd=AGG_OUTPUT_RATE_PER_1K,
                    )
                ],
            )
        ],
        app_package_name="com.test.app",
        raw={"app_package_name": "com.test.app"},
    )
    graph_metrics = GraphMetrics()

    h1 = LLMLoggingHandler(node="draft", model=MODEL_IDENTIFIER)
    h1.input_tokens = AGG_INPUT_TOKENS_1
    h1.output_tokens = AGG_OUTPUT_TOKENS_1
    h1.total_tokens = 0
    h1.duration_ms = 11
    graph_metrics = record_node_metrics(
        node_name="draft",
        model_identifier=MODEL_IDENTIFIER,
        logging_handler=h1,
        project_config=project_config,
        graph_metrics=graph_metrics,
    )

    h2 = LLMLoggingHandler(node="refine", model=MODEL_IDENTIFIER)
    h2.input_tokens = AGG_INPUT_TOKENS_2
    h2.output_tokens = AGG_OUTPUT_TOKENS_2
    h2.total_tokens = 0
    h2.duration_ms = 22
    graph_metrics = record_node_metrics(
        node_name="refine",
        model_identifier=MODEL_IDENTIFIER,
        logging_handler=h2,
        project_config=project_config,
        graph_metrics=graph_metrics,
    )

    assert graph_metrics.total_input_tokens == AGG_TOTAL_INPUT_TOKENS
    assert graph_metrics.total_output_tokens == AGG_TOTAL_OUTPUT_TOKENS
    assert graph_metrics.total_tokens == AGG_TOTAL_TOKENS
    assert graph_metrics.total_cost_usd == pytest.approx(AGG_EXPECTED_COST_USD)
