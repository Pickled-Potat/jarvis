def route_intent(message: str) -> str:
    message = message.lower()

    if any(word in message for word in ["open", "launch", "run "]):
        return "tool"
    if any(word in message for word in ["code", "python", "bug", "error", "fix"]):
        return "code"
    return "chat"
