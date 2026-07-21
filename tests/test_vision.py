from types import SimpleNamespace

import pytest

from jarvis.vision import GeminiVision, VisionResult


class FakeModels:
    def __init__(self):
        self.request = None

    def generate_content(self, **kwargs):
        self.request = kwargs
        return SimpleNamespace(text="The page shows a successful deployment.")


@pytest.mark.asyncio
async def test_gemini_vision_sends_png_bytes_and_context():
    models = FakeModels()
    vision = GeminiVision(client=SimpleNamespace(models=models))

    result = await vision.describe(b"png-data", context="Check deployment status")

    assert result == VisionResult("The page shows a successful deployment.")
    parts = models.request["contents"][0].parts
    assert "Check deployment status" in parts[0].text
    assert models.request["config"].temperature == 0


@pytest.mark.asyncio
async def test_gemini_vision_rejects_empty_image():
    with pytest.raises(ValueError, match="empty image"):
        await GeminiVision(client=SimpleNamespace(models=None)).describe(b"")
