from jarvis.providers.chain import ProviderChain
from jarvis.providers.groq import GroqProvider

_chain = ProviderChain()

_chain.register(
    "planner",
    GroqProvider(),
)

_chain.register(
    "chat",
    GroqProvider(),
)

def get_chain():
    return _chain
