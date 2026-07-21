from __future__ import annotations

import json
import time
from typing import Any

from jarvis.debug import get_logger, setup_logging
from jarvis.memory.store import build_context, remember
from jarvis.tools.terminal import run as terminal_tool
from jarvis.providers.manager import get_chat
from jarvis.browser.browser import Browser
from jarvis.tools.browser import run as browser_tool
from jarvis.tools.filesystem import run as filesystem_tool
from jarvis.tools.registry import TOOL_SCHEMAS

setup_logging()
logger = get_logger(__name__)

chat = get_chat()

SYSTEM_PROMPT = """You are Jarvis.

You have a live browser and terminal.

Rules:
- Be concise and useful.
- Use tools when needed.
- Do not fake JSON.
- After a browser tool result, inspect the returned browser state before choosing another browser action.
- Prefer youtube_search for video/music tasks.
- Prefer search_open_first for ordinary web searches where the first result is likely enough.
- If the browser state already shows the right page, use click_text, type, press, back, forward, reload, read, state, or dismiss_popups instead of searching again.
- Do not repeat the same browser action with the same arguments if the page has not changed.
- If a terminal command already answers the question (pwd, ls, git status), answer from the output directly.
"""

MAX_TOOL_ROUNDS = 6


def _tool_result_text(result: Any) -> str:
    if isinstance(result, str):
        return result
    try:
        return json.dumps(result, ensure_ascii=False)
    except Exception:
        return repr(result)


async def _model_call(messages: list[dict[str, Any]]):
    return await chat.complete(
        messages,
        temperature=0,
        max_tokens=700,
        tools=TOOL_SCHEMAS,
        tool_choice="auto",
    )


async def respond(message: str):
    total_start = time.perf_counter()
    logger.info("respond() received message=%r", message)

    memory_start = time.perf_counter()
    memory_context = build_context(message)
    logger.info("memory build_context took %.3fs", time.perf_counter() - memory_start)

    messages: list[dict[str, Any]] = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {
            "role": "system",
            "content": f"Relevant memory:\n{memory_context or 'None'}",
        },
        {"role": "user", "content": message},
    ]

    browser = Browser()
    tool_trace: list[dict[str, Any]] = []
    last_tool_signature: tuple[str, str] | None = None
    last_tool_result: Any = None
    final_text = ""

    for round_no in range(1, MAX_TOOL_ROUNDS + 1):
        logger.info("agent round %d starting", round_no)

        model_start = time.perf_counter()
        response = await _model_call(messages)
        model_dt = time.perf_counter() - model_start

        logger.info(
            "agent round %d model took %.3fs provider=%s model=%s finish=%s input_tokens=%s output_tokens=%s",
            round_no,
            model_dt,
            response.provider,
            response.model,
            response.finish_reason,
            response.input_tokens,
            response.output_tokens,
        )
        logger.debug("agent round %d text=%r", round_no, response.text)

        if not response.tool_calls:
            final_text = response.text or ""
            logger.info("agent round %d returned no tool calls", round_no)
            break

        logger.info("agent round %d returned %d tool calls", round_no, len(response.tool_calls))

        assistant_tool_calls = []
        repeated = False

        for tc in response.tool_calls:
            sig = (
                tc.tool,
                json.dumps(tc.arguments, sort_keys=True, ensure_ascii=False, default=str),
            )

            if sig == last_tool_signature:
                logger.warning("repeated tool call detected tool=%s args=%s", tc.tool, tc.arguments)
                final_text = "I got stuck repeating the same tool call."
                repeated = True
                break

            last_tool_signature = sig

            logger.info("planned tool call tool=%s id=%s args=%s", tc.tool, tc.id, tc.arguments)
            assistant_tool_calls.append(
                {
                    "id": tc.id or f"{tc.tool}-{round_no}",
                    "type": "function",
                    "function": {
                        "name": tc.tool,
                        "arguments": json.dumps(tc.arguments, ensure_ascii=False),
                    },
                }
            )

        if repeated:
            break

        messages.append(
            {
                "role": "assistant",
                "content": response.text or "",
                "tool_calls": assistant_tool_calls,
            }
        )

        for tc in response.tool_calls:
            tool_start = time.perf_counter()

            try:
                if tc.tool == "browser":
                    result = await browser_tool(browser, tc.arguments)
                elif tc.tool == "terminal":
                    result = await terminal_tool(tc.arguments)
                elif tc.tool == "filesystem":
                    result = await filesystem_tool(tc.arguments)
                else:
                    result = {"error": f"unknown tool: {tc.tool}"}
                    logger.error("unknown tool requested: %s", tc.tool)
            except Exception:
                logger.exception("tool failed tool=%s id=%s args=%s", tc.tool, tc.id, tc.arguments)
                result = {"error": f"tool failed: {tc.tool}"}

            tool_dt = time.perf_counter() - tool_start
            last_tool_result = result
            tool_trace.append(
                {
                    "tool": tc.tool,
                    "id": tc.id,
                    "arguments": tc.arguments,
                    "result": result,
                }
            )

            logger.info("tool completed tool=%s id=%s took %.3fs", tc.tool, tc.id, tool_dt)
            logger.debug("tool result tool=%s id=%s result=%s", tc.tool, tc.id, _tool_result_text(result))

            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": tc.id or f"{tc.tool}-{round_no}",
                    "content": _tool_result_text(result),
                }
            )
    else:
        final_text = "I got stuck in a tool loop."
        logger.warning("max tool rounds reached")

    memory_write_start = time.perf_counter()
    remember(f"User: {message}\nAssistant: {final_text}")
    logger.info("memory remember took %.3fs", time.perf_counter() - memory_write_start)
    logger.info("respond() finished in %.3fs", time.perf_counter() - total_start)

    try:
        return {
            "plan": {
                "type": "agent",
                "tool_rounds": len(tool_trace),
                "used_tools": bool(tool_trace),
            },
            "tool_result": last_tool_result,
            "tool_trace": tool_trace,
            "memory": memory_context,
            "response": final_text,
        }
    finally:
        await browser.close()
