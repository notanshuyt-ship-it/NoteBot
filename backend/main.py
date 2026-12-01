from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from backend.api import chat, collections, documents, search, settings as settings_api
from backend.app_state import conv_repo, doc_repo, vector_store
from backend.config import BASE_DIR, settings
from backend.core.local_model_manager import get_hardware_report
from backend.core.ollama_client import ollama_client
from backend.ingestion.ocr_engine import ocr_engine
from backend.security.network_monitor import network_monitor


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings.ensure_directories()
    if settings.offline_verification_mode:
        network_monitor.enable()
    yield
    network_monitor.disable()


app = FastAPI(
    title="Local Brain AI",
    description="100% Offline Personal Knowledge Assistant",
    version="1.0.0",
    lifespan=lifespan,
)

# Restrict CORS strictly to local frontend origins
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://127.0.0.1:5173",
        "http://localhost:5173",
        "http://127.0.0.1:8000",
        "http://localhost:8000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(collections.router)
app.include_router(documents.router)
app.include_router(chat.router)
app.include_router(search.router)
app.include_router(settings_api.router)


@app.get("/api/health")
async def health_check():
    ollama_status = await ollama_client.get_status()
    return {
        "status": "ok",
        "app": settings.app_name,
        "host": settings.host,
        "offline_verification": network_monitor.get_report(),
        "ollama": ollama_status,
        "ocr": ocr_engine.get_status(),
        "embeddings": vector_store.is_model_ready(),
        "database": {"sqlite": True, "chromadb": True},
        "hardware": get_hardware_report(),
    }


@app.get("/api/dashboard")
async def get_dashboard():
    stats = doc_repo.get_dashboard_stats()
    recent_convs = conv_repo.list_conversations(limit=5)
    ollama_status = await ollama_client.get_status()
    return {
        "stats": stats,
        "recent_conversations": recent_convs,
        "status": {
            "ollama": ollama_status,
            "ocr": ocr_engine.get_status(),
            "embeddings": vector_store.is_model_ready(),
            "database": "Connected (SQLite + FTS5 + ChromaDB)",
            "offline_mode": network_monitor.is_enabled,
            "strict_mode": settings.strict_knowledge_mode,
        },
    }


# Serve production frontend build if available (100% local static assets)
dist_dir = BASE_DIR / "frontend" / "dist"
if dist_dir.exists() and (dist_dir / "index.html").exists():
    app.mount("/", StaticFiles(directory=str(dist_dir), html=True), name="frontend")


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "backend.main:app",
        host=settings.host,
        port=settings.port,
        reload=False,
    )
