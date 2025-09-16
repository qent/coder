from __future__ import annotations

import sys
from pathlib import Path

# Hard fail on unsupported Python versions
if sys.version_info < (3, 11):  # noqa: UP036
    raise RuntimeError("Python 3.11+ required for this project")

# Ensure repository root is on sys.path so that `import src.*` works
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
