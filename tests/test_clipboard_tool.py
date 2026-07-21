import pytest

from jarvis.tools import clipboard


@pytest.mark.asyncio
async def test_clipboard_read_returns_text(monkeypatch):
    async def fake_read():
        return 0, b"copied text", ""

    monkeypatch.setattr(clipboard, "_read", fake_read)

    assert await clipboard.run({"action": "read"}) == {
        "text": "copied text",
        "truncated": False,
    }


@pytest.mark.asyncio
async def test_clipboard_read_truncates_long_text(monkeypatch):
    async def fake_read():
        return 0, b"x" * (clipboard.MAX_CHARS + 1), ""

    monkeypatch.setattr(clipboard, "_read", fake_read)

    result = await clipboard.run({"action": "read"})

    assert result["text"] == "x" * clipboard.MAX_CHARS
    assert result["truncated"] is True
