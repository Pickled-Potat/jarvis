import asyncio
import json
import re

from jarvis.providers.manager import get_planner

SHELL_HINTS = (
    "ls","pwd","cat","grep","head","tail",
    "df","free","ps","uname","journalctl",
    "systemctl","ip ","whoami","mkdir",
    "touch","rm","cp","mv","find",
    "git ","python ","pip ",
)

BROWSER_HINTS = (
    "open ",
    "go to ",
    "visit ",
    "search ",
)

def _extract_json(text):
    m = re.search(r"\{.*\}", text, re.DOTALL)
    if not m:
        return None
    try:
        return json.loads(m.group(0))
    except Exception:
        return None

def decide_action(message: str):

    msg = message.lower().strip()

    if msg.startswith(SHELL_HINTS):
        return {
            "type":"tool",
            "tool":"terminal",
            "arguments":{
                "command":message,
                "confirmed":False,
            },
        }

    if msg.startswith(BROWSER_HINTS):
        return {
            "type":"tool",
            "tool":"browser",
            "arguments":{
                "query":message,
            },
        }

    async def run():
        result = await get_planner().complete(
            [
                {
                    "role":"system",
                    "content":"""
Return ONLY JSON.

{"type":"chat"}

or

{"type":"tool","tool":"terminal","arguments":{"command":"...","confirmed":false}}

or

{"type":"tool","tool":"browser","arguments":{
"action":"open",
"url":"https://..."
}}

or

{"type":"tool","tool":"browser","arguments":{
"action":"search",
"engine":"google",
"query":"..."
}}
"""
                },
                {
                    "role":"user",
                    "content":message,
                },
            ],
            temperature=0,
            max_tokens=128,
        )

        return result.text

    raw = asyncio.run(run())

    parsed = _extract_json(raw)

    if parsed is None:
        return {"type":"chat"}

    return parsed
