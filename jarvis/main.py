from fastapi import FastAPI
from jarvis.routes.health import router as health_router

app = FastAPI(title="Jarvis")

app.include_router(health_router)
