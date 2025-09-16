from __future__ import annotations

import time
from typing import Any

from langchain_core.callbacks import BaseCallbackHandler

from .logging_setup import get_logger

logger = get_logger()


class LLMLoggingHandler(BaseCallbackHandler):
    """Logs LLM requests/responses using LangChain's callback system.

    - Logs request start (INFO) and prompt bodies (DEBUG)
    - Logs response end (INFO) with `duration_ms` and response bodies (DEBUG)
    - Logs errors with stack traces (on_llm_error) and does not swallow them
    """

    def __init__(self, node: str | None, model: str | None) -> None:
        self.node = node or "unknown"
        self.model = model or "unknown"
        self._run_start_times: dict[str, float] = {}
        # Metrics captured from last run
        self.duration_ms: int = -1
        self.input_tokens: int = 0
        self.output_tokens: int = 0
        self.total_tokens: int = 0

    # LLM events
    def on_llm_start(
        self,
        serialized: dict[str, Any],
        prompts: list[str],
        *,
        run_id: Any,
        parent_run_id: Any | None = None,
        **kwargs: Any,
    ) -> None:
        logger.info("llm.request node=%s model=%s", self.node, self.model)
        try:
            logger.debug(
                "llm.request.body node=%s model=%s body=%s",
                self.node,
                self.model,
                repr(prompts),
            )
        except Exception:
            logger.debug(
                "llm.request.body node=%s model=%s body=<unserializable>",
                self.node,
                self.model,
            )
        self._run_start_times[run_id] = time.perf_counter()

    def on_llm_end(self, response: Any, *, run_id: Any, **kwargs: Any) -> None:
        start_time = self._run_start_times.pop(run_id, None)
        duration_ms_calculated = (
            int((time.perf_counter() - start_time) * 1000) if start_time else -1
        )
        self.duration_ms = duration_ms_calculated
        logger.info(
            "llm.response node=%s model=%s duration_ms=%s",
            self.node,
            self.model,
            duration_ms_calculated,
        )
        # Try to extract token usage in a provider-agnostic way
        input_token_count = 0
        output_token_count = 0
        total_token_count = 0
        try:
            # Newer LC surfaces usage_metadata
            usage = getattr(response, "usage_metadata", None)
            if usage is not None:
                # usage may be a dict-like or object with attributes
                input_token_count = int(
                    getattr(usage, "input_tokens", getattr(usage, "prompt_tokens", 0)) or 0
                )
                output_token_count = int(
                    getattr(usage, "output_tokens", getattr(usage, "completion_tokens", 0)) or 0
                )
                total_token_count = int(
                    getattr(usage, "total_tokens", (input_token_count + output_token_count))
                    or (input_token_count + output_token_count)
                )
            else:
                llm_output = getattr(response, "llm_output", None)
                if isinstance(llm_output, dict):
                    token_usage = (
                        llm_output.get("usage_metadata")
                        or llm_output.get("token_usage")
                        or llm_output.get("usage")
                        or (llm_output.get("response_metadata") or {}).get("token_usage")
                    )
                    if isinstance(token_usage, dict):
                        input_token_count = int(
                            token_usage.get("input_tokens") or token_usage.get("prompt_tokens") or 0
                        )
                        output_token_count = int(
                            token_usage.get("output_tokens")
                            or token_usage.get("completion_tokens")
                            or 0
                        )
                        total_token_count = int(
                            token_usage.get("total_tokens")
                            or (input_token_count + output_token_count)
                        )
        except Exception:  # pragma: no cover - resilient best-effort parsing
            pass
        self.input_tokens = input_token_count
        self.output_tokens = output_token_count
        self.total_tokens = total_token_count
        logger.info(
            (
                "llm.metrics node=%s model=%s duration_ms=%s "
                "input_tokens=%s output_tokens=%s total_tokens=%s"
            ),
            self.node,
            self.model,
            self.duration_ms,
            self.input_tokens,
            self.output_tokens,
            self.total_tokens,
        )
        try:
            logger.debug(
                "llm.response.body node=%s model=%s body=%s",
                self.node,
                self.model,
                repr(response),
            )
        except Exception:
            logger.debug(
                "llm.response.body node=%s model=%s body=<unserializable>",
                self.node,
                self.model,
            )

    def on_llm_error(self, error: BaseException, *, run_id: Any, **kwargs: Any) -> None:
        # Ensure exceptions are logged; raised elsewhere by the framework
        logger.exception("llm.error node=%s model=%s", self.node, self.model)
