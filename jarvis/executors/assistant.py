import json

from jarvis.core.planner import decide_action
from jarvis.mcp.client import call_tool
from jarvis.models.ollama import chat


async def respond(message: str) -> dict:
    action = decide_action(message)

    if action.get("type") == "tool" and action.get("tool") == "terminal":
        tool_result = await call_tool(
            "terminal",
            action.get("arguments", {})
        )

        prompt = f"""You are Jarvis.

User message:
{message}

Tool result:
{json.dumps(tool_result, ensure_ascii=False)}

Respond naturally and briefly to the user.
"""

        followup = chat(prompt)

        return {
            "plan": action,
            "tool": "terminal",
            "tool_result": tool_result,
            "response": followup,
        }

    response = action.get("response") or chat(message)

    return {
        "plan": action,
        "response": response,
    }
