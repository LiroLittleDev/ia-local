from fastapi import APIRouter
from pydantic import BaseModel

from app.modules.chat import ChatModule
from app.services.memory import MemoryService
from app.utils.logger import get_logger

router = APIRouter()
_memory = MemoryService()
_chat = ChatModule()
logger = get_logger(__name__)


class AddFactRequest(BaseModel):
    content: str
    category: str = "manual"


class UpdateProfileRequest(BaseModel):
    name: str | None = None
    interests: list[str] | None = None
    preferences: dict[str, str] | None = None


class ForceLearnRequest(BaseModel):
    session_id: str = "default"
    messages: list[dict] | None = None  # Optional: send messages directly


@router.get("/stats")
async def memory_stats() -> dict:
    return _memory.get_stats()


@router.get("/facts")
async def list_facts(category: str | None = None) -> dict:
    facts = _memory.get_facts(category=category)
    return {"facts": facts, "total": len(facts)}


@router.post("/facts")
async def add_fact(body: AddFactRequest) -> dict:
    fact = _memory.add_fact(body.content, category=body.category)
    return {"status": "ok", "fact": fact}


@router.delete("/facts/{fact_id}")
async def delete_fact(fact_id: str) -> dict:
    deleted = _memory.delete_fact(fact_id)
    if deleted:
        return {"status": "deleted", "fact_id": fact_id}
    return {"status": "not_found", "fact_id": fact_id}


@router.get("/profile")
async def get_profile() -> dict:
    return _memory.get_profile()


@router.patch("/profile")
async def update_profile(body: UpdateProfileRequest) -> dict:
    updates = {k: v for k, v in body.model_dump().items() if v is not None}
    if not updates:
        return {"status": "no_changes"}
    profile = _memory.update_profile(**updates)
    return {"status": "ok", "profile": profile}


@router.get("/summaries")
async def list_summaries(limit: int = 20) -> dict:
    summaries = _memory.get_summaries(limit=limit)
    return {"summaries": summaries, "total": len(summaries)}


@router.get("/topics")
async def top_topics(limit: int = 10) -> dict:
    topics = _memory.get_top_topics(limit=limit)
    return {"topics": topics}


@router.post("/learn")
async def force_learn(body: ForceLearnRequest) -> dict:
    if body.messages and len(body.messages) >= 2:
        # Learn directly from provided messages
        from app.modules.memory import LearningEngine
        engine = LearningEngine()
        if not engine.should_learn(body.messages):
            return {"status": "skipped", "reason": "conversa muito curta para aprender"}
        result = engine.extract_from_conversation(body.messages, body.session_id)
        return result
    # Fallback: try from server-side chat history
    result = _chat.force_learn(session_id=body.session_id)
    return result


@router.delete("/all")
async def clear_memory() -> dict:
    _memory.clear_all()
    return {"status": "cleared"}
