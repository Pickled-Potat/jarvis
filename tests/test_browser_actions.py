import asyncio

from jarvis.tools.browser import run

async def main():

    print(await run({
        "action":"search",
        "query":"Iron Man"
    }))

    print(await run({
        "action":"read"
    }))

    print(await run({
        "action":"screenshot"
    }))

asyncio.run(main())
