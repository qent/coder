## Developer Guide: Agents, Structure, and Standards

This template provides a production-ready baseline for AI agents using LangGraph and LangChain with strong typing, structured outputs, deterministic defaults, and testability.

### Architecture

- Graph: `src/ai_agent/graph.py` defines a `StateGraph` with typed `State` fields. Each node writes a typed Pydantic model to the state and appends the raw JSON response to `messages` for traceability. The helper `compile_graph_with_checkpoints()` attaches an in-memory checkpointer.
- LLM factory: `src/ai_agent/llm/factory.py` picks a `BaseChatModel` based on `model_id` substring (`openai` / `anthropic`). Determinism: `temperature=0` by default.
- Structured outputs: `src/ai_agent/structured.py` builds chains that always return JSON conforming to node-specific Pydantic schemas. Prompts must include `{format_instructions}`.
- Configuration: `config.json` is the single source of truth. Node LLM config blocks follow `graph_{graph}_node_{node}_llm` and support `env:*` placeholders for secrets and endpoints.

### Coding Standards

- Pydantic v2 models for config, state, and outputs.
- Strong typing: `mypy --strict` passes.
- Linting/formatting: Ruff (`make fmt`, `make lint`).
- Keep node functions small, deterministic, and idempotent.
- All LLM calls go through `BaseChatModel` and `make_structured_chain()`.

### Node Contract (Strict)

- Each node has a dedicated Pydantic schema in `models.py` and a prompt in `prompts/`.
- Node function reads only required keys from `State`, calls `make_structured_chain()`, and writes the parsed schema instance to a typed field under the node name.
- Append an `AIMessage` to `messages` containing JSON only, using `serialize_json_content(..., project_config)` to honor the prompt compaction flag.
- Aggregate `NodeMetrics` and update `GraphMetrics` totals (tokens, cost, duration).
- Configure the node LLM under `graph_<graph>_node_<node>_llm` in `config.json`.
- Add edges in `build_graph()` and cover with tests (fake LLM, no network).

### State & Messages Invariants

- `State` is a `TypedDict(total=False)` to allow additive evolution without breaking backward compatibility.
- `messages` is an append‑only trace of raw JSON LLM outputs; do not include free‑text outside JSON.
- When passing prior node outputs to a later node, embed the exact JSON produced by `serialize_json_content` into `context` as a separate block (e.g., `DRAFT:\n<json>`).

### Naming Standards (Strict)

- No abbreviations: do not shorten words in identifiers (variables, functions, classes, fields). Prefer complete, descriptive words that convey purpose.
- No single-letter names: avoid `i`, `j`, `x`, etc., even for counters. Use `index`, `row_index`, `token_count`, etc.
- Units in names: when a value has units, encode them explicitly in the identifier (e.g., `duration_ms`, `timeout_s`, `cost_usd`).
- Booleans: start with `is_`, `has_`, `should_`, or `enable_` to reflect intent (e.g., `is_enabled`, `should_retry`).
- Consistent domain terms: use the same term across the codebase (e.g., `chat_model`, `prompt_template`, `schema_class`, `model_identifier`).
- Logging keys: use full words, include units (e.g., `duration_ms`, `input_tokens`, `output_tokens`, `total_tokens`).
- Pydantic models: fields must be descriptive and unit-annotated when applicable (e.g., `duration_ms`, `total_cost_usd`).
Allowed abbreviations (exceptions) listed below supersede the general rule.

### Allowed Abbreviations (Exceptions)

- BASE_API, API_TOKEN: standard environment variable names for endpoints and tokens.
- Time units: use `s` for seconds and `ms` for milliseconds in identifiers and log keys (e.g., `timeout_s`, `duration_ms`).
- LLM/llm: use the abbreviation for Large Language Model terms across code and docs (e.g., `LLMLoggingHandler`, `get_node_llm`).
- Currency: use `usd` suffix to denote United States dollars (e.g., `cost_usd`, `total_cost_usd`).
- Large counts: use `1k` for thousands and `1m` for millions in field/key names where applicable (e.g., `input_per_1k_usd`).

### Configuration Management

- `ProjectConfig` loads `config.json`, resolves `env:*` placeholders, and exposes `get_node_llm(graph,node)`.
- Do not add hidden env switches; only documented `env:*` placeholders.
- Add new node configs as:

```json
"graph_<graph>_node_<node>_llm": {
  "base_api": "env:BASE_API",
  "api_token": "env:API_TOKEN",
"model": "openai/gpt-5.1",
  "timeout_s": 120,
  "max_retries": 2,
  "retry_backoff_s": 1.0,
  "retry_backoff_multiplier": 2.0,
  "retry_max_backoff_s": 30.0
}
```

### Prompts

- Location: `prompts/*.md`. Each must include `{format_instructions}` and avoid any free-text outside JSON.
- Keep prompts short, focused on schema-aligned outputs.
- Maintain `prompts` alongside schema changes; update both when modifying a node.
- Naming pattern (strict): `prompts/<graph>__<node>.md` (e.g., `prompts/main__draft.md`).
- Always contain a “JSON only” directive; responses must contain no prose outside JSON.

### Structured Output Rules

- Each LLM node defines a dedicated Pydantic schema in `models.py`.
- Use `make_structured_chain(chat_model, prompt_template, Schema)`.
- On parsing failure (if you customize), you may retry once with stronger schema hints.

### Tools & ReAct Agent

- Overview: Nodes may opt into tool use via a ReAct-style agent. Tools are defined with `@tool` from `langchain_core.tools` and passed to a prebuilt executor created by `langgraph.prebuilt.chat_agent_executor.create_react_agent`.
- First node example: The `draft` node uses a tool `get_user_name` that returns the user’s name “Albert Einstein”. The node constructs a ReAct agent with:
  - `prompt`: system prompt text (rendered from `prompts/main__draft.md`)
  - `response_format`: a Pydantic schema (e.g., `DraftOutput`) to enforce structured output
  - `tools`: a list of tools available to the agent
- Contract: The node still appends a JSON-only `AIMessage` to `messages`, writes the parsed schema to the typed state field, and aggregates `NodeMetrics` into `GraphMetrics`.
- Logging: The `LLMLoggingHandler` is attached via `config={"callbacks": [...]}` to capture `duration_ms` and token counts.

Example tool with arguments (Pydantic-typed):

```python
from pydantic import BaseModel, Field
from langchain_core.tools import tool

class MultiplyInputSchema(BaseModel):
    """Multiply two numbers"""
    a: int = Field(description="First operand")
    b: int = Field(description="Second operand")

@tool("multiply_tool", args_schema=MultiplyInputSchema)
def multiply(a: int, b: int) -> int:
    return a * b
```

Minimal tool returning a string (used by the first node):

```python
from langchain_core.tools import tool

@tool("get_user_name")
def get_user_name() -> str:
    """Return the user's full name in English."""
    return "Albert Einstein"
```

Agent construction in a node function (abridged):

```python
from langgraph.prebuilt.chat_agent_executor import create_react_agent
from langchain_core.output_parsers import PydanticOutputParser
from langchain_core.messages import SystemMessage

# Build system prompt text with format instructions
prompt_template = load_prompt_markdown("prompts/main__draft.md")
parser = PydanticOutputParser(pydantic_object=DraftOutput)
system_prompt_text = prompt_template.format(
    context=state.get("context", ""),
    format_instructions=parser.get_format_instructions(),
).to_string()

system_message = SystemMessage(content=system_prompt_text)

agent = create_react_agent(
    chat_model,
    tools=[get_user_name, multiply],
    prompt=system_message,
    response_format=DraftOutput,
)

agent_state = agent.invoke(
    {"messages": state.get("messages", [])},
    config={"callbacks": [logging_handler]},
)
# Extract final AIMessage and parse into DraftOutput
```

### Retry & Timeout Semantics

- Disable internal client retries (`max_retries=0`) and control retries with LangGraph `RetryPolicy` per node.
- Semantics: `max_attempts = max_retries + 1`; `retry_backoff_s`, `retry_backoff_multiplier`, `retry_max_backoff_s` govern exponential backoff with jitter.
- Apply `timeout_s` to the underlying LLM client call.

### Model Cost Mapping

- Prefer explicit `provider/model` in node config to avoid ambiguity.
- `providers[].models[].name` stores the short model name; cost is resolved by provider+name or by full identifier.
- Require pricing for every model referenced by nodes. When absent, log and set `cost_usd=None` (do not guess).

### Testing

- Never call external APIs in tests.
- Unit tests cover:
  - Env resolution in config
  - Provider selection in factory
  - Graph execution with fake LLMs returning schema instances
- Additional tests for new nodes:
  - Fallback path when `with_structured_output` is unavailable (uses `PydanticOutputParser`).
  - Metrics aggregation (`duration_ms`, token counts, `total_cost_usd` when pricing exists).
  - `ProjectConfig.get_model_cost()` lookups with and without provider prefixes.

### Determinism & Idempotency

- Defaults: `temperature=0` in the factory for reproducible outputs.
- Idempotent runs: ensure repeated inputs yield identical results and only change files if content differs.
- No randomness or time‑dependent data in prompts or node logic.
- If nodes write files in the future, write only on content change.

### Checkpointing & Threads

- When a checkpointer is attached, LangGraph requires one of `thread_id`, `checkpoint_ns`, or `checkpoint_id` in the `config={"configurable": ...}` passed to `invoke/stream`.
- The CLI runner (`quick_run`) auto-generates a unique `thread_id` per invocation. You can override with `--thread-id <value>` or disable checkpointing with `--no-checkpoint`.
- If you build/execute the graph programmatically, pass `thread_id` explicitly:

```python
from src.ai_agent.config import load_config
from src.ai_agent.graph import compile_graph_with_checkpoints

cfg = load_config()
graph = compile_graph_with_checkpoints(cfg)
state = graph.invoke(
    {"messages": [], "context": "hello"},
    config={"configurable": {"thread_id": "my-session-123"}},
)
```

- Reuse the same `thread_id` to continue a prior thread. The in-memory saver is ephemeral and per-process.

### Logging & Tracing

- Mandatory multi-level logging for all LLM calls.
- Implement logging via LangChain callbacks: `LLMLoggingHandler` (in `src/ai_agent/callbacks.py`) is attached to each node's chain invoke.
- Log every LLM request and response, including `node` and `model`.
- Log response time: include `duration_ms` for each LLM call.
- Log all exceptions inside any `try` block using `logger.exception` and re-raise (no swallowing).
- Initialization: `setup_logging()` configures the `ai_agent` logger.
- Log level sources (precedence):
  - Env var `AI_AGENT_LOG_LEVEL` (e.g., DEBUG/INFO/WARNING/ERROR)
  - Config `log_level` in `config.json` (optional)
  - Default `INFO`
- Optional: register LangGraph callbacks for node start/finish and attach run/trace IDs.
- PII/Security: never log API tokens or secrets. DEBUG logs may include prompts/responses but must scrub credentials.

### Configuration & Paths

- All prompt paths are repository‑relative. Only `ProjectConfig` resolves `env:*` placeholders; do not perform ad‑hoc env reads elsewhere.
- No hidden environment switches; any new secret or endpoint must be documented as `env:*` in `config.json`.

### Naming Clarifications

- Booleans start with `is_`/`has_`/`should_`/`enable_` (e.g., `is_checkpoint_enabled`).
- Avoid single‑letter identifiers, including exception variables (use `error`, `validation_error`).
- Avoid shortened words (e.g., use `output_state` instead of `out`).

### Pull Request Checklist (New Node)

- Schema in `models.py`, prompt with `{format_instructions}`, node logic with `make_structured_chain()`.
- Config block `graph_<graph>_node_<node>_llm` and pricing for the model.
- Logging via `LLMLoggingHandler` and metrics aggregation into `GraphMetrics`.
- Tests: structured output, fallback parser, metrics, and config lookup.
- Quality gates: Ruff, mypy `--strict`, tests are green.

### Dependency & Tooling

- Pinned versions in `pyproject.toml` and `requirements.txt`.
- Pre-commit with Ruff and mypy is configured in `.pre-commit-config.yaml`.
