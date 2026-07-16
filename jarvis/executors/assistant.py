import json
import time

from jarvis.core.planner import decide_action
from jarvis.memory.store import build_context, remember
from jarvis.mcp.client import call_tool
from jarvis.tools.browser import run as browser_tool
from jarvis.providers.manager import get_chat

chat = get_chat()


async def _chat(prompt: str) -> str:
    result = await chat.complete([
        {"role": "user", "content": prompt}
    ])
    return result.text


async def respond(message: str):
    total_start = time.perf_counter()

    t = time.perf_counter()
    memory_context = build_context(message)
    print(f"MEMORY : {time.perf_counter()-t:.3f}s")

    t = time.perf_counter()
    action = await decide_action(message)
    print(f"PLANNER: {time.perf_counter()-t:.3f}s")

    prompt = f"""You are Jarvis.

Relevant memory:
{memory_context or "None"}

User:
{message}
"""

    tool_result = None

    if action.get("type") == "tool":
        t = time.perf_counter()
        if action["tool"] == "browser":
            tool_result = await browser_tool(action.get("arguments", {}))
        else:
            tool_result = await call_tool(
                action["tool"],
                action.get("arguments", {})
            )
        print(f"TOOL   : {time.perf_counter()-t:.3f}s")

        prompt += "\nTool Result:\n"
        prompt += json.dumps(tool_result, ensure_ascii=False)

    t = time.perf_counter()
    response = await _chat(prompt)
    print(f"CHAT   : {time.perf_counter()-t:.3f}s")

    t = time.perf_counter()
    remember(f"User: {message}\nAssistant: {response}")
    print(f"MEMORY2: {time.perf_counter()-t:.3f}s")

    print(f"TOTAL  : {time.perf_counter()-total_start:.3f}s")

    return {
        "plan": action,
        "tool_result": tool_result,
        "memory": memory_context,
        "response": response,
    }
