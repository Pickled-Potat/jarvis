import asyncio

from jarvis.core.agent import run

async def main():

    result = await run("open github")

    print()

    print("Steps:", len(result))

    for i,r in enumerate(result,1):
        print()
        print("STEP",i)
        print(r["plan"])

asyncio.run(main())
