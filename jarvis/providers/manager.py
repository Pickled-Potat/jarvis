from jarvis.config import settings
from jarvis.debug import get_logger
from jarvis.providers.chain import ProviderChain
from jarvis.providers.gemini import GeminiProvider
from jarvis.providers.groq import GroqProvider

logger = get_logger(__name__)

planner = ProviderChain()
planner.register("groq", GroqProvider())
planner.register("gemini", GeminiProvider())

logger.info("Planner providers registered: groq, gemini")

chat = ProviderChain()

provider = getattr(settings, "JARVIS_PROVIDER", "groq").lower()

logger.info("Configured chat provider: %s", provider)

if provider == "gemini":
    logger.info("Primary provider: gemini (fallback: groq)")
    chat.register("gemini", GeminiProvider())
    chat.register("groq", GroqProvider())
else:
    logger.info("Primary provider: groq (fallback: gemini)")
    chat.register("groq", GroqProvider())
    chat.register("gemini", GeminiProvider())


def get_planner():
    logger.debug("get_planner()")
    return planner


def get_chat():
    logger.debug("get_chat()")
    return chat
