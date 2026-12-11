from __future__ import annotations

import json
import time
from typing import Any

from jarvis.debug import get_logger, setup_logging
from jarvis.memory import LocalMemory
from jarvis.providers.manager import get_chat
from jarvis.browser.browser import Browser
from jarvis.tools.registry import TOOL_SCHEMAS, dispatch
from jarvis.vision import GeminiVision

setup_logging()
logger = get_logger(__name__)

SYSTEM_PROMPT = """You are Jarvis.

You have a live browser and terminal.

Rules:
- Be concise and useful.
- Use tools when needed.
- CODEACT WEB AUTOMATION (PREFERRED): For complex web tasks (such as logging in, filling forms, extracting content, or solving web assignments like Isaac Physics), PREFER writing and executing Python Playwright scripts via the `terminal` tool instead of using `browser-use`. This is token-efficient and avoids rate limits. You can use the scripts in `jarvis/operator/` or write custom Playwright Python scripts.
- VISUAL BROWSER AGENT ('act'): Use `browser` tool with `action='act'` only for simple quick browser tasks if needed.
- You may return multiple tool calls in a single turn if they can be executed together.
- Do not fake JSON.
- Prefer youtube_search for video/music tasks.
- Prefer search_open_first for ordinary web searches where the first result is likely enough.
- The only valid browser tool name is "browser". Never call browser.exec or any dotted tool name.
- If a terminal command already answers the question (pwd, ls, git status), answer from the output directly.
"""

MAX_TOOL_ROUNDS = 15


def _summarize_large_payload(text: str) -> str:
    if len(text) <= 3000:
        return text

    try:
        from jarvis.memory.compressor import get_compressor
        compressor = get_compressor()
        
        if compressor and compressor.compressor:
            logger.info("Compressing large payload locally (%d chars) using LLMLingua chunks", len(text))
            chunk_size = 1500
            chunks = [text[i:i+chunk_size] for i in range(0, len(text), chunk_size)]
            compressed_chunks = []
            for chunk in chunks:
                try:
                    res = compressor.compressor.compress_prompt(chunk, target_token=max(100, 750 // len(chunks)))
                    compressed_chunks.append(res.get("compressed_prompt", chunk))
                except Exception as exc:
                    compressed_chunks.append(chunk[:500])
            summary = "\n".join(compressed_chunks)
            if summary != text:
                return f"[Compressed Web Page Content]:\n{summary}"
    except Exception as exc:
        logger.warning("Local payload compression failed: %s", exc)

    logger.info("Truncating large payload locally (%d chars) -> 3000 chars", len(text))
    return f"[Truncated Web Page Content]:\n{text[:3000]}...\n[End of truncated content]"


def _tool_result_text(result: Any) -> str:
    if isinstance(result, str):
        text = result
    else:
        try:
            text = json.dumps(result, ensure_ascii=False)
        except Exception:
            text = repr(result)

    if len(text) > 1500:
        return _summarize_large_payload(text)
    return text


def _round_limit_message(tool_trace: list[dict[str, Any]]) -> str:
    if not tool_trace:
        return (
            "I stopped after reaching the tool-round limit before completing "
            "the task. No tool action completed."
        )

    attempted = ", ".join(
        f"{item['tool']}({item['arguments'].get('action', 'run')})"
        for item in tool_trace
    )
    failures = sum(
        isinstance(item["result"], dict) and "error" in item["result"]
        for item in tool_trace
    )
    suffix = f" {failures} action(s) returned an error." if failures else ""
    return (
        "I stopped after reaching the tool-round limit. "
        f"Attempted: {attempted}.{suffix}"
    )


async def _model_call(chat, messages: list[dict[str, Any]]):
    return await chat.complete(
        messages,
        temperature=0,
        max_tokens=700,
        tools=TOOL_SCHEMAS,
        tool_choice="auto",
    )


async def _describe_screenshot(
    result: Any,
    vision: Any,
    *,
    context: str,
) -> Any:
    if not isinstance(result, dict):
        return result

    image = result.pop("image_bytes", None)
    if not isinstance(image, bytes):
        return result

    try:
        description = await vision.describe(image, context=context)
        result["vision"] = {"description": description.description}
    except Exception as exc:
        logger.warning("vision description failed: %s", exc)
        result["vision"] = {"error": "screenshot captured but could not be described"}

    return result




def _explicit_memory_fact(message: str) -> str | None:
    """Return a fact only when the user explicitly requests storage."""
    normalized = " ".join(message.split()).strip()
    lowered = normalized.lower()

    for prefix in ("remember that ", "remember ", "my preference is "):
        if lowered.startswith(prefix):
            fact = normalized[len(prefix):].strip(" .")
            return fact or None

    return None

async def respond(
    message: str,
    provider_name: str = "groq",
    *,
    chat=None,
    plan=None,
    vision=None,
    memory=None,
    browser=None,
    history=None,
):
    total_start = time.perf_counter()
    chat = chat or get_chat(provider_name)
    vision = vision or GeminiVision()
    memory = memory or LocalMemory()
    owns_browser = browser is None
    browser = browser or Browser()
    logger.info("respond() received message=%r provider=%s", message, provider_name)

    memory_start = time.perf_counter()
    memory_context = await memory.recall(message)
    logger.info("memory recall took %.3fs", time.perf_counter() - memory_start)

    messages: list[dict[str, Any]] = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {
            "role": "system",
            "content": f"Relevant memory:\n{memory_context or 'None'}",
        },
        *(
            [{
                "role": "system",
                "content": (
                    "Execution plan for this task:\n"
                    + "\n".join(
                        f"{index}. {subgoal}"
                        for index, subgoal in enumerate(plan.subgoals, start=1)
                    )
                    + "\nFollow this plan when useful, but adapt to tool results."
                ),
            }]
            if plan is not None
            else []
        ),
        *list(history or []),
        {"role": "user", "content": message},
    ]

    tool_trace: list[dict[str, Any]] = []
    seen_tool_signatures: set[tuple[str, str]] = set()
    last_tool_result: Any = None
    final_text = ""

    for round_no in range(1, MAX_TOOL_ROUNDS + 1):
        logger.info("agent round %d starting", round_no)

        model_start = time.perf_counter()
        response = await _model_call(chat, messages)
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
            final_text = (response.text or "").strip()
            if not final_text:
                final_text = "I could not complete the task."
            logger.info("agent round %d completed with plain text response", round_no)
            break

        logger.info("agent round %d returned %d tool calls", round_no, len(response.tool_calls))

        assistant_tool_calls = []
        repeated_call_ids: set[str] = set()

        for call_index, tc in enumerate(response.tool_calls, start=1):
            call_id = tc.id or f"{tc.tool}-{round_no}-{call_index}"
            sig = (
                tc.tool,
                json.dumps(tc.arguments, sort_keys=True, ensure_ascii=False, default=str),
            )

            if sig in seen_tool_signatures:
                logger.warning(
                    "repeated tool call detected tool=%s args=%s",
                    tc.tool,
                    tc.arguments,
                )
                repeated_call_ids.add(call_id)
            else:
                seen_tool_signatures.add(sig)

            logger.info(
                "planned tool call tool=%s id=%s args=%s",
                tc.tool,
                call_id,
                tc.arguments,
            )
            assistant_tool_calls.append(
                {
                    "id": call_id,
                    "type": "function",
                    "function": {
                        "name": tc.tool,
                        "arguments": json.dumps(tc.arguments, ensure_ascii=False),
                    },
                }
            )

        assistant_message = {
            "role": "assistant",
            "content": response.text or "",
            "tool_calls": assistant_tool_calls,
        }

        messages.append(assistant_message)

        for call_index, tc in enumerate(response.tool_calls, start=1):
            call_id = tc.id or f"{tc.tool}-{round_no}-{call_index}"
            tool_start = time.perf_counter()

            if call_id in repeated_call_ids:
                result = {
                    "error": (
                        "This exact tool call was already attempted during this task. "
                        "Inspect its earlier result and choose a different action."
                    )
                }
            else:
                result = await dispatch(browser, tc.tool, tc.arguments)
            result = await _describe_screenshot(
                result,
                vision,
                context=(
                    f"User task: {message}\n"
                    f"Tool: {tc.tool}\n"
                    f"Action: {tc.arguments.get('action', tc.tool)}"
                ),
            )
            if isinstance(result, dict) and "error" in result:
                logger.warning(
                    "tool rejected or failed tool=%s id=%s result=%s",
                    tc.tool,
                    tc.id,
                    result,
                )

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
                    "tool_call_id": call_id,
                    "content": _tool_result_text(result),
                }
            )
    else:
        final_text = _round_limit_message(tool_trace)
        logger.warning("max tool rounds reached tool_count=%d", len(tool_trace))

    memory_write_start = time.perf_counter()
    explicit_memory = _explicit_memory_fact(message)
    if explicit_memory:
        await memory.record(explicit_memory)
    logger.info("memory record took %.3fs", time.perf_counter() - memory_write_start)
    logger.info("respond() finished in %.3fs", time.perf_counter() - total_start)

    try:
        return {
            "plan": {
                "type": "planned-agent" if plan is not None else "agent",
                "subgoals": list(plan.subgoals) if plan is not None else [],
                "tool_rounds": len(tool_trace),
                "used_tools": bool(tool_trace),
            },
            "tool_result": last_tool_result,
            "tool_trace": tool_trace,
            "memory": memory_context,
            "response": final_text,
        }
    finally:
        lower_msg = (message or "").lower()
        close_requested = any(
            phrase in lower_msg
            for phrase in (
                "close browser",
                "close the browser",
                "close tab",
                "close the tab",
                "quit browser",
                "exit browser",
            )
        )

        if owns_browser and close_requested:
            await browser.close()
