from typing import Protocol


class Planner(Protocol):
    async def plan(self, task: str, context: str = ""):
        ...
