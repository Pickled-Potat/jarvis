from .planner import Planner


class GeminiPlanner(Planner):
    async def plan(self, task: str, context: str = ""):
        raise NotImplementedError
