"""Desktop capture tool backed by Spectacle on KDE/Wayland."""

from __future__ import annotations

import asyncio
import os
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Any


async def _capture(output: Path) -> tuple[int, str]:
    process = await asyncio.create_subprocess_exec(
        "spectacle",
        "--background",
        "--nonotify",
        "--fullscreen",
        "--output",
        str(output),
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    _, stderr = await process.communicate()
    return process.returncode, stderr.decode(errors="replace").strip()


async def run(arguments: dict[str, Any]) -> dict[str, Any]:
    if arguments["action"] != "screenshot":
        return {"error": f"unknown desktop action: {arguments['action']!r}"}

    temporary = NamedTemporaryFile(suffix=".png", delete=False)
    output = Path(temporary.name)
    temporary.close()

    try:
        exit_code, stderr = await _capture(output)
        if exit_code != 0:
            return {
                "error": "desktop screenshot failed",
                "details": stderr or f"Spectacle exited with code {exit_code}",
            }

        image = output.read_bytes() if output.exists() else b""
        if not image:
            return {"error": "desktop screenshot produced no image"}

        return {
            "source": "desktop",
            "image_bytes": image,
        }
    except FileNotFoundError:
        return {"error": "desktop screenshot requires the Spectacle command"}
    except OSError as exc:
        return {"error": f"desktop screenshot failed: {exc}"}
    finally:
        try:
            os.unlink(output)
        except FileNotFoundError:
            pass
