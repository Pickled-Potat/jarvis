from jarvis.providers.chain import ProviderChain
from jarvis.providers.groq import GroqProvider

planner = ProviderChain()
planner.register("groq", GroqProvider())

chat = ProviderChain()
chat.register("groq", GroqProvider())

def get_planner():
    return planner

def get_chat():
    return chat
