from jarvis.providers.chain import ProviderChain
from jarvis.providers.groq import GroqProvider

_chain = ProviderChain()
_chain.register("groq", GroqProvider())

def get_chain():
    return _chain
