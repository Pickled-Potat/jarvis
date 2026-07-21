import asyncio

from jarvis.agent.loop import respond

async def main():

    result = await respond("open github")

    print()

    print("Steps:", len(result))

    for i,r in enumerate(result,1):
        print()
        print("STEP",i)
        print(r["plan"])

asyncio.respond(main())
