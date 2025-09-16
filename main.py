from __future__ import annotations

import sys
from pathlib import Path


def _ensure_src_on_path() -> None:
    """Ensure the repository's `src` directory is importable.

    This allows running the script directly from the repo root without
    requiring an editable install. Keeps the import path explicit for
    reliable debugging.
    """

    repository_root = Path(__file__).resolve().parent
    src_path = repository_root / "src"
    if str(src_path) not in sys.path:
        sys.path.insert(0, str(src_path))


def main() -> int:
    """Debug-friendly entrypoint mirroring the console CLI.

    Defaults: if no arguments are provided, runs the equivalent of
    `ai-agent generate-dsl --json-file input.example.json`
    example file from the repository root. Otherwise, forwards all args
    to the CLI unchanged.

    Example usage:
      python main.py                 # uses default behavior
      python main.py validate-config # explicit command
      python main.py generate-dsl --json-file input.example.json
    """

    _ensure_src_on_path()
    # Late import after adjusting sys.path to avoid import errors when not installed
    from ai_agent.cli import main as cli_main  # late import by design  # noqa: PLC0415

    original_argv = list(sys.argv)
    try:
        if len(sys.argv) == 1:
            repository_root = Path(__file__).resolve().parent
            default_input_path = repository_root / "input.example.json"
            sys.argv = [
                sys.argv[0],
                "generate-dsl",
                "--json-file",
                str(default_input_path),
            ]
        return cli_main()
    finally:
        # Restore original argv to avoid side-effects when invoked programmatically
        sys.argv = original_argv


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
