from __future__ import annotations

import json
from typing import Any

from jarvis.planning.planner import Plan, Planner
from jarvis.providers.manager import get_planner

_PROMPT = """Create a concise execution plan for the user's task.

Return JSON only, with exactly this shape:
{"subgoals":["short concrete subgoal", "another subgoal"]}

Rules:
- Return 1 to 6 ordered subgoals.
- Do not call tools.
- Do not include commentary, markdown, or a final answer.
"""


class GeminiPlanner(Planner):
    def __init__(self, chat=None):
        self._chat = chat

    async def plan(self, task: str, context: str = "") -> Plan | None:
        chat = self._chat or get_planner()

        try:
            response = await chat.complete(
                [
                    {"role": "system", "content": _PROMPT},
                    {
                        "role": "user",
                        "content": (
                            f"Task:\n{task}\n\n"
                            f"Relevant context:\n{context or 'None'}"
                        ),
                    },
                ],
                temperature=0,
                max_tokens=300,
            )
            payload: dict[str, Any] = json.loads(response.text.strip())
            subgoals = payload.get("subgoals")

            if not isinstance(subgoals, list):
                return None

            cleaned = tuple(
                item.strip()
                for item in subgoals
                if isinstance(item, str) and item.strip()
            )
            if not 1 <= len(cleaned) <= 6:
                return None

            return Plan(task=task, subgoals=cleaned)
        except Exception:
            return None
