
import os
from contextlib import asynccontextmanager
from threading import RLock

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from app.core.config import settings
from app.db.session import engine

from app.api.routes import (
    auth,
    documents,
    conversations,
    dashboard,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    os.environ["NEXUS_LLM_MODEL"] = (
        settings.nexus_llm_model
    )

    os.environ["OLLAMA_URL"] = settings.ollama_url

    os.environ["NEXUS_VISION_ENABLED"] = str(
        settings.nexus_vision_enabled
    ).lower()

    os.environ["NEXUS_VISION_MODEL"] = (
        settings.nexus_vision_model
    )

    from app.vectorstore.qdrant_store import QdrantStore

    app.state.vector_store = QdrantStore(
    collection_name="enterprise_backend_v1"
)
    app.state.pipeline_lock = RLock()

    try:
        yield
    finally:
        app.state.vector_store.close()


app = FastAPI(
    title=settings.app_name,
    description=(
        "Multimodal Enterprise Knowledge Platform"
    ),
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router, prefix="/api")
app.include_router(documents.router, prefix="/api")
app.include_router(conversations.router, prefix="/api")
app.include_router(dashboard.router, prefix="/api")


@app.get("/")
def root():
    return {
        "application": settings.app_name,
        "version": "1.0.0",
    }


@app.get("/api/health")
def health():
    with engine.connect() as connection:
        connection.execute(text("SELECT 1"))

    return {
        "status": "HEALTHY",
        "database": "CONNECTED",
    }
