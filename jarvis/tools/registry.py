"""Tool schemas, validation, and dispatch."""

from __future__ import annotations

from typing import Any

from jarvis.tools import browser as browser_tool
from jarvis.tools import clipboard as clipboard_tool
from jarvis.tools import desktop as desktop_tool
from jarvis.tools import filesystem as filesystem_tool
from jarvis.tools import reminder as reminder_tool
from jarvis.tools import terminal as terminal_tool


def _object(
    properties: dict[str, dict[str, Any]],
    required: list[str] | None = None,
) -> dict[str, Any]:
    return {
        "type": "object",
        "properties": properties,
        "required": required or [],
        "additionalProperties": False,
    }


def _action_schema(
    action: str,
    properties: dict[str, dict[str, Any]] | None = None,
    required: list[str] | None = None,
) -> dict[str, Any]:
    fields = {"action": {"type": "string", "const": action}}
    fields.update(properties or {})
    return _object(fields, ["action", *(required or [])])


_BROWSER_ACTIONS = {
    "open": _action_schema("open", {"url": {"type": "string"}}, ["url"]),
    "search": _action_schema("search", {"query": {"type": "string"}}, ["query"]),
    "search_open_first": _action_schema(
        "search_open_first", {"query": {"type": "string"}}, ["query"]
    ),
    "youtube_search": _action_schema(
        "youtube_search", {"query": {"type": "string"}}, ["query"]
    ),
    "open_first_result": _action_schema("open_first_result"),
    "click": _action_schema("click", {"selector": {"type": "string"}}, ["selector"]),
    "click_text": _action_schema(
        "click_text", {"text": {"type": "string"}}, ["text"]
    ),
    "type": _action_schema(
        "type",
        {"selector": {"type": "string"}, "text": {"type": "string"}},
        ["selector", "text"],
    ),
    "press": _action_schema("press", {"key": {"type": "string"}}, ["key"]),
    "wait": _action_schema("wait", {"ms": {"type": "integer"}}),
    "back": _action_schema("back"),
    "forward": _action_schema("forward"),
    "reload": _action_schema("reload"),
    "read": _action_schema("read", {"selector": {"type": "string"}}),
    "state": _action_schema("state"),
    "dismiss_popups": _action_schema("dismiss_popups"),
    "screenshot": _action_schema("screenshot", {"path": {"type": "string"}}),
}

_FILESYSTEM_ACTIONS = {
    "list": _action_schema("list", {"path": {"type": "string"}}),
    "read": _action_schema("read", {"path": {"type": "string"}}, ["path"]),
    "write": _action_schema(
        "write",
        {"path": {"type": "string"}, "content": {"type": "string"}},
        ["path", "content"],
    ),
    "mkdir": _action_schema("mkdir", {"path": {"type": "string"}}, ["path"]),
    "delete": _action_schema("delete", {"path": {"type": "string"}}, ["path"]),
    "move": _action_schema(
        "move",
        {"src": {"type": "string"}, "dst": {"type": "string"}},
        ["src", "dst"],
    ),
    "search": _action_schema("search", {"query": {"type": "string"}}, ["query"]),
}

_DESKTOP_ACTIONS = {
    "screenshot": _action_schema("screenshot"),
}

_CLIPBOARD_ACTIONS = {
    "read": _action_schema("read"),
}

_REMINDER_SCHEMA = _object(
    {
        "when": {"type": "string"},
        "message": {"type": "string"},
    },
    ["when", "message"],
)

_TERMINAL_SCHEMA = _object(
    {
        "command": {"type": "string"},
        "cwd": {"type": "string"},
        "timeout_seconds": {"type": "integer", "minimum": 1, "maximum": 300},
    },
    ["command"],
)

_FINISH_SCHEMA = _object({"response": {"type": "string"}}, ["response"])

TOOL_SCHEMAS = [
    {
        "type": "function",
        "function": {
            "name": "browser",
            "description": "Control the live browser.",
            "parameters": {"oneOf": list(_BROWSER_ACTIONS.values())},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "filesystem",
            "description": "Read, write, list, search, move, and create workspace files.",
            "parameters": {"oneOf": list(_FILESYSTEM_ACTIONS.values())},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "desktop",
            "description": "Capture the current desktop screenshot for visual inspection.",
            "parameters": {"oneOf": list(_DESKTOP_ACTIONS.values())},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "clipboard",
            "description": "Read text currently copied to the Wayland clipboard.",
            "parameters": {"oneOf": list(_CLIPBOARD_ACTIONS.values())},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "reminder",
            "description": "Schedule a one-shot desktop reminder. Use an ISO-8601 future timestamp with timezone offset.",
            "parameters": _REMINDER_SCHEMA,
        },
    },
    {
        "type": "function",
        "function": {
            "name": "terminal",
            "description": "Run a terminal command.",
            "parameters": _TERMINAL_SCHEMA,
        },
    },
    {
        "type": "function",
        "function": {
            "name": "finish",
            "description": "Complete the task and return the final response.",
            "parameters": _FINISH_SCHEMA,
        },
    },
]


def _validate_object(
    arguments: dict[str, Any],
    schema: dict[str, Any],
) -> dict[str, str] | None:
    if not isinstance(arguments, dict):
        return {"error": "tool arguments must be an object"}

    properties = schema["properties"]
    unknown = sorted(set(arguments) - set(properties))
    if unknown:
        return {"error": f"unexpected argument(s): {', '.join(unknown)}"}

    missing = [name for name in schema["required"] if name not in arguments]
    if missing:
        return {"error": f"missing required argument(s): {', '.join(missing)}"}

    for name, value in arguments.items():
        expected = properties[name].get("type")
        if expected == "string" and not isinstance(value, str):
            return {"error": f"{name} must be a string"}
        if expected == "integer":
            if not isinstance(value, int) or isinstance(value, bool):
                return {"error": f"{name} must be an integer"}

            minimum = properties[name].get("minimum")
            if minimum is not None and value < minimum:
                return {"error": f"{name} must be at least {minimum}"}

            maximum = properties[name].get("maximum")
            if maximum is not None and value > maximum:
                return {"error": f"{name} must be at most {maximum}"}

    return None


def validate(tool: str, arguments: dict[str, Any]) -> dict[str, str] | None:
    if tool == "browser":
        action = arguments.get("action") if isinstance(arguments, dict) else None
        schema = _BROWSER_ACTIONS.get(action)
        return (
            _validate_object(arguments, schema)
            if schema
            else {"error": f"unknown browser action: {action!r}"}
        )

    if tool == "filesystem":
        action = arguments.get("action") if isinstance(arguments, dict) else None
        schema = _FILESYSTEM_ACTIONS.get(action)
        return (
            _validate_object(arguments, schema)
            if schema
            else {"error": f"unknown filesystem action: {action!r}"}
        )

    if tool == "desktop":
        action = arguments.get("action") if isinstance(arguments, dict) else None
        schema = _DESKTOP_ACTIONS.get(action)
        return (
            _validate_object(arguments, schema)
            if schema
            else {"error": f"unknown desktop action: {action!r}"}
        )

    if tool == "clipboard":
        action = arguments.get("action") if isinstance(arguments, dict) else None
        schema = _CLIPBOARD_ACTIONS.get(action)
        return (
            _validate_object(arguments, schema)
            if schema
            else {"error": f"unknown clipboard action: {action!r}"}
        )

    if tool == "reminder":
        return _validate_object(arguments, _REMINDER_SCHEMA)

    if tool == "terminal":
        return _validate_object(arguments, _TERMINAL_SCHEMA)

    if tool == "finish":
        return _validate_object(arguments, _FINISH_SCHEMA)

    return {"error": f"unknown tool: {tool}"}


async def dispatch(browser: Any, tool: str, arguments: dict[str, Any]) -> Any:
    error = validate(tool, arguments)
    if error:
        return error

    try:
        if tool == "browser":
            return await browser_tool.run(browser, arguments)
        if tool == "filesystem":
            return await filesystem_tool.run(arguments)
        if tool == "desktop":
            return await desktop_tool.run(arguments)
        if tool == "clipboard":
            return await clipboard_tool.run(arguments)
        if tool == "reminder":
            return await reminder_tool.run(arguments)
        if tool == "terminal":
            return await terminal_tool.run(arguments)
    except Exception:
        logger.exception("tool dispatch failed tool=%s", tool)
        return {"error": f"tool failed: {tool}"}

    return {"error": f"unknown tool: {tool}"}
