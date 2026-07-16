import json
import re

from groq import Groq

from jarvis.config import settings

client = Groq(api_key=settings.GROQ_API_KEY)


SHELL_HINTS = (
    "ls","pwd","cat","grep","head","tail",
    "df","free","ps","uname","journalctl",
    "systemctl","ip ","whoami","mkdir",
    "touch","rm","cp","mv","find",
    "git ","python ","pip ",
)


def _extract_json(text: str):
    m = re.search(r"\{.*\}", text, re.DOTALL)
    if not m:
        return None

    try:
        return json.loads(m.group(0))
    except Exception:
        return None


def decide_action(message: str):

    msg = message.lower().strip()

    # instant path
    if msg.startswith(SHELL_HINTS):
        return {
            "type":"tool",
            "tool":"terminal",
            "arguments":{
                "command":message,
                "confirmed":False
            }
        }

    completion = client.chat.completions.create(
        model=settings.GROQ_MODEL,
        temperature=0,
        response_format={"type":"json_object"},
        messages=[
            {
                "role":"system",
                "content":"""
You are Jarvis's planner.

Return ONLY JSON.

Examples:

{"type":"chat"}

{"type":"tool","tool":"terminal","arguments":{"command":"ls","confirmed":false}}
"""
            },
            {
                "role":"user",
                "content":message
            }
        ]
    )

    raw = completion.choices[0].message.content

    parsed = _extract_json(raw)

    if parsed is None:
        return {"type":"chat"}

    return parsed
