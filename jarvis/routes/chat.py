from fastapi import APIRouter
from pydantic import BaseModel

from jarvis.agent.loop import respond
from jarvis.planning import GeminiPlanner
from jarvis.router import route

router = APIRouter()


class ChatRequest(BaseModel):
    message: str


@router.post("/chat")
async def chat_endpoint(request: ChatRequest):
    decision = route(request.message)

    plan = await GeminiPlanner().plan(request.message) if decision.needs_plan else None
    return await respond(
        request.message,
        provider_name=decision.provider or "groq",
        plan=plan,
    )
