from fastapi import APIRouter
from pydantic import BaseModel

from jarvis.executors.assistant import respond

router = APIRouter()


class ChatRequest(BaseModel):
    message: str


@router.post("/chat")
async def chat_endpoint(request: ChatRequest):
    return await respond(request.message)
