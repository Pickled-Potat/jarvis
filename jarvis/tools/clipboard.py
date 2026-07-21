"""Wayland clipboard tool."""

from __future__ import annotations

import asyncio
from typing import Any

MAX_CHARS = 12_000


async def _read() -> tuple[int, bytes, str]:
    process = await asyncio.create_subprocess_exec(
        "wl-paste",
        "--no-newline",
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    stdout, stderr = await process.communicate()
    return process.returncode, stdout, stderr.decode(errors="replace").strip()


async def run(arguments: dict[str, Any]) -> dict[str, Any]:
    if arguments["action"] != "read":
        return {"error": f"unknown clipboard action: {arguments['action']!r}"}

    try:
        code, stdout, stderr = await _read()
    except FileNotFoundError:
        return {"error": "clipboard reading requires wl-paste (install wl-clipboard)"}
    except OSError as exc:
        return {"error": f"clipboard read failed: {exc}"}

    if code != 0:
        return {"error": "clipboard read failed", "details": stderr or f"wl-paste exited with code {code}"}

    text = stdout.decode(errors="replace")
    truncated = len(text) > MAX_CHARS
    return {"text": text[:MAX_CHARS], "truncated": truncated}
