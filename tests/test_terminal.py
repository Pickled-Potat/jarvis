import sys

from jarvis.tools.terminal import run


async def test_terminal_runs_command_and_returns_output():
    result = await run(
        {
            "command": f'{sys.executable} -c "print(\'jarvis-ok\')"',
            "timeout_seconds": 10,
        }
    )

    assert result["exit_code"] == 0
    assert result["stdout"].strip() == "jarvis-ok"
    assert result["stderr"] == ""


async def test_terminal_rejects_invalid_timeout():
    result = await run({"command": "echo ignored", "timeout_seconds": 0})

    assert result == {
        "error": "terminal.timeout_seconds must be an integer from 1 to 300"
    }
