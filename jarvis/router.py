def route(message: str) -> str:
    msg = message.lower().strip()

    terminal_prefixes = [
        "ls",
        "pwd",
        "cat",
        "grep",
        "head",
        "tail",
        "df",
        "free",
        "ps",
        "uname",
        "journalctl",
        "systemctl",
    ]

    if any(msg.startswith(x) for x in terminal_prefixes):
        return "terminal"

    return "chat"
