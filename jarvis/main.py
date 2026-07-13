from fastapi import FastAPI

from jarvis.routes.health import router as health_router
from jarvis.routes.chat import router as chat_router

app = FastAPI(title="Jarvis")

app.include_router(health_router)
app.include_router(chat_router)
