# Android UI Test DSL Generator (LangGraph + LangChain)

This project generates Kotlin UI test DSL interfaces and tests for an Android app from a natural-language scenario and a JSON trace of user actions/checks. It is based on a production-ready LangGraph/LangChain template with strict typing and structured outputs.

## What It Does

- Input: a JSON object
  - `scenario`: human-language scenario description
- `trace`: list of explorer trace items containing `screen`, `action`, and optional `error`
  - Verification and saving are controlled via runner args, not JSON
- Processing: three-node graph
  - Generate DSL files (no implementation) and a test using only the DSL
  - Optionally verify the files against strict checklist
  - Optionally save files into the Android module (passed explicitly) if verification passed
- Output: list of `{file_path, content}`

## Quick Start

- Python: >=3.11,<3.13
- Setup:
  - `python -m venv .venv && . .venv/bin/activate`
  - `pip install -U pip`
  - `pip install -e '.[dev]'`
- Validate config: `ai-agent validate-config`

## CLI

- Generate from inline JSON:
  - `ai-agent generate-dsl --json '...json...' \
    [--android-module-path PATH] [--no-verify-result] \
    [--thread-id ID] [--no-checkpoint]`
- Generate from a JSON file:
  - `ai-agent generate-dsl --json-file input.json \
    [--android-module-path PATH] [--no-verify-result] \
    [--thread-id ID] [--no-checkpoint]`
- Validate config: `ai-agent validate-config`

The command prints the generated files as JSON. If `--android-module-path` is provided and verification passes (or `--no-verify-result` is set), the files are saved under that module directory (the directory whose `src/androidTest` contains the test sources).

## Debugging

- Run via Python module (no install required if editable):
  - `python -m ai_agent validate-config`
  - `python -m ai_agent generate-dsl --json-file input.example.json`
- Or use the repo-root debug entrypoint (adds `src` to `PYTHONPATH` automatically):
  - `python main.py` (defaults to `generate-dsl --json-file input.example.json`)
  - `python main.py validate-config`
  - `python main.py generate-dsl --json-file input.example.json`

Both options mirror the console invocation `ai-agent ...` and are convenient for setting IDE breakpoints in library code.

### Input JSON Schema

Minimal example:

```json
{
  "scenario": "User logs in and opens catalog",
  "trace": [
    {
      "screen": {
        "name": "LoginScreen",
        "description": "Login screen with email and password fields",
        "hierarchy": "LoginScreen -> Form -> submitButton",
        "image": null
      },
      "action": {
        "element": {
          "name": "submitButton",
          "description": "Submit button",
          "xpath": "//android.widget.Button[@resource-id='com.app:id/submit']"
        },
        "data": null,
        "type": "click",
        "status": "executed"
      },
      "error": null
    }
  ]
}
```

## Prompts

- `prompts/dsl_generate.md`: describes how to build DSL-only interfaces and tests. Includes `{format_instructions}` and accepts input via `{context}`.
- `prompts/dsl_checklist.md`: validates structure, naming, and rules. Includes `{format_instructions}` and accepts input via `{context}`.

## Configuration

- Core settings live in `config.json`, including the `app_package_name` used for generated Kotlin packages.
- All LLM node configs live in `config.json` under these keys:
  - `graph_android_dsl_node_generate_llm`
  - `graph_android_dsl_node_checklist_llm`
- Use `env:*` placeholders for secrets and endpoints, e.g.:

```json
"graph_android_dsl_node_generate_llm": {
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

Pricing (optional) is configured per provider/model and used for `cost_usd` metrics.

## Developer Notes

- Strong typing: Pydantic v2 models, `mypy --strict`, Ruff linting
- Determinism: `temperature=0` defaults in the LLM factory
- Messages invariant: JSON-only AI messages are appended for each LLM node
- Idempotent save: files are only written when content changes
- No external API calls in tests (fake LLMs are used)

## Project Layout

- `src/ai_agent/graph.py`: Android DSL graph and runner
- `src/ai_agent/models.py`: Input/trace, outputs, and metrics schemas
- `src/ai_agent/structured.py`: Structured output chain helper
- `src/ai_agent/config.py`: Config with env resolution and pricing lookup
- `src/ai_agent/llm/factory.py`: OpenAI/Anthropic selection
- `prompts/`: generation and checklist prompts
- `tests/`: config, factory, metrics, and graph tests

## Quality

- `make fmt` — Ruff format
- `make lint` — Ruff lint
- `make typecheck` — mypy strict
- `make test` — run tests
