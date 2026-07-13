from fastapi import APIRouter
from pydantic import BaseModel

from jarvis.models.ollama import chat

router = APIRouter()

class ChatRequest(BaseModel):
    message: str

@router.post("/chat")
def chat_endpoint(request: ChatRequest):
    return {
        "response": chat(request.message)
    }
