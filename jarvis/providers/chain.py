"""Provider manager and fallback chain."""

from __future__ import annotations

from typing import Any

from jarvis.providers.base import Provider, ProviderError


class ProviderChain:
    """Manages provider registration and fallback."""

    def __init__(self):
        self.providers: dict[str, Provider] = {}

    def register(self, name: str, provider: Provider):
        self.providers[name] = provider

    async def complete(self, messages: list[dict[str, str]], **kwargs: Any):
        if not self.providers:
            raise ProviderError("No providers registered.")

        last_error = None

        for name, provider in self.providers.items():
            try:
                print(f"[CHAIN] Trying {name}")
                result = await provider.complete(messages, **kwargs)
                print(f"[CHAIN] Success: {name}")
                return result
            except Exception as e:
                print(f"[CHAIN] Failed: {name} -> {e}")
                last_error = e

        raise ProviderError(
            f"All providers failed. Last error: {last_error}"
        )
