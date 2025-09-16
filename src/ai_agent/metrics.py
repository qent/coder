from __future__ import annotations

from .callbacks import LLMLoggingHandler
from .config import ProjectConfig
from .models import GraphMetrics, NodeMetrics


def compute_token_usage_and_cost(
    logging_handler: LLMLoggingHandler,
    project_config: ProjectConfig,
    model_identifier: str,
) -> tuple[int, int, int, float | None]:
    """Compute token usage and cost for a node invocation.

    - Calculates `input_tokens`, `output_tokens`, and `total_tokens` from the
      provided `logging_handler`. If `total_tokens` is not available, falls back
      to `input_tokens + output_tokens`.
    - Computes `cost_usd` using pricing from `project_config.get_model_cost()`
      when available. Returns `None` if pricing is not configured.

    Returns a tuple of `(input_tokens, output_tokens, total_tokens, cost_usd)`.
    """
    input_tokens = logging_handler.input_tokens
    output_tokens = logging_handler.output_tokens
    total_tokens = logging_handler.total_tokens or (input_tokens + output_tokens)

    cost_usd: float | None = None
    model_pricing = project_config.get_model_cost(model_identifier)
    if model_pricing is not None:
        cost_usd = (
            input_tokens * model_pricing.input_per_1k_usd
            + output_tokens * model_pricing.output_per_1k_usd
        ) / 1000.0

    return input_tokens, output_tokens, total_tokens, cost_usd


def record_node_metrics(
    *,
    node_name: str,
    model_identifier: str,
    logging_handler: LLMLoggingHandler,
    project_config: ProjectConfig,
    graph_metrics: GraphMetrics,
) -> GraphMetrics:
    """Create `NodeMetrics` and accumulate into `GraphMetrics`.

    - Uses `compute_token_usage_and_cost` for token and cost calculations.
    - Updates `graph_metrics.nodes[node_name]` and aggregates totals.
    - Returns updated `graph_metrics`.
    """
    (
        input_tokens,
        output_tokens,
        total_tokens,
        cost_usd,
    ) = compute_token_usage_and_cost(logging_handler, project_config, model_identifier)

    node_metrics = NodeMetrics(
        node=node_name,
        model=model_identifier,
        duration_ms=logging_handler.duration_ms,
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        total_tokens=total_tokens,
        cost_usd=cost_usd,
    )

    graph_metrics.nodes[node_name] = node_metrics
    graph_metrics.total_input_tokens += input_tokens
    graph_metrics.total_output_tokens += output_tokens
    graph_metrics.total_tokens += total_tokens
    if cost_usd is not None:
        graph_metrics.total_cost_usd = (graph_metrics.total_cost_usd or 0.0) + cost_usd

    return graph_metrics
