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


async def test_terminal_blocks_dangerous_command_by_default():
    result = await run({"command": "rm -rf ~/tmp-test"})

    assert result["error"].startswith("command blocked as potentially destructive")


async def test_terminal_allows_dangerous_command_when_explicitly_enabled():
    result = await run(
        {
            "command": f'{sys.executable} -c "print(\'allowed\')" > /tmp/jarvis-terminal-test.txt',
            "allow_dangerous": True,
            "timeout_seconds": 10,
        }
    )

    assert result["exit_code"] == 0


async def test_terminal_rejects_non_boolean_allow_dangerous():
    result = await run({"command": "echo ok", "allow_dangerous": "yes"})

    assert result == {
        "error": "terminal.allow_dangerous must be a boolean"
    }
