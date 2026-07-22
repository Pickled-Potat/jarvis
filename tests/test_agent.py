import pytest
from jarvis.providers.base import ProviderResponse, ToolCall


class ScriptedProvider:
    def __init__(self, responses):
        self.responses = iter(responses)

    async def complete(self, messages, **kwargs):
        return next(self.responses)


async def test_finish_tool_returns_its_response(monkeypatch):
    from jarvis.agent import loop

    provider = ScriptedProvider([
        ProviderResponse(
            tool_calls=[
                ToolCall(
                    id="finish-1",
                    tool="finish",
                    arguments={"response": "Done."},
                )
            ]
        )
    ])
    result = await loop.respond("Say done", chat=provider)

    assert result["response"] == "Done."
    assert result["tool_trace"] == []


async def test_text_without_finish_is_corrected_until_finish(monkeypatch):
    from jarvis.agent import loop

    provider = ScriptedProvider([
        ProviderResponse(text="I forgot to call finish."),
        ProviderResponse(
            tool_calls=[
                ToolCall(
                    id="done",
                    tool="finish",
                    arguments={"response": "Completed explicitly."},
                )
            ]
        ),
    ])

    result = await loop.respond("Say hello", chat=provider)

    assert result["response"] == "Completed explicitly."


async def test_nonconsecutive_repeated_tool_call_is_blocked(monkeypatch):
    from jarvis.agent import loop

    calls = []

    async def fake_dispatch(browser, tool, arguments):
        assert tool == "terminal"
        calls.append(arguments["command"])
        return {"stdout": arguments["command"]}

    provider = ScriptedProvider([
        ProviderResponse(
            tool_calls=[
                ToolCall(id="a-1", tool="terminal", arguments={"command": "A"})
            ]
        ),
        ProviderResponse(
            tool_calls=[
                ToolCall(id="b-1", tool="terminal", arguments={"command": "B"})
            ]
        ),
        ProviderResponse(
            tool_calls=[
                ToolCall(id="a-2", tool="terminal", arguments={"command": "A"})
            ]
        ),
        ProviderResponse(
            tool_calls=[
                ToolCall(
                    id="done",
                    tool="finish",
                    arguments={"response": "Recovered after duplicate."},
                )
            ]
        ),
    ])

    monkeypatch.setattr(loop, "dispatch", fake_dispatch)

    result = await loop.respond("Run commands", chat=provider)

    assert calls == ["A", "B"]
    assert result["response"] == "Recovered after duplicate."
    assert result["tool_trace"][-1]["result"]["error"].startswith(
        "This exact tool call was already attempted"
    )


@pytest.mark.asyncio
async def test_screenshot_bytes_are_replaced_with_vision_description(monkeypatch):
    from jarvis.agent.loop import _describe_screenshot
    from jarvis.vision import VisionResult

    class FakeVision:
        async def describe(self, image, context=None):
            assert image == b"png-bytes"
            assert "User task: inspect page" in context
            return VisionResult("A dashboard is visible.")

    result = await _describe_screenshot(
        {"file": "page.png", "image_bytes": b"png-bytes"},
        FakeVision(),
        context="User task: inspect page",
    )

    assert result == {
        "file": "page.png",
        "vision": {"description": "A dashboard is visible."},
    }
    assert "image_bytes" not in result


@pytest.mark.asyncio
async def test_agent_recalls_once_and_records_once(monkeypatch):
    from jarvis.agent.loop import respond
    from jarvis.providers.base import ProviderResponse, ToolCall

    class FakeMemory:
        def __init__(self):
            self.recalled = []
            self.recorded = []

        async def recall(self, context):
            self.recalled.append(context)
            return "User prefers concise answers."

        async def record(self, fact):
            self.recorded.append(fact)

    class FakeBrowser:
        async def close(self):
            pass

    class FakeChat:
        async def complete(self, *args, **kwargs):
            return ProviderResponse(
                tool_calls=[
                    ToolCall(
                        id="done",
                        tool="finish",
                        arguments={"response": "Done."},
                    )
                ]
            )

    monkeypatch.setattr("jarvis.agent.loop.Browser", FakeBrowser)
    memory = FakeMemory()

    result = await respond("Test memory boundaries", chat=FakeChat(), memory=memory)

    assert result["response"] == "Done."
    assert memory.recalled == ["Test memory boundaries"]
    assert memory.recorded == []


@pytest.mark.asyncio
async def test_plain_text_response_is_corrected_until_finish(monkeypatch):
    from jarvis.agent.loop import respond
    from jarvis.providers.base import ProviderResponse, ToolCall

    class FakeBrowser:
        async def close(self):
            pass

    class FakeMemory:
        async def recall(self, context):
            return ""

        async def record(self, fact):
            pass

    class FakeChat:
        def __init__(self):
            self.calls = 0

        async def complete(self, *args, **kwargs):
            self.calls += 1
            if self.calls == 1:
                return ProviderResponse(text="Plain text is not completion.")
            return ProviderResponse(
                tool_calls=[
                    ToolCall(
                        id="done",
                        tool="finish",
                        arguments={"response": "Completed explicitly."},
                    )
                ]
            )

    monkeypatch.setattr("jarvis.agent.loop.Browser", FakeBrowser)
    chat = FakeChat()

    result = await respond(
        "Complete this task",
        chat=chat,
        memory=FakeMemory(),
    )

    assert result["response"] == "Completed explicitly."
    assert chat.calls == 2


@pytest.mark.asyncio
async def test_repeated_tool_call_is_returned_as_structured_error(monkeypatch):
    from jarvis.agent.loop import respond
    from jarvis.providers.base import ProviderResponse, ToolCall

    class FakeBrowser:
        async def close(self):
            pass

    class FakeMemory:
        async def recall(self, context):
            return ""

        async def record(self, fact):
            pass

    class FakeChat:
        def __init__(self):
            self.calls = 0
            self.messages = []

        async def complete(self, messages, **kwargs):
            self.calls += 1
            self.messages.append(messages[:])
            if self.calls <= 2:
                return ProviderResponse(
                    tool_calls=[
                        ToolCall(
                            id=f"terminal-{self.calls}",
                            tool="terminal",
                            arguments={"command": "pwd"},
                        )
                    ]
                )
            return ProviderResponse(
                tool_calls=[
                    ToolCall(
                        id="done",
                        tool="finish",
                        arguments={"response": "Recovered from duplicate."},
                    )
                ]
            )

    async def fake_dispatch(browser, tool, arguments):
        return {"stdout": "/tmp"}

    monkeypatch.setattr("jarvis.agent.loop.Browser", FakeBrowser)
    monkeypatch.setattr("jarvis.agent.loop.dispatch", fake_dispatch)

    chat = FakeChat()
    result = await respond(
        "Run pwd",
        chat=chat,
        memory=FakeMemory(),
    )

    assert result["response"] == "Recovered from duplicate."
    assert chat.calls == 3
    assert any(
        message.get("role") == "tool"
        and "already attempted" in message.get("content", "")
        for message in chat.messages[2]
    )


@pytest.mark.asyncio
async def test_injected_browser_is_not_closed():
    from jarvis.agent.loop import respond
    from jarvis.providers.base import ProviderResponse, ToolCall

    class FakeBrowser:
        def __init__(self):
            self.closed = False

        async def close(self):
            self.closed = True

    class FakeMemory:
        async def recall(self, context):
            return ""

        async def record(self, fact):
            pass

    class FakeChat:
        async def complete(self, *args, **kwargs):
            return ProviderResponse(
                tool_calls=[
                    ToolCall(
                        id="done",
                        tool="finish",
                        arguments={"response": "Done."},
                    )
                ]
            )

    browser = FakeBrowser()
    result = await respond(
        "Complete this task",
        chat=FakeChat(),
        memory=FakeMemory(),
        browser=browser,
    )

    assert result["response"] == "Done."
    assert browser.closed is False


@pytest.mark.asyncio
async def test_injected_browser_is_not_closed():
    from jarvis.agent.loop import respond
    from jarvis.providers.base import ProviderResponse, ToolCall

    class FakeBrowser:
        def __init__(self):
            self.closed = False

        async def close(self):
            self.closed = True

    class FakeMemory:
        async def recall(self, context):
            return ""

        async def record(self, fact):
            pass

    class FakeChat:
        async def complete(self, *args, **kwargs):
            return ProviderResponse(
                tool_calls=[
                    ToolCall(
                        id="done",
                        tool="finish",
                        arguments={"response": "Done."},
                    )
                ]
            )

    browser = FakeBrowser()
    result = await respond(
        "Complete this task",
        chat=FakeChat(),
        memory=FakeMemory(),
        browser=browser,
    )

    assert result["response"] == "Done."
    assert browser.closed is False



async def test_round_limit_reports_attempted_actions(monkeypatch):
    from jarvis.agent.loop import MAX_TOOL_ROUNDS, respond

    class FakeMemory:
        async def recall(self, context):
            return ""

        async def record(self, fact):
            pass

    class FakeBrowser:
        async def close(self):
            pass

    class FakeChat:
        async def complete(self, *args, **kwargs):
            return ProviderResponse(
                tool_calls=[
                    ToolCall(
                        id="terminal",
                        tool="terminal",
                        arguments={"command": "pwd"},
                    )
                ]
            )

    async def fake_dispatch(browser, tool, arguments):
        return {"stdout": "/tmp"}

    monkeypatch.setattr("jarvis.agent.loop.Browser", FakeBrowser)
    monkeypatch.setattr("jarvis.agent.loop.dispatch", fake_dispatch)

    result = await respond(
        "Loop until exhausted",
        chat=FakeChat(),
        memory=FakeMemory(),
    )

    assert "tool-round limit" in result["response"]
    assert "terminal(run)" in result["response"]
    assert len(result["tool_trace"]) == MAX_TOOL_ROUNDS
