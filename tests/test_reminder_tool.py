import pytest

from jarvis.tools import reminder


@pytest.mark.asyncio
async def test_reminder_rejects_past_timestamp():
    result = await reminder.run(
        {"when": "2020-01-01T12:00:00+00:00", "message": "Too late"}
    )

    assert result == {"error": "when must be in the future"}


@pytest.mark.asyncio
async def test_reminder_rejects_timestamp_without_timezone():
    result = await reminder.run(
        {"when": "2099-01-01T12:00:00", "message": "Ambiguous"}
    )

    assert "timezone offset" in result["error"]
