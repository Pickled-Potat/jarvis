from types import SimpleNamespace

import pytest
from httpx import ASGITransport, AsyncClient

from jarvis.main import app
from jarvis.providers.base import ProviderError


@pytest.mark.asyncio
async def test_health_endpoint():
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        response = await client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


@pytest.mark.asyncio
async def test_chat_endpoint_returns_agent_response(monkeypatch):
    from jarvis.routes import chat as chat_route

    monkeypatch.setattr(
        chat_route,
        "route",
        lambda _msg: SimpleNamespace(needs_plan=False, provider="groq"),
    )

    async def fake_respond(message, provider_name=None, plan=None):
        assert message == "hello"
        assert provider_name == "groq"
        assert plan is None
        return {"response": "hi back"}

    monkeypatch.setattr(chat_route, "respond", fake_respond)

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        response = await client.post("/chat", json={"message": "hello"})

    assert response.status_code == 200
    assert response.json() == {"response": "hi back"}


@pytest.mark.asyncio
async def test_chat_endpoint_uses_unified_agent_loop_for_plan_like_prompt(monkeypatch):
    from jarvis.routes import chat as chat_route

    monkeypatch.setattr(
        chat_route,
        "route",
        lambda _msg: SimpleNamespace(needs_plan=False, provider="groq"),
    )

    async def fake_respond(message, provider_name=None, plan=None):
        assert message == "plan this"
        assert provider_name == "groq"
        assert plan is None
        return {"response": "planned"}

    monkeypatch.setattr(chat_route, "respond", fake_respond)

    result = await chat_route.chat_endpoint(chat_route.ChatRequest(message="plan this"))

    assert result == {"response": "planned"}

@pytest.mark.asyncio
async def test_chat_endpoint_provider_error_currently_bubbles_to_500(monkeypatch):
    from jarvis.routes import chat as chat_route

    monkeypatch.setattr(
        chat_route,
        "route",
        lambda _msg: SimpleNamespace(needs_plan=False, provider="groq"),
    )

    async def fake_respond(*args, **kwargs):
        raise ProviderError("groq failed after 2 attempt(s): down")

    monkeypatch.setattr(chat_route, "respond", fake_respond)

    async with AsyncClient(
        transport=ASGITransport(app=app, raise_app_exceptions=False),
        base_url="http://test",
    ) as client:
        response = await client.post("/chat", json={"message": "hello"})

    assert response.status_code == 500
