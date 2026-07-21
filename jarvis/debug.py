from __future__ import annotations

import functools
import logging
import logging.handlers
import os
import sys
import time
from pathlib import Path

LOG_DIR = Path("logs")
LOG_DIR.mkdir(exist_ok=True)

LOG_FILE = LOG_DIR / "jarvis.log"


def setup_logging():
    root = logging.getLogger()

    if getattr(root, "_jarvis_ready", False):
        return

    root.setLevel(getattr(logging, os.getenv("JARVIS_LOG_LEVEL", "INFO").upper(), logging.INFO))

    fmt = logging.Formatter(
        "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        "%H:%M:%S",
    )

    console = logging.StreamHandler(sys.stdout)
    console.setFormatter(fmt)

    file = logging.handlers.RotatingFileHandler(
        LOG_FILE,
        maxBytes=5 * 1024 * 1024,
        backupCount=5,
        encoding="utf-8",
    )
    file.setFormatter(fmt)

    root.handlers.clear()
    root.addHandler(console)
    root.addHandler(file)

    logging.captureWarnings(True)

    for noisy in (
        "httpx",
        "httpcore",
        "urllib3",
        "playwright",
        "asyncio",
    ):
        logging.getLogger(noisy).setLevel(logging.WARNING)

    def handle(exc_type, exc, tb):
        root.critical("Uncaught exception", exc_info=(exc_type, exc, tb))

    sys.excepthook = handle

    root._jarvis_ready = True

    root.info("=" * 80)
    root.info("Jarvis logging started")
    root.info("Python: %s", sys.version.split()[0])
    root.info("Executable: %s", sys.executable)
    root.info("Working directory: %s", Path.cwd())
    root.info("=" * 80)


def get_logger(name=None):
    return logging.getLogger("jarvis" if name is None else f"jarvis.{name}")


def timed(name=None):
    def deco(fn):

        logger = get_logger(fn.__module__)

        if hasattr(fn, "__await__"):

            @functools.wraps(fn)
            async def wrapper(*args, **kwargs):
                start = time.perf_counter()
                logger.info("START %s", name or fn.__name__)
                try:
                    result = await fn(*args, **kwargs)
                    return result
                except Exception:
                    logger.exception("FAILED %s", name or fn.__name__)
                    raise
                finally:
                    logger.info(
                        "END %s %.3fs",
                        name or fn.__name__,
                        time.perf_counter() - start,
                    )

            return wrapper

        @functools.wraps(fn)
        def wrapper(*args, **kwargs):
            start = time.perf_counter()
            logger.info("START %s", name or fn.__name__)
            try:
                result = fn(*args, **kwargs)
                return result
            except Exception:
                logger.exception("FAILED %s", name or fn.__name__)
                raise
            finally:
                logger.info(
                    "END %s %.3fs",
                    name or fn.__name__,
                    time.perf_counter() - start,
                )

        return wrapper

    return deco


def log_provider(provider, model):
    get_logger("provider").info(
        "Provider=%s Model=%s",
        provider,
        model,
    )


def log_tool(tool, args):
    get_logger("tool").info(
        "Tool=%s Args=%s",
        tool,
        args,
    )


def log_browser(action, extra=""):
    get_logger("browser").info(
        "%s %s",
        action,
        extra,
    )


def log_memory(event):
    get_logger("memory").info(event)


def log_agent(event):
    get_logger("agent").info(event)
