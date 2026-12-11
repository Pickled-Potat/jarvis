from __future__ import annotations

from pathlib import Path


def session_path(name: str) -> Path:
    safe = "".join(c if c.isalnum() or c in "-_." else "_" for c in name).strip("._") or "default"
    return Path(".jarvis") / "sessions" / f"{safe}.json"
