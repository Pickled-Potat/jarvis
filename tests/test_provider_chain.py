import pytest

from jarvis.providers.base import ProviderError, ProviderResponse
from jarvis.providers.chain import ProviderChain


class FailingThenWorkingProvider:
    def __init__(self):
        self.calls = 0

    async def complete(self, messages, **kwargs):
        self.calls += 1
        if self.calls == 1:
            raise RuntimeError("temporary failure")
        return ProviderResponse(provider="test", text="ok")


class AlwaysFailingProvider:
    def __init__(self):
        self.calls = 0

    async def complete(self, messages, **kwargs):
        self.calls += 1
        raise RuntimeError("down")


async def test_chain_retries_the_same_provider():
    provider = FailingThenWorkingProvider()
    chain = ProviderChain(provider, "test", max_attempts=2)

    result = await chain.complete([])

    assert result.text == "ok"
    assert provider.calls == 2


async def test_chain_reports_failure_after_bounded_retries():
    provider = AlwaysFailingProvider()
    chain = ProviderChain(provider, "test", max_attempts=2)

    with pytest.raises(ProviderError, match="test failed after 2 attempt"):
        await chain.complete([])

    assert provider.calls == 2



async def test_chain_logs_each_failed_attempt(caplog):
    provider = AlwaysFailingProvider()
    chain = ProviderChain(provider, "test", max_attempts=2)

    with pytest.raises(ProviderError):
        await chain.complete([])

    assert "attempt=1/2" in caplog.text
    assert "attempt=2/2" in caplog.text
