import asyncio

from jarvis.debug import (
    get_logger,
    setup_logging,
)

setup_logging()
logger = get_logger("run")

from jarvis.executors.assistant import respond


async def main():
    logger.info("Jarvis starting")

    print("Jarvis ready. Type 'exit' to quit.\n")

    while True:
        try:
            msg = input("You > ").strip()
        except (EOFError, KeyboardInterrupt):
            logger.info("User exited via keyboard")
            print()
            break

        if msg.lower() in {"exit", "quit"}:
            logger.info("User requested shutdown")
            break

        if not msg:
            continue

        logger.info("User > %s", msg)

        try:
            result = await respond(msg)

            logger.info("Assistant response generated")

            print("\nJarvis >", result["response"])
            print()

        except Exception:
            logger.exception("Assistant crashed while processing request")
            print("\nERROR - see logs/jarvis.log\n")

    logger.info("Jarvis shutdown")


if __name__ == "__main__":
    asyncio.run(main())
