import asyncio

from jarvis.debug import (
    get_logger,
    setup_logging,
)

setup_logging()
logger = get_logger("run")

from jarvis.agent.loop import respond
from jarvis.planning import GeminiPlanner
from jarvis.providers.base import ProviderError
from jarvis.router import route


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
            decision = route(msg)
            plan = await GeminiPlanner().plan(msg) if decision.needs_plan else None
            result = await respond(
                msg,
                provider_name=decision.provider or "groq",
                plan=plan,
            )

            logger.info("Assistant response generated")

            print("\nJarvis >", result["response"])
            print()

        except ProviderError as exc:
            logger.warning("Provider failure shown to user: %s", exc)
            print(f"\nJarvis > Model/provider error: {exc}\n")
        except Exception:
            logger.exception("Assistant crashed while processing request")
            print("\nJarvis > Internal error - see logs/jarvis.log\n")

    logger.info("Jarvis shutdown")


if __name__ == "__main__":
    asyncio.run(main())
