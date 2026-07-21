import pytest

from jarvis.tools import desktop


@pytest.mark.asyncio
async def test_desktop_screenshot_returns_bytes_and_removes_temp_file(monkeypatch):
    captured_paths = []

    async def fake_capture(output):
        captured_paths.append(output)
        output.write_bytes(b"png-bytes")
        return 0, ""

    monkeypatch.setattr(desktop, "_capture", fake_capture)

    result = await desktop.run({"action": "screenshot"})

    assert result == {"source": "desktop", "image_bytes": b"png-bytes"}
    assert len(captured_paths) == 1
    assert not captured_paths[0].exists()


@pytest.mark.asyncio
async def test_desktop_screenshot_returns_capture_error(monkeypatch):
    async def fake_capture(output):
        return 1, "permission denied"

    monkeypatch.setattr(desktop, "_capture", fake_capture)

    result = await desktop.run({"action": "screenshot"})

    assert result == {
        "error": "desktop screenshot failed",
        "details": "permission denied",
    }
