from fastapi import APIRouter
from pydantic import BaseModel

from app.config import settings
from app.utils.logger import get_logger

router = APIRouter()
logger = get_logger(__name__)


class SettingsResponse(BaseModel):
    llm_model: str
    embed_model: str
    chunk_size: int
    chunk_overlap: int
    retriever_k: int
    memory_enabled: bool
    memory_auto_learn: bool
    memory_learn_interval: int
    memory_max_context: int
    whisper_language: str
    tts_rate: int


class SettingsUpdateRequest(BaseModel):
    llm_model: str | None = None
    embed_model: str | None = None
    chunk_size: int | None = None
    chunk_overlap: int | None = None
    retriever_k: int | None = None
    memory_enabled: bool | None = None
    memory_auto_learn: bool | None = None
    memory_learn_interval: int | None = None
    memory_max_context: int | None = None
    whisper_language: str | None = None
    tts_rate: int | None = None


@router.get("/", response_model=SettingsResponse)
async def get_settings() -> SettingsResponse:
    return SettingsResponse(
        llm_model=settings.LLM_MODEL,
        embed_model=settings.EMBED_MODEL,
        chunk_size=settings.CHUNK_SIZE,
        chunk_overlap=settings.CHUNK_OVERLAP,
        retriever_k=settings.RETRIEVER_K,
        memory_enabled=settings.MEMORY_ENABLED,
        memory_auto_learn=settings.MEMORY_AUTO_LEARN,
        memory_learn_interval=settings.MEMORY_LEARN_INTERVAL,
        memory_max_context=settings.MEMORY_MAX_CONTEXT,
        whisper_language=settings.WHISPER_LANGUAGE,
        tts_rate=settings.TTS_RATE,
    )


@router.patch("/")
async def update_settings(body: SettingsUpdateRequest) -> dict:
    updated = []
    for field, value in body.model_dump(exclude_none=True).items():
        attr = field.upper()
        if hasattr(settings, attr):
            setattr(settings, attr, value)
            updated.append(field)
            logger.info(f"[SETTINGS] {attr} → {value}")

    return {"status": "ok", "updated": updated}
