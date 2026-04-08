from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import chat as chat_routes
from app.api.routes import rag as rag_routes
from app.api.routes import voice as voice_routes
from app.api.routes import memory as memory_routes
from app.api.routes import web_search as web_search_routes
from app.api.routes import settings as settings_routes
from app.config import settings
from app.router import AIRouter
from app.utils.logger import get_logger

import os

logger = get_logger(__name__)

app = FastAPI(title="IA Local API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

router_instance = AIRouter()

app.include_router(chat_routes.router, prefix="/chat", tags=["Chat"])
app.include_router(rag_routes.router, prefix="/rag", tags=["RAG"])
app.include_router(voice_routes.router, prefix="/voice", tags=["Voice"])
app.include_router(memory_routes.router, prefix="/memory", tags=["Memory"])
app.include_router(web_search_routes.router, prefix="/web", tags=["Web Search"])
app.include_router(settings_routes.router, prefix="/settings", tags=["Settings"])


@app.get("/health")
async def health() -> dict:
    return {"status": "ok"}


@app.get("/status")
async def status() -> dict:
    base_status = router_instance.get_status()
    # Add storage diagnostics
    docs_path = settings.DOCS_PATH
    vectordb_path = settings.VECTORDB_PATH
    docs_exists = os.path.isdir(docs_path)
    vectordb_exists = os.path.isdir(vectordb_path)
    docs_files = os.listdir(docs_path) if docs_exists else []
    vectordb_files = os.listdir(vectordb_path) if vectordb_exists else []
    base_status["storage"] = {
        "docs_path": os.path.abspath(docs_path),
        "docs_exists": docs_exists,
        "docs_files": docs_files,
        "vectordb_path": os.path.abspath(vectordb_path),
        "vectordb_exists": vectordb_exists,
        "vectordb_files": vectordb_files,
    }
    logger.info(f"[STATUS] Diagnóstico: {base_status}")
    return base_status
