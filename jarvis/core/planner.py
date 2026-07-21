"""
Temporary compatibility layer.

The real planner now lives in jarvis.planning.
"""

from jarvis.planning.gemini_planner import GeminiPlanner

_planner = GeminiPlanner()


async def decide_action(message: str, context: str = ""):
    return await _planner.plan(message, context)
