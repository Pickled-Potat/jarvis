"""Shared provider interfaces."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Protocol


@dataclass(slots=True)
class ToolCall:
    """Provider-independent tool call."""

    id: str | None
    tool: str
    arguments: dict[str, Any]


@dataclass(slots=True)
class ProviderResponse:
    """Normalised response returned by every provider."""

    text: str = ""
    provider: str = ""
    model: str = ""
    tool_calls: list[ToolCall] = field(default_factory=list)
    input_tokens: int | None = None
    output_tokens: int | None = None
    finish_reason: str | None = None
    raw: dict[str, Any] = field(default_factory=dict)
    native_message: dict[str, Any] | None = None


class ProviderError(Exception):
    """Base provider exception."""


class ProviderTimeoutError(ProviderError):
    """Provider timed out."""


class ProviderRateLimitError(ProviderError):
    """Provider hit a rate limit."""


class Provider(Protocol):
    """Contract every provider must satisfy."""

    async def complete(
        self,
        messages: list[dict[str, Any]],
        **kwargs: Any,
    ) -> ProviderResponse: ...
