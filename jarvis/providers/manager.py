from __future__ import annotations

from jarvis.config import settings
from jarvis.providers.base import ProviderError
from jarvis.providers.chain import ProviderChain
from jarvis.providers.groq import GroqProvider


class ProviderManager:
    def chat(self, name: str) -> ProviderChain:
        primary_name = name.lower()
        if primary_name == "groq":
            from jarvis.providers.groq import GroqProvider
            primary_provider = GroqProvider()
            fallback_provider = None
            fallback_name = None
        elif primary_name == "gemini":
            from jarvis.providers.gemini import GeminiProvider
            primary_provider = GeminiProvider()
            fallback_provider = None
            fallback_name = None
        else:
            raise ProviderError(f"Unknown provider: {name!r}")

        return ProviderChain(
            primary_provider=primary_provider,
            primary_name=primary_name,
            fallback_provider=fallback_provider,
            fallback_name=fallback_name,
            max_attempts=settings.PROVIDER_MAX_ATTEMPTS,
        )


_manager = ProviderManager()


def get_chat(name: str | None = None) -> ProviderChain:
    return _manager.chat(name or settings.JARVIS_PROVIDER)
