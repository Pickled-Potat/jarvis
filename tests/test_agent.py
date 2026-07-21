from pathlib import Path


def test_agent_exposes_respond_entrypoint():
    source = Path("jarvis/agent/loop.py").read_text()

    assert "async def respond(" in source
