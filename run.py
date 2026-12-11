import asyncio
import sys

from jarvis.debug import (
    get_logger,
    setup_logging,
)

setup_logging()
logger = get_logger("run")

from jarvis.agent.loop import respond
from jarvis.browser.browser import Browser
from jarvis.memory.compressor import get_compressor
from jarvis.providers.base import ProviderError
from jarvis.router import route
from jarvis.vision.voice import HotkeyVoiceListener


async def main():
    logger.info("Jarvis starting")

    browser = Browser()
    compressor = get_compressor()
    history = []

    loop = asyncio.get_running_loop()
    loop_event_queue = asyncio.Queue()

    def _voice_callback(transcribed_text: str):
        if transcribed_text:
            print(f"\n[Voice Input ({transcribed_text})]")
            try:
                loop.call_soon_threadsafe(loop_event_queue.put_nowait, transcribed_text)
            except Exception as exc:
                logger.warning("Could not queue voice input: %s", exc)

    listener = HotkeyVoiceListener(hotkey="ctrl+shift+space", callback=_voice_callback)
    try:
        listener.start()
    except Exception as exc:
        logger.warning("Could not start hotkey voice listener: %s", exc)

    print("Jarvis ready. Type 'exit' to quit. Hotkey [Ctrl+Shift+Space] for NPU Voice.\n")

    try:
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
                compressed_history = compressor.compress_history(history)
                decision = route(msg)
                result = await respond(
                    msg,
                    provider_name=decision.provider or "groq",
                    browser=browser,
                    history=compressed_history,
                )

                logger.info("Assistant response generated")
                history.append({"role": "user", "content": msg})
                history.append({"role": "assistant", "content": result["response"]})
                history = history[-8:]

                print("\nJarvis >", result["response"])
                print()

            except ProviderError as exc:
                logger.warning("Provider failure shown to user: %s", exc)
                print(f"\nJarvis > Model/provider error: {exc}\n")
            except Exception:
                logger.exception("Assistant crashed while processing request")
                print("\nJarvis > Internal error - see logs/jarvis.log\n")
    finally:
        try:
            await browser.close()
        except Exception:
            logger.exception("Failed to close browser during shutdown")

    logger.info("Jarvis shutdown")


if __name__ == "__main__":
    asyncio.run(main())
