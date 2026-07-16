from jarvis.providers.base import ProviderResponse

class DummyProvider:
    async def complete(self, messages, **kwargs):
        last = messages[-1]["content"]
        return ProviderResponse(
            text=f"[Dummy Provider] {last}",
            provider="dummy",
            model="dummy",
        )
