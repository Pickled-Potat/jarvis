"""Temporary no-op memory boundary.

This module keeps the application runnable while durable memory is designed.
"""

from __future__ import annotations

from typing import Any


def remember(*args: Any, **kwargs: Any) -> None:
    """Record a durable fact in a future memory implementation."""
    return None


def search(*args: Any, **kwargs: Any) -> list[Any]:
    """Return matching durable-memory entries."""
    return []


def build_context(*args: Any, **kwargs: Any) -> str:
    """Return recalled memory for the start of a task."""
    return ""
