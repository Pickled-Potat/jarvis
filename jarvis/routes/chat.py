from fastapi import APIRouter
from pydantic import BaseModel

from jarvis.agent.loop import respond
from jarvis.planning import GeminiPlanner
from jarvis.router import route
from jarvis.tools.terminal import run as terminal_run

router = APIRouter()


class ChatRequest(BaseModel):
    message: str


@router.post("/chat")
async def chat_endpoint(request: ChatRequest):
    decision = route(request.message)

    if decision.kind == "terminal":
        result = await terminal_run({"command": request.message})
        response = result.get("stdout") or result.get("stderr") or result.get(
            "error", "Terminal command produced no output."
        )
        return {
            "plan": {"type": "terminal", "tool_rounds": 0, "used_tools": True},
            "tool_result": result,
            "tool_trace": [{
                "tool": "terminal",
                "arguments": {"command": request.message},
                "result": result,
            }],
            "memory": "",
            "response": response.strip(),
        }

    plan = await GeminiPlanner().plan(request.message) if decision.needs_plan else None
    return await respond(
        request.message,
        provider_name=decision.provider or "gemini",
        plan=plan,
    )
