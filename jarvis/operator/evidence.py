from __future__ import annotations

import json
from datetime import datetime, UTC
from pathlib import Path


def _safe_label(step_label: str) -> str:
    cleaned = "".join(c if c.isalnum() or c in "-_." else "_" for c in step_label)
    cleaned = cleaned.strip("._") or "step"
    return cleaned


def screenshot_path(task_id: str, step_index: int, step_label: str) -> Path:
    return Path("evidence") / task_id / f"{step_index:03d}_{_safe_label(step_label)}.png"


def metadata_path(task_id: str) -> Path:
    return Path("evidence") / task_id / "metadata.json"


def append_metadata(task_id: str, record: dict) -> None:
    path = metadata_path(task_id)
    path.parent.mkdir(parents=True, exist_ok=True)

    items = []
    if path.exists():
        try:
            items = json.loads(path.read_text())
        except Exception:
            items = []

    items.append({
        **record,
        "timestamp": datetime.now(UTC).isoformat(),
    })
    path.write_text(json.dumps(items, indent=2))
