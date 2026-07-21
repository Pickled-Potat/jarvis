import json
import re

from jarvis.providers.manager import get_planner

SHELL_HINTS=(
    "ls","pwd","cat","grep","head","tail","df","free","ps",
    "uname","journalctl","systemctl","ip ","whoami","mkdir",
    "touch","rm","cp","mv","find","git ","python ","pip "
)

async def decide_action(message:str):

    msg=message.lower().strip()

    if msg.startswith(SHELL_HINTS):
        return {
            "type":"tool",
            "tool":"terminal",
            "arguments":{
                "command":message,
                "confirmed":False,
            },
        }

    result=await get_planner().complete([
        {
            "role":"system",
            "content":"""
Return ONLY JSON.

Chat:
{"type":"chat"}

Terminal:
{"type":"tool","tool":"terminal","arguments":{"command":"...","confirmed":false}}

Open website:
{"type":"tool","tool":"browser","arguments":{"action":"open","url":"https://..."}}

Search:
{"type":"tool","tool":"browser","arguments":{"action":"search","query":"..."}}
"""
        },
        {
            "role":"user",
            "content":message,
        }
    ],temperature=0)

    text=result.text

    m=re.search(r"\{.*\}",text,re.S)

    if not m:
        return {"type":"chat"}

    try:
        return json.loads(m.group())
    except Exception:
        return {"type":"chat"}
