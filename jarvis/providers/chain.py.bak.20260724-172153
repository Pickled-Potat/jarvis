"""Bounded retry wrapper for one already-selected provider."""

from __future__ import annotations

import time
from typing import Any

from jarvis.debug import get_logger
from jarvis.providers.base import Provider, ProviderError

logger = get_logger(__name__)


class ProviderChain:
    """Retries one provider; it never changes the task's provider."""

    def __init__(self, provider: Provider, name: str, max_attempts: int = 2):
        if max_attempts < 1:
            raise ValueError("max_attempts must be at least 1")
        self.provider = provider
        self.name = name
        self.max_attempts = max_attempts

    async def complete(self, messages: list[dict[str, Any]], **kwargs: Any):
        last_error: Exception | None = None

        for attempt in range(1, self.max_attempts + 1):
            started = time.perf_counter()
            try:
                return await self.provider.complete(messages, **kwargs)
            except Exception as exc:
                last_error = exc
                logger.warning(
                    "provider request failed provider=%s attempt=%d/%d error=%s elapsed=%.3fs",
                    self.name,
                    attempt,
                    self.max_attempts,
                    type(exc).__name__,
                    time.perf_counter() - started,
                )

        raise ProviderError(
            f"{self.name} failed after {self.max_attempts} attempt(s): {last_error}"
        ) from last_error
