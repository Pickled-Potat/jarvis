from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True, slots=True)
class VisionResult:
    description: str


class Vision(Protocol):
    async def describe(
        self,
        image: bytes,
        context: str | None = None,
    ) -> VisionResult:
        ...
