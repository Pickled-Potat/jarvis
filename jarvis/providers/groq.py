from groq import Groq

from jarvis.config import settings
from jarvis.providers.base import ProviderResponse

client = Groq(api_key=settings.GROQ_API_KEY)


class GroqProvider:

    async def complete(self, messages, **kwargs):

        r = client.chat.completions.create(
            model=settings.GROQ_MODEL,
            temperature=kwargs.get("temperature", 0.7),
            max_completion_tokens=kwargs.get("max_tokens", 512),
            messages=messages,
        )

        return ProviderResponse(
            text=r.choices[0].message.content or "",
            provider="groq",
            model=settings.GROQ_MODEL,
        )
