from jarvis.config import settings
from jarvis.providers.chain import ProviderChain
from jarvis.providers.groq import GroqProvider
from jarvis.providers.gemini import GeminiProvider

planner = ProviderChain()
planner.register("groq", GroqProvider())
planner.register("gemini", GeminiProvider())

chat = ProviderChain()

provider = getattr(settings, "JARVIS_PROVIDER", "groq").lower()

if provider == "gemini":
    chat.register("gemini", GeminiProvider())
    chat.register("groq", GroqProvider())
else:
    chat.register("groq", GroqProvider())
    chat.register("gemini", GeminiProvider())

def get_planner():
    return planner

def get_chat():
    return chat
