import asyncio

from jarvis.executors.assistant import respond

async def main():
    print("Jarvis ready. Type 'exit' to quit.\n")

    while True:
        try:
            msg = input("You > ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break

        if msg.lower() in {"exit","quit"}:
            break

        if not msg:
            continue

        try:
            result = await respond(msg)
            print("\nJarvis >", result["response"])
            print()
        except Exception as e:
            print("\nERROR:", e, "\n")

asyncio.run(main())
