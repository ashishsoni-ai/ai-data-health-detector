from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from contextlib import asynccontextmanager
import os

from routers import analyze, export, health


@asynccontextmanager
async def lifespan(app: FastAPI):
    from config import settings
    if not settings.groq_api_key:
        print("WARNING: GROQ_API_KEY not set in .env — analysis will fail.")
    else:
        print(f"OpsLens AI ready. Groq model: {settings.groq_model}")
    yield


app = FastAPI(title="OpsLens AI", version="2.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router,  prefix="/api",    tags=["health"])
app.include_router(analyze.router, prefix="/api/v1", tags=["analyze"])
app.include_router(export.router,  prefix="/api/v1", tags=["export"])

# Serve built frontend if present
frontend_dist = os.path.join(os.path.dirname(__file__), "..", "frontend", "dist")
if os.path.isdir(frontend_dist):
    app.mount("/", StaticFiles(directory=frontend_dist, html=True), name="frontend")
