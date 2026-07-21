import asyncio

from jarvis.debug import (
    get_logger,
    setup_logging,
)

setup_logging()
logger = get_logger("run")

from jarvis.agent.loop import respond
from jarvis.planning import GeminiPlanner
from jarvis.router import route
from jarvis.tools.terminal import run as terminal_run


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
            if decision.kind == "terminal":
                tool_result = await terminal_run({"command": msg})
                output = (
                    tool_result.get("stdout")
                    or tool_result.get("stderr")
                    or tool_result.get("error", "Terminal command produced no output.")
                )
                result = {"response": output.strip()}
            else:
                plan = await GeminiPlanner().plan(msg) if decision.needs_plan else None
                result = await respond(
                    msg,
                    provider_name=decision.provider or "gemini",
                    plan=plan,
                )

            logger.info("Assistant response generated")

            print("\nJarvis >", result["response"])
            print()

        except Exception:
            logger.exception("Assistant crashed while processing request")
            print("\nERROR - see logs/jarvis.log\n")

    logger.info("Jarvis shutdown")


if __name__ == "__main__":
    asyncio.run(main())
