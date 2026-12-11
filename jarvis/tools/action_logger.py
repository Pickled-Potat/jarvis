import json
import time
from pathlib import Path

LOG_PATH = Path.home() / "jarvis" / "logs" / "actions.jsonl"
LOG_PATH.parent.mkdir(parents=True, exist_ok=True)

def log_action(tool_name: str, input_data: dict, output_data, success: bool, error: str = None):
    """Append a single action record. Called by every tool wrapper."""
    record = {
        "timestamp": time.time(),
        "tool": tool_name,
        "input": input_data,
        "output": str(output_data)[:2000],
        "success": success,
        "error": error,
    }
    with open(LOG_PATH, "a") as f:
        f.write(json.dumps(record) + "\n")
