"""One-shot desktop reminders scheduled through the user systemd manager."""

from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from typing import Any
from uuid import uuid4


def _validate_when(value: str) -> str | None:
    try:
        when = datetime.fromisoformat(value)
    except ValueError:
        return "when must be an ISO-8601 timestamp"

    if when.tzinfo is None:
        return "when must include a timezone offset, e.g. 2026-07-21T19:00:00+01:00"
    if when <= datetime.now(timezone.utc):
        return "when must be in the future"
    return None


async def run(arguments: dict[str, Any]) -> dict[str, Any]:
    when = arguments.get("when")
    message = arguments.get("message")

    if not isinstance(when, str):
        return {"error": "reminder.when must be a string"}
    if not isinstance(message, str) or not message.strip():
        return {"error": "reminder.message must be a non-empty string"}

    error = _validate_when(when)
    if error:
        return {"error": error}

    unit = f"jarvis-reminder-{uuid4().hex}"
    try:
        process = await asyncio.create_subprocess_exec(
            "systemd-run",
            "--user",
            f"--unit={unit}",
            f"--on-calendar={when}",
            "--property=Type=oneshot",
            "/usr/bin/notify-send",
            "--app-name=Jarvis",
            "--urgency=normal",
            "Jarvis reminder",
            message.strip(),
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        stdout, stderr = await process.communicate()
    except FileNotFoundError:
        return {"error": "reminders require systemd-run and notify-send"}

    if process.returncode != 0:
        return {
            "error": "reminder scheduling failed",
            "details": stderr.decode(errors="replace").strip()
            or stdout.decode(errors="replace").strip(),
        }

    return {
        "status": "scheduled",
        "when": when,
        "message": message.strip(),
        "unit": unit,
    }
