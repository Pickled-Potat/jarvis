from __future__ import annotations

import json
from typing import Any

from google import genai
from google.genai import types

from jarvis.config import settings
from jarvis.providers.base import ProviderResponse, ToolCall


class GeminiProvider:
    def __init__(self):
        self._client = None

    def _get_client(self):
        if self._client is None:
            if not settings.GEMINI_API_KEY:
                raise RuntimeError("Gemini API key not configured.")
            self._client = genai.Client(api_key=settings.GEMINI_API_KEY)
        return self._client

    @staticmethod
    def _tools(schemas: list[dict[str, Any]]) -> list[types.Tool]:
        declarations = []
        for schema in schemas:
            function = schema.get("function", {})
            declarations.append(
                types.FunctionDeclaration(
                    name=function["name"],
                    description=function.get("description"),
                    parametersJsonSchema=function.get("parameters", {}),
                )
            )
        return [types.Tool(functionDeclarations=declarations)]

    @staticmethod
    def _contents(
        messages: list[dict[str, Any]],
    ) -> tuple[str | None, list[types.Content]]:
        system_parts: list[str] = []
        contents: list[types.Content] = []
        call_names: dict[str, str] = {}

        for message in messages:
            role = message["role"]

            if role == "system":
                system_parts.append(str(message.get("content", "")))
                continue

            if role == "user":
                contents.append(
                    types.Content(
                        role="user",
                        parts=[types.Part(text=str(message.get("content", "")))],
                    )
                )
                continue

            if role == "assistant":
                parts = []
                if message.get("content"):
                    parts.append(types.Part(text=str(message["content"])))

                for call in message.get("tool_calls", []):
                    function = call["function"]
                    call_id = call["id"]
                    name = function["name"]
                    arguments = function.get("arguments", "{}")
                    if isinstance(arguments, str):
                        arguments = json.loads(arguments)

                    call_names[call_id] = name
                    parts.append(
                        types.Part(
                            functionCall=types.FunctionCall(
                                name=name,
                                args=arguments,
                            )
                        )
                    )

                if parts:
                    contents.append(types.Content(role="model", parts=parts))
                continue

            if role == "tool":
                call_id = message["tool_call_id"]
                name = call_names.get(call_id)
                if not name:
                    raise ValueError(f"Missing Gemini function name for tool call {call_id!r}")

                raw_response = message.get("content", "")
                try:
                    response = json.loads(raw_response)
                except (TypeError, json.JSONDecodeError):
                    response = {"result": str(raw_response)}

                contents.append(
                    types.Content(
                        role="user",
                        parts=[
                            types.Part(
                                functionResponse=types.FunctionResponse(
                                    name=name,
                                    response=response,
                                )
                            )
                        ],
                    )
                )
                continue

            raise ValueError(f"Unsupported message role: {role!r}")

        return "\n\n".join(system_parts) or None, contents

    async def complete(self, messages, **kwargs):
        system_instruction, contents = self._contents(messages)
        schemas = kwargs.get("tools") or []

        config = types.GenerateContentConfig(
            systemInstruction=system_instruction,
            temperature=kwargs.get("temperature", 0.7),
            maxOutputTokens=kwargs.get("max_tokens", 512),
            tools=self._tools(schemas) if schemas else None,
            automaticFunctionCalling=types.AutomaticFunctionCallingConfig(
                disable=True
            ),
        )

        response = self._get_client().models.generate_content(
            model=settings.GEMINI_MODEL,
            contents=contents,
            config=config,
        )

        candidate = response.candidates[0] if response.candidates else None
        parts = candidate.content.parts if candidate and candidate.content else []

        tool_calls = [
            ToolCall(
                id=None,
                tool=part.function_call.name,
                arguments=dict(part.function_call.args or {}),
            )
            for part in parts
            if part.function_call
        ]

        text = "".join(part.text or "" for part in parts if part.text)
        usage = getattr(response, "usage_metadata", None)

        return ProviderResponse(
            text=text,
            provider="gemini",
            model=settings.GEMINI_MODEL,
            tool_calls=tool_calls,
            input_tokens=getattr(usage, "prompt_token_count", None),
            output_tokens=getattr(usage, "candidates_token_count", None),
            finish_reason=(
                getattr(candidate, "finish_reason", None) if candidate else None
            ),
            raw=response.model_dump(),
        )
