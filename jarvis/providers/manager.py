from __future__ import annotations

from jarvis.config import settings
from jarvis.providers.chain import ProviderChain
from jarvis.providers.gemini import GeminiProvider
from jarvis.providers.groq import GroqProvider


class ProviderManager:
    def __init__(self):
        self._provider = getattr(settings, "JARVIS_PROVIDER", "groq").lower()

    def chat(self) -> ProviderChain:
        chain = ProviderChain()

        if self._provider == "gemini":
            chain.register("gemini", GeminiProvider())
            chain.register("groq", GroqProvider())
        else:
            chain.register("groq", GroqProvider())
            chain.register("gemini", GeminiProvider())

        return chain

    def planner(self) -> ProviderChain:
        chain = ProviderChain()
        chain.register("groq", GroqProvider())
        chain.register("gemini", GeminiProvider())
        return chain


_manager = ProviderManager()


def get_chat():
    return _manager.chat()


def get_planner():
    return _manager.planner()
