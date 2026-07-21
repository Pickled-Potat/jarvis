from __future__ import annotations

from types import SimpleNamespace

from google import genai
from google.genai import types

from jarvis.config import settings
from jarvis.vision.vision import VisionResult

_PROMPT = """Describe this image accurately and concisely for another assistant
that must continue a task. Include visible text, controls, errors, and state
relevant to the supplied context. Do not invent details."""


class GeminiVision:
    def __init__(self, client=None):
        self._client = client

    def _get_client(self):
        if self._client is None:
            if not settings.GEMINI_API_KEY:
                raise RuntimeError("Gemini API key not configured.")
            self._client = genai.Client(api_key=settings.GEMINI_API_KEY)
        return self._client

    async def describe(
        self,
        image: bytes,
        context: str | None = None,
    ) -> VisionResult:
        if not image:
            raise ValueError("cannot describe an empty image")

        prompt = _PROMPT
        if context:
            prompt += f"\n\nTask context:\n{context}"

        response = self._get_client().models.generate_content(
            model=settings.GEMINI_MODEL,
            contents=[
                types.Content(
                    role="user",
                    parts=[
                        types.Part(text=prompt),
                        types.Part.from_bytes(data=image, mime_type="image/png"),
                    ],
                )
            ],
            config=types.GenerateContentConfig(
                temperature=0,
                maxOutputTokens=500,
            ),
        )

        text = (getattr(response, "text", None) or "").strip()
        if not text:
            candidates = getattr(response, "candidates", []) or []
            parts = (
                getattr(getattr(candidates[0], "content", None), "parts", [])
                if candidates
                else []
            )
            text = "".join(
                getattr(part, "text", "") or ""
                for part in parts
            ).strip()

        if not text:
            raise RuntimeError("Gemini returned no image description")

        return VisionResult(description=text)
