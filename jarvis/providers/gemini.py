from google import genai

from jarvis.config import settings
from jarvis.providers.base import ProviderResponse


class GeminiProvider:

    def __init__(self):
        self._client = None

    def _get_client(self):
        if self._client is None:
            if not settings.GEMINI_API_KEY:
                raise RuntimeError("Gemini API key not configured.")
            self._client = genai.Client(api_key=settings.GEMINI_API_KEY)
        return self._client

    async def complete(self, messages, **kwargs):

        prompt = "\n".join(
            f"{m['role']}: {m['content']}"
            for m in messages
        )

        r = self._get_client().models.generate_content(
            model=settings.GEMINI_MODEL,
            contents=prompt,
        )

        return ProviderResponse(
            text=r.text,
            provider="gemini",
            model=settings.GEMINI_MODEL,
        )
