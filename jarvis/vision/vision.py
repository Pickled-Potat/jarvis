from typing import Protocol


class Vision(Protocol):
    async def describe(self, image: bytes, context: str | None = None):
        ...
