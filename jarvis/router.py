"""Simple task routing."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal


@dataclass(frozen=True, slots=True)
class Route:
    kind: Literal["agent"]
    provider: Literal["groq", "gemini"] | None = None
    needs_plan: bool = False


def route(message: str) -> Route:
    """Route every user message through the agent loop.

    The model decides when tools are needed. Raw user text must never be routed
    directly to the terminal.
    """
    text = message.strip().lower()
    return Route(kind="agent", provider="groq", needs_plan=False)
