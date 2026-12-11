from __future__ import annotations


def should_retry(status: str, retries_used: int, max_retries: int = 2) -> bool:
    status = status.strip().lower()

    if status == "ambiguous":
        return False
    if status == "failure" and retries_used < max_retries:
        return True
    return False


def retry_decision(status: str, retries_used: int, max_retries: int = 2) -> dict:
    status = status.strip().lower()

    if status == "success":
        return {"action": "advance", "retry": False}
    if status == "ambiguous":
        return {"action": "review", "retry": False}
    if status == "failure" and retries_used < max_retries:
        return {"action": "retry", "retry": True}
    return {"action": "review", "retry": False}
