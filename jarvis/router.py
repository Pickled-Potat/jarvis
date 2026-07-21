"""Deterministic, model-free task routing."""

from __future__ import annotations

from dataclasses import dataclass
import re
from typing import Literal

_SHELL_COMMANDS = frozenset({
    "ls", "pwd", "cat", "grep", "head", "tail", "df", "free", "ps",
    "uname", "journalctl", "systemctl", "git", "find", "which", "whoami",
})

_COMMAND_RE = re.compile(r"^\s*([a-z][a-z0-9_-]*)\b", re.IGNORECASE)


@dataclass(frozen=True, slots=True)
class Route:
    kind: Literal["terminal", "agent"]
    provider: Literal["groq", "gemini"] | None = None
    needs_plan: bool = False


def route(message: str) -> Route:
    """Classify a user turn without importing or calling runtime services."""
    text = message.strip()
    match = _COMMAND_RE.match(text)

    if match and match.group(1).lower() in _SHELL_COMMANDS:
        return Route(kind="terminal")

    lower = text.lower()
    needs_plan = lower.startswith("think ") or lower.startswith("plan ")

    if needs_plan:
        return Route(kind="agent", provider="gemini", needs_plan=True)

    # Keep the fast lane deliberately narrow: short factual questions only.
    # Any task-like request remains on Gemini for reliable tool use.
    factual_starts = ("what ", "when ", "where ", "who ", "which ", "how many ")
    task_words = (
        "open", "search", "find", "check", "create", "write", "edit",
        "change", "run", "install", "delete", "move", "copy", "browse",
        "file", "files", "directory", "directories",
    )
    is_short_question = len(text) <= 100 and text.endswith("?")
    is_factual = lower.startswith(factual_starts)
    is_task_like = any(re.search(rf"\b{word}\b", lower) for word in task_words)

    provider: Literal["groq", "gemini"] = (
        "groq" if is_short_question and is_factual and not is_task_like else "gemini"
    )
    return Route(kind="agent", provider=provider)
