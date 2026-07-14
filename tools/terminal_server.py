#!/usr/bin/env python3

import subprocess
import sys
import json
from tools.action_logger import log_action
# Commands safe to run without asking — read-only diagnostics only
AUTO_APPROVED_PREFIXES = [
    "journalctl", "dmesg", "systemctl status", "systemctl list-units",
    "lspci", "lsusb", "ip addr", "ip link", "nmcli device", "df -h",
    "free -h", "uptime", "uname", "pacman -Q", "pacman -Qi", "pacman -Ss",
    "ls", "cat", "grep", "tail", "head", "ps aux", "top -bn1",
]


def is_auto_approved(command: str) -> bool:
    return any(command.strip().startswith(prefix) for prefix in AUTO_APPROVED_PREFIXES)


def run_command(command: str, confirmed: bool = False):
    if not is_auto_approved(command) and not confirmed:
        return {"status": "needs_confirmation", "command": command}

    try:
        result = subprocess.run(
            command,
            shell=True,
            capture_output=True,
            text=True,
            timeout=30,
        )

        output = (
            result.stdout[-4000:] +
            result.stderr[-1000:]
        )

        log_action(
            "terminal",
            {"command": command},
            output,
            result.returncode == 0,
        )

        return {
            "status": "ok",
            "output": output,
            "returncode": result.returncode,
        }

    except Exception as e:
        log_action(
            "terminal",
            {"command": command},
            None,
            False,
            str(e),
        )

        return {
            "status": "error",
            "error": str(e),
        }


if __name__ == "__main__":
    # Minimal stdio MCP loop — read JSON requests, write JSON responses
    for line in sys.stdin:
        req = json.loads(line)
        result = run_command(
            req.get("command", ""),
            req.get("confirmed", False),
        )
        print(json.dumps(result))
        sys.stdout.flush()
