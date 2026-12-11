"""Bounded retry wrapper for primary provider with automatic fallback provider chain."""

from __future__ import annotations

import time
from typing import Any

from jarvis.debug import get_logger
from jarvis.providers.base import Provider, ProviderError, ProviderResponse

logger = get_logger(__name__)


class ProviderChain:
    """Tries primary provider with bounded retries, falling back to secondary providers if primary fails."""

    def __init__(
        self,
        primary_provider: Provider,
        primary_name: str,
        fallback_provider: Provider | None = None,
        fallback_name: str | None = None,
        max_attempts: int = 2,
    ):
        if max_attempts < 1:
            raise ValueError("max_attempts must be at least 1")
        self.primary_provider = primary_provider
        self.primary_name = primary_name
        self.fallback_provider = fallback_provider
        self.fallback_name = fallback_name
        self.max_attempts = max_attempts

    async def complete(self, messages: list[dict[str, Any]], **kwargs: Any) -> ProviderResponse:
        last_error: Exception | None = None

        # 1. Attempt primary provider
        for attempt in range(1, self.max_attempts + 1):
            started = time.perf_counter()
            try:
                return await self.primary_provider.complete(messages, **kwargs)
            except Exception as exc:
                last_error = exc
                logger.warning(
                    "primary provider request failed provider=%s attempt=%d/%d error=%s elapsed=%.3fs",
                    self.primary_name,
                    attempt,
                    self.max_attempts,
                    type(exc).__name__,
                    time.perf_counter() - started,
                )

        # 2. If primary failed and fallback provider is available, attempt fallback
        if self.fallback_provider and self.fallback_name:
            logger.info("falling back to secondary provider: %s", self.fallback_name)
            for attempt in range(1, self.max_attempts + 1):
                started = time.perf_counter()
                try:
                    return await self.fallback_provider.complete(messages, **kwargs)
                except Exception as exc:
                    last_error = exc
                    logger.warning(
                        "fallback provider request failed provider=%s attempt=%d/%d error=%s elapsed=%.3fs",
                        self.fallback_name,
                        attempt,
                        self.max_attempts,
                        type(exc).__name__,
                        time.perf_counter() - started,
                    )

        if not self.fallback_provider:
            raise ProviderError(
                f"{self.primary_name} failed after {self.max_attempts} attempt(s): {last_error}"
            ) from last_error

        raise ProviderError(
            f"All providers in fallback chain failed. Primary ({self.primary_name}) error: {last_error}"
        ) from last_error
