from __future__ import annotations

import json

from groq import BadRequestError, Groq

from jarvis.config import settings
from jarvis.providers.base import ProviderResponse, ToolCall

client = Groq(api_key=settings.GROQ_API_KEY, max_retries=0)


class GroqProvider:
    def _complete_with_model(self, model: str, messages, **kwargs):
        request = {
            "model": model,
            "messages": messages,
            "temperature": kwargs.get("temperature", 0.7),
            "max_completion_tokens": kwargs.get("max_tokens", 512),
        }

        if kwargs.get("tools"):
            request["tools"] = kwargs["tools"]
            request["tool_choice"] = kwargs.get("tool_choice", "auto")

        response = client.chat.completions.create(**request)
        message = response.choices[0].message

        tool_calls = []
        for call in getattr(message, "tool_calls", None) or []:
            raw_args = call.function.arguments
            if isinstance(raw_args, str):
                try:
                    parsed_args = json.loads(raw_args)
                except Exception:
                    parsed_args = {"raw": raw_args}
            elif isinstance(raw_args, dict):
                parsed_args = raw_args
            else:
                parsed_args = {"raw": raw_args}

            tool_calls.append(
                ToolCall(
                    id=getattr(call, "id", None),
                    tool=call.function.name,
                    arguments=parsed_args,
                )
            )

        usage = getattr(response, "usage", None)

        return ProviderResponse(
            text=message.content or "",
            provider="groq",
            model=model,
            tool_calls=tool_calls,
            input_tokens=getattr(usage, "prompt_tokens", None),
            output_tokens=getattr(usage, "completion_tokens", None),
            finish_reason=response.choices[0].finish_reason,
            raw=response.model_dump(),
        )

    async def complete(self, messages, **kwargs):
        primary = settings.GROQ_MODEL
        fallback = settings.GROQ_FALLBACK_MODEL

        try:
            return self._complete_with_model(primary, messages, **kwargs)
        except Exception as exc:
            if not fallback or fallback == primary:
                raise
            return self._complete_with_model(fallback, messages, **kwargs)
