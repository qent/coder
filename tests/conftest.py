from __future__ import annotations

import sys
from pathlib import Path

# Hard fail on unsupported Python versions
if sys.version_info < (3, 11):  # noqa: UP036
    raise RuntimeError("Python 3.11+ required for this project")

# Ensure the `src` directory is on sys.path so that `import ai_agent.*` works without install
REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
SOURCE_DIRECTORY_PATH = REPOSITORY_ROOT / "src"
if str(SOURCE_DIRECTORY_PATH) not in sys.path:
    sys.path.insert(0, str(SOURCE_DIRECTORY_PATH))
