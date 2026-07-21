from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True, slots=True)
class Plan:
    task: str
    subgoals: tuple[str, ...]


class Planner(Protocol):
    async def plan(self, task: str, context: str = "") -> Plan | None:
        ...
