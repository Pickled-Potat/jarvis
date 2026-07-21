import json
from types import SimpleNamespace

import pytest

from jarvis.providers.gemini import GeminiProvider


class FakeModels:
    def __init__(self, response):
        self.response = response
        self.request = None

    def generate_content(self, **kwargs):
        self.request = kwargs
        return self.response


def _response(*parts):
    return SimpleNamespace(
        candidates=[
            SimpleNamespace(
                content=SimpleNamespace(parts=list(parts)),
                finish_reason="STOP",
            )
        ],
        usage_metadata=SimpleNamespace(
            prompt_token_count=12,
            candidates_token_count=4,
        ),
        model_dump=lambda: {"ok": True},
    )


@pytest.mark.asyncio
async def test_gemini_passes_tools_and_normalizes_function_calls(monkeypatch):
    from google.genai import types

    models = FakeModels(
        _response(
            types.Part(
                functionCall=types.FunctionCall(
                    name="finish",
                    args={"response": "Done."},
                )
            )
        )
    )
    provider = GeminiProvider()
    monkeypatch.setattr(
        provider,
        "_get_client",
        lambda: SimpleNamespace(models=models),
    )

    result = await provider.complete(
        [{"role": "system", "content": "Be useful."},
         {"role": "user", "content": "Finish this."}],
        temperature=0,
        max_tokens=99,
        tools=[{
            "type": "function",
            "function": {
                "name": "finish",
                "description": "Finish.",
                "parameters": {
                    "type": "object",
                    "properties": {"response": {"type": "string"}},
                    "required": ["response"],
                },
            },
        }],
    )

    assert result.tool_calls[0].tool == "finish"
    assert result.tool_calls[0].arguments == {"response": "Done."}
    assert models.request["config"].tools[0].function_declarations[0].name == "finish"
    assert models.request["config"].system_instruction == "Be useful."


def test_gemini_translates_tool_results():
    system, contents = GeminiProvider._contents([
        {"role": "system", "content": "Rules."},
        {"role": "user", "content": "Run pwd."},
        {
            "role": "assistant",
            "content": "",
            "tool_calls": [{
                "id": "call-1",
                "type": "function",
                "function": {"name": "terminal", "arguments": '{"command":"pwd"}'},
            }],
        },
        {
            "role": "tool",
            "tool_call_id": "call-1",
            "content": json.dumps({"stdout": "/tmp"}),
        },
    ])

    assert system == "Rules."
    assert contents[1].role == "model"
    assert contents[1].parts[0].function_call.name == "terminal"
    assert contents[2].role == "user"
    assert contents[2].parts[0].function_response.name == "terminal"
    assert contents[2].parts[0].function_response.response == {"stdout": "/tmp"}
