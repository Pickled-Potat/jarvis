from __future__ import annotations

import asyncio
import os
import re
import signal
from pathlib import Path
from typing import Any

DEFAULT_CWD = Path.home()
DEFAULT_TIMEOUT_SECONDS = 60
MAX_OUTPUT_CHARS = 12_000

_DANGEROUS_PATTERNS = [
    r"(^|\s)rm(\s|$)",
    r"(^|\s)mv(\s|$)",
    r"(^|\s)cp(\s|$)",
    r"(^|\s)dd(\s|$)",
    r"(^|\s)mkfs(\.|\s|$)",
    r"(^|\s)fdisk(\s|$)",
    r"(^|\s)parted(\s|$)",
    r"(^|\s)chmod(\s|$)",
    r"(^|\s)chown(\s|$)",
    r"(^|\s)sudo(\s|$)",
    r">",
    r">>",
]
_DANGEROUS_RE = re.compile("|".join(f"(?:{p})" for p in _DANGEROUS_PATTERNS), re.IGNORECASE)


def _truncate(text: str) -> str:
    if len(text) <= MAX_OUTPUT_CHARS:
        return text
    return text[:MAX_OUTPUT_CHARS] + "\n[output truncated]"


def _is_dangerous(command: str) -> bool:
    return bool(_DANGEROUS_RE.search(command))


async def run(arguments: dict[str, Any]) -> dict[str, Any]:
    command = arguments.get("command")
    if not isinstance(command, str) or not command.strip():
        return {"error": "terminal.command must be a non-empty string"}

    timeout = arguments.get("timeout_seconds", DEFAULT_TIMEOUT_SECONDS)
    if not isinstance(timeout, int) or not 1 <= timeout <= 300:
        return {"error": "terminal.timeout_seconds must be an integer from 1 to 300"}

    allow_dangerous = arguments.get("allow_dangerous", False)
    if not isinstance(allow_dangerous, bool):
        return {"error": "terminal.allow_dangerous must be a boolean"}

    cwd_value = arguments.get("cwd")
    cwd = Path(cwd_value).expanduser().resolve() if cwd_value else DEFAULT_CWD
    if not cwd.is_dir():
        return {"error": f"working directory does not exist: {cwd}"}

    if _is_dangerous(command) and not allow_dangerous:
        return {
            "error": (
                "command blocked as potentially destructive; "
                "retry with allow_dangerous=true only when intentional"
            ),
            "command": command,
            "cwd": str(cwd),
        }

    process = await asyncio.create_subprocess_shell(
        command,
        cwd=str(cwd),
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
        start_new_session=True,
    )

    try:
        stdout, stderr = await asyncio.wait_for(process.communicate(), timeout=timeout)
    except TimeoutError:
        os.killpg(process.pid, signal.SIGTERM)
        try:
            await asyncio.wait_for(process.wait(), timeout=3)
        except TimeoutError:
            os.killpg(process.pid, signal.SIGKILL)
            await process.wait()
        return {
            "error": f"command timed out after {timeout} seconds",
            "command": command,
            "cwd": str(cwd),
        }

    return {
        "command": command,
        "cwd": str(cwd),
        "exit_code": process.returncode,
        "stdout": _truncate(stdout.decode(errors="replace")),
        "stderr": _truncate(stderr.decode(errors="replace")),
    }
