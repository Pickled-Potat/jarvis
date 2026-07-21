"""Tool schemas for native tool calling."""

TOOL_SCHEMAS = [
    {
        "type": "function",
        "function": {
            "name": "browser",
            "description": (
                "Control a live browser. "
                "Use youtube_search for video/music tasks. "
                "Use search_open_first when the first result is likely enough. "
                "Use open_first_result on the current page when you already have a results page. "
                "Prefer click_text, type, press, back, forward, reload, read, and state to continue on the current page instead of re-searching. "
                "Use dismiss_popups if a cookie or consent banner blocks interaction."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "action": {
                        "type": "string",
                        "enum": [
                            "open",
                            "search",
                            "search_open_first",
                            "youtube_search",
                            "open_first_result",
                            "click",
                            "click_text",
                            "type",
                            "press",
                            "wait",
                            "back",
                            "forward",
                            "reload",
                            "read",
                            "state",
                            "dismiss_popups",
                            "screenshot",
                        ],
                    },
                    "url": {"type": "string"},
                    "query": {"type": "string"},
                    "selector": {"type": "string"},
                    "text": {"type": "string"},
                    "key": {"type": "string"},
                    "ms": {"type": "integer"},
                    "path": {"type": "string"},
                },
                "required": ["action"],
                "additionalProperties": True,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "terminal",
            "description": "Run a terminal command.",
            "parameters": {
                "type": "object",
                "properties": {
                    "command": {"type": "string"},
                    "confirmed": {"type": "boolean"},
                },
                "required": ["command"],
                "additionalProperties": True,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "filesystem",
            "description": "Read, write, list, search, move and create files.",
            "parameters": {
                "type": "object",
                "properties": {
                    "action":{"type":"string"},
                    "path":{"type":"string"},
                    "content":{"type":"string"},
                    "query":{"type":"string"},
                    "src":{"type":"string"},
                    "dst":{"type":"string"}
                },
                "required":["action"],
                "additionalProperties":True
            }
        }
    }
]
