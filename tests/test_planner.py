from jarvis.planning import GeminiPlanner
from jarvis.providers.base import ProviderResponse


class ScriptedProvider:
    def __init__(self, text):
        self.text = text
        self.calls = 0
        self.kwargs = None

    async def complete(self, messages, **kwargs):
        self.calls += 1
        self.kwargs = kwargs
        return ProviderResponse(text=self.text)


async def test_planner_returns_ordered_plan():
    provider = ScriptedProvider(
        '{"subgoals":["Inspect the repository", "Apply the change", "Run tests"]}'
    )

    plan = await GeminiPlanner(chat=provider).plan("Plan a migration", "Use pytest")

    assert plan is not None
    assert plan.task == "Plan a migration"
    assert plan.subgoals == (
        "Inspect the repository",
        "Apply the change",
        "Run tests",
    )
    assert provider.kwargs["temperature"] == 0
    assert "tools" not in provider.kwargs


async def test_planner_degrades_to_none_for_invalid_json():
    plan = await GeminiPlanner(chat=ScriptedProvider("not json")).plan("Do work")

    assert plan is None


async def test_planner_rejects_empty_subgoals():
    plan = await GeminiPlanner(chat=ScriptedProvider('{"subgoals":[]}')).plan("Do work")

    assert plan is None
