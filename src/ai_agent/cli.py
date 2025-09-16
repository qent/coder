from __future__ import annotations

import argparse
import json
from pathlib import Path

from .config import load_config
from .graph import quick_run
from .logging_setup import setup_logging
from .models import AndroidDSLGraphInput


def main() -> int:
    # Initialize logging; will be refined after reading config
    setup_logging()
    parser = argparse.ArgumentParser(prog="ai-agent", description="Run the LangGraph agent")
    subparsers = parser.add_subparsers(dest="command", required=True)

    run_parser = subparsers.add_parser(
        "generate-dsl",
        help="Generate Android UI test DSL from JSON trace",
    )
    exclusive_group = run_parser.add_mutually_exclusive_group(required=True)
    exclusive_group.add_argument("--json", type=str, help="Inline JSON input for graph")
    exclusive_group.add_argument("--json-file", type=str, help="Path to a JSON file with input")
    run_parser.add_argument(
        "--android-module-path",
        type=str,
        default="/Users/dolf/Repos/kolesa-conf-2025/ui-test",
        help=(
            "Absolute path to the Android module root containing androidTest"
            " sources where files should be saved"
        ),
    )
    run_parser.add_argument(
        "--no-verify-result",
        action="store_true",
        help="Disable checklist verification step",
    )
    run_parser.add_argument(
        "--no-verify-implementation",
        action="store_true",
        help="Disable implementation checklist verification step",
    )
    run_parser.add_argument(
        "--thread-id",
        type=str,
        default=None,
        help="Optional thread ID when checkpointing is enabled",
    )
    run_parser.add_argument(
        "--no-checkpoint",
        action="store_true",
        help="Disable in-memory checkpointing for this run",
    )

    subparsers.add_parser("validate-config", help="Validate config.json")

    arguments = parser.parse_args()

    if arguments.command == "generate-dsl":
        # Configure logging from config; do not swallow config errors
        project_config = load_config()
        setup_logging(project_config.log_level or "INFO")
        input_json_text = (
            arguments.json
            if arguments.json is not None
            else Path(arguments.json_file).read_text(encoding="utf-8")
        )
        graph_input = AndroidDSLGraphInput.model_validate_json(input_json_text)
        _messages, files = quick_run(
            graph_input,
            should_verify_result=not arguments.no_verify_result,
            should_verify_implementation=not arguments.no_verify_implementation,
            android_module_path=arguments.android_module_path,
            thread_id=arguments.thread_id,
            is_checkpoint_enabled=not arguments.no_checkpoint,
        )
        # Print final files JSON for consumption
        print(json.dumps(files.model_dump(), ensure_ascii=False, indent=2))
        return 0

    if arguments.command == "validate-config":
        # load to ensure it validates and configure logging accordingly
        project_config = load_config()
        setup_logging(project_config.log_level or "INFO")
        print("config.json is valid")
        return 0

    # No other commands for now

    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
