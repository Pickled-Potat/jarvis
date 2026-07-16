import json
import time

from jarvis.core.planner import decide_action
from jarvis.memory.store import build_context, remember
from jarvis.mcp.client import call_tool
from jarvis.models.ollama import chat


def _chat_with_memory(message: str, memory_context: str) -> str:
    prompt = f"""You are Jarvis.

Relevant memory:
{memory_context or "None"}

User message:
{message}

Respond naturally and briefly to the user.
"""
    return chat(prompt)


async def respond(message: str) -> dict:
    total_start = time.perf_counter()

    t = time.perf_counter()
    memory_context = build_context(message)
    print(f"MEMORY : {time.perf_counter()-t:.3f}s")

    t = time.perf_counter()
    action = decide_action(message)
    print(f"PLANNER: {time.perf_counter()-t:.3f}s")

    if action.get("type") == "tool" and action.get("tool") == "terminal":
        t = time.perf_counter()
        tool_result = await call_tool("terminal", action.get("arguments", {}))
        print(f"TOOL   : {time.perf_counter()-t:.3f}s")

        prompt = f"""You are Jarvis.

Relevant memory:
{memory_context or "None"}

User message:
{message}

Tool result:
{json.dumps(tool_result, ensure_ascii=False)}

Respond naturally and briefly to the user.
"""

        t = time.perf_counter()
        response = chat(prompt)
        print(f"CHAT   : {time.perf_counter()-t:.3f}s")

        remember(f"User: {message}\nAssistant: {response}")

        print(f"TOTAL  : {time.perf_counter()-total_start:.3f}s")

        return {
            "plan": action,
            "tool": "terminal",
            "tool_result": tool_result,
            "memory": memory_context,
            "response": response,
        }

    t = time.perf_counter()
    response = _chat_with_memory(message, memory_context)
    print(f"CHAT   : {time.perf_counter()-t:.3f}s")

    remember(f"User: {message}\nAssistant: {response}")

    print(f"TOTAL  : {time.perf_counter()-total_start:.3f}s")

    return {
        "plan": action,
        "memory": memory_context,
        "response": response,
    }
