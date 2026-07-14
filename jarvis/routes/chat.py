from fastapi import APIRouter
from pydantic import BaseModel

from jarvis.models.ollama import chat
from jarvis.router import route
from tools.terminal_server import run_command

router = APIRouter()

class ChatRequest(BaseModel):
    message: str

@router.post("/chat")
def chat_endpoint(request: ChatRequest):

    intent = route(request.message)

    if intent == "terminal":
        return run_command(request.message)

    return {
        "response": chat(request.message)
    }
