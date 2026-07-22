from __future__ import annotations

from jarvis.config import settings
from jarvis.providers.base import ProviderError
from jarvis.providers.chain import ProviderChain
from jarvis.providers.gemini import GeminiProvider
from jarvis.providers.groq import GroqProvider


class ProviderManager:
    def chat(self, name: str) -> ProviderChain:
        providers = {
            "gemini": GeminiProvider,
            "groq": GroqProvider,
        }

        try:
            provider_class = providers[name.lower()]
        except KeyError as exc:
            raise ProviderError(f"Unknown provider: {name!r}") from exc

        return ProviderChain(
            provider=provider_class(),
            name=name.lower(),
            max_attempts=settings.PROVIDER_MAX_ATTEMPTS,
        )

    def planner(self) -> ProviderChain:
        return self.chat(settings.JARVIS_PROVIDER)


_manager = ProviderManager()


def get_chat(name: str | None = None) -> ProviderChain:
    return _manager.chat(name or settings.JARVIS_PROVIDER)


def get_planner() -> ProviderChain:
    return _manager.planner()
