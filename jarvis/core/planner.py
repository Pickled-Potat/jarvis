import json
import re

from jarvis.models.ollama import chat

SHELL_HINTS = (
    "ls", "pwd", "cat", "grep", "head", "tail", "df", "free", "ps",
    "uname", "journalctl", "systemctl", "ip ", "whoami", "mkdir", "touch",
    "rm", "cp", "mv", "find", "git ", "python ", "pip ",
)

def _extract_json(text: str) -> dict | None:
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if not match:
        return None
    try:
        return json.loads(match.group(0))
    except Exception:
        return None

def decide_action(message: str) -> dict:
    msg = message.strip().lower()

    # Fast deterministic path for obvious shell commands.
    if msg.startswith(SHELL_HINTS):
        return {
            "type": "tool",
            "tool": "terminal",
            "arguments": {"command": message, "confirmed": False},
        }

    prompt = f"""
You are the Jarvis planner.

Return ONLY valid JSON and nothing else.

If the user needs the terminal, return:
{{"type":"tool","tool":"terminal","arguments":{{"command":"...","confirmed":false}}}}

If no tool is needed, return:
{{"type":"chat","response":"..."}} 

Rules:
- Use terminal for shell commands, file inspection, git, and simple local OS actions.
- Use chat for normal conversation.
- Do not add markdown, code fences, or extra text.

User message:
{message}
""".strip()

    raw = chat(prompt)
    parsed = _extract_json(raw)
    if parsed is None:
        return {"type": "chat", "response": raw}

    if parsed.get("type") == "tool" and parsed.get("tool") == "terminal":
        args = parsed.get("arguments") or {}
        if "command" not in args:
            args["command"] = message
        if "confirmed" not in args:
            args["confirmed"] = False
        return {"type": "tool", "tool": "terminal", "arguments": args}

    if parsed.get("type") == "chat":
        return {"type": "chat", "response": parsed.get("response", "")}

    return {"type": "chat", "response": raw}
