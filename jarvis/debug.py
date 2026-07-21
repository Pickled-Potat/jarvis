from __future__ import annotations

import logging
import os
import subprocess
import sys
from pathlib import Path
from typing import Optional

LOG_DIR = Path("logs")
LOG_FILE = LOG_DIR / "jarvis.log"


def _level_from_env(default: str = "INFO") -> int:
    level_name = os.getenv("JARVIS_LOG_LEVEL", default).upper().strip()
    return getattr(logging, level_name, logging.INFO)


def setup_logging(level: int | None = None) -> logging.Logger:
    """Configure console + file logging once for the whole project."""
    root = logging.getLogger()

    if getattr(root, "_jarvis_logging_configured", False):
        return logging.getLogger("jarvis")

    LOG_DIR.mkdir(parents=True, exist_ok=True)

    root.setLevel(level if level is not None else _level_from_env())

    fmt = logging.Formatter(
        "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%H:%M:%S",
    )

    console = logging.StreamHandler(sys.stdout)
    console.setFormatter(fmt)
    root.addHandler(console)

    file_handler = logging.FileHandler(LOG_FILE, encoding="utf-8")
    file_handler.setFormatter(fmt)
    root.addHandler(file_handler)

    logging.captureWarnings(True)

    # Less noise from chatty libraries; turn them up when debugging if needed.
    for name in ("httpx", "urllib3", "playwright", "asyncio"):
        logging.getLogger(name).setLevel(logging.WARNING)

    def _handle_exception(exc_type, exc, tb):
        root.critical("Uncaught exception", exc_info=(exc_type, exc, tb))

    sys.excepthook = _handle_exception
    root._jarvis_logging_configured = True  # type: ignore[attr-defined]
    root.info("Logging initialised | log file=%s | level=%s", LOG_FILE, logging.getLevelName(root.level))
    return logging.getLogger("jarvis")


def get_logger(name: str | None = None) -> logging.Logger:
    base = "jarvis"
    return logging.getLogger(base if not name else f"{base}.{name}")


def dump_debug_state() -> None:
    """Print a quick diagnosis bundle for debugging."""
    log = get_logger("debug")
    log.info("cwd=%s", Path.cwd())
    log.info("python=%s", sys.version.replace("\n", " "))
    log.info("executable=%s", sys.executable)
    log.info("env JARVIS_LOG_LEVEL=%s", os.getenv("JARVIS_LOG_LEVEL"))
    log.info("env JARVIS_DEBUG=%s", os.getenv("JARVIS_DEBUG"))

    try:
        status = subprocess.run(
            ["git", "status", "--short", "--branch"],
            capture_output=True,
            text=True,
            check=False,
        )
        log.info("git status:\n%s", status.stdout.strip() or "(clean)")
    except Exception as exc:  # pragma: no cover
        log.warning("Could not read git status: %s", exc)
