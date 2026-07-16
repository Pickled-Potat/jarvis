import asyncio

from jarvis.providers.base import ProviderResponse
from jarvis.providers.chain import ProviderChain


class BadProvider:
    async def complete(self, messages, **kwargs):
        raise RuntimeError("I always fail")


class GoodProvider:
    async def complete(self, messages, **kwargs):
        return ProviderResponse(
            text="pong",
            provider="good",
            model="fake-model",
        )


async def main():
    chain = ProviderChain()

    chain.register("bad", BadProvider())
    chain.register("good", GoodProvider())

    result = await chain.complete(
        [{"role": "user", "content": "ping"}]
    )

    assert result.text == "pong"

    print()
    print("Returned:", result.text)
    print("Provider:", result.provider)
    print()
    print("ALL TESTS PASSED")


asyncio.run(main())
