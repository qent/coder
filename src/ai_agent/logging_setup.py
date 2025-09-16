from __future__ import annotations

import logging
import os
from typing import Final

LOGGER_NAME: Final[str] = "ai_agent"


def setup_logging(default_level: str | int = "INFO") -> logging.Logger:
    """Configure the package logger.

    - Honors `AI_AGENT_LOG_LEVEL` env var (e.g., DEBUG, INFO, WARNING).
    - Emits timestamped logs to stdout.
    - Idempotent: safe to call multiple times without duplicating handlers.
    """
    level_env = os.getenv("AI_AGENT_LOG_LEVEL")
    if isinstance(default_level, str):
        base_level = getattr(logging, default_level.upper(), logging.INFO)
    else:
        base_level = int(default_level)
    level = getattr(logging, (level_env or "").upper(), base_level)

    logger = logging.getLogger(LOGGER_NAME)
    if not logger.handlers:
        handler = logging.StreamHandler()
        formatter = logging.Formatter(
            fmt="%(asctime)s %(levelname)s %(name)s %(message)s",
            datefmt="%Y-%m-%dT%H:%M:%S",
        )
        handler.setFormatter(formatter)
        logger.addHandler(handler)
    logger.setLevel(level)
    logger.propagate = False
    return logger


def get_logger() -> logging.Logger:
    return logging.getLogger(LOGGER_NAME)
