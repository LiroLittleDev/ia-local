from fastapi import APIRouter
from pydantic import BaseModel

from app.modules.chat import ChatModule
from app.utils.logger import get_logger

router = APIRouter()
_chat = ChatModule()
logger = get_logger(__name__)


class ChatMessageRequest(BaseModel):
    message: str
    session_id: str = "default"


class ChatMessageResponse(BaseModel):
    response: str
    session_id: str


@router.post("/message", response_model=ChatMessageResponse)
async def chat_message(body: ChatMessageRequest) -> ChatMessageResponse:
    logger.info(f"[CHAT] Mensagem recebida (session={body.session_id}): '{body.message[:80]}...'")
    try:
        resposta = _chat.processar(body.message, session_id=body.session_id)
        logger.info(f"[CHAT] Resposta gerada: {len(resposta)} chars")
        return ChatMessageResponse(response=resposta, session_id=body.session_id)
    except Exception as e:
        logger.error(f"[CHAT] ERRO: {type(e).__name__}: {e}")
        return ChatMessageResponse(response=f"Erro: {e}", session_id=body.session_id)


@router.get("/history/{session_id}")
async def chat_history(session_id: str) -> dict:
    history = _chat.get_history(session_id)
    return {"history": history}


@router.delete("/history/{session_id}")
async def clear_history(session_id: str) -> dict:
    _chat.clear_history(session_id)
    return {"status": "cleared"}


@router.get("/sessions")
async def list_sessions() -> dict:
    sessions = _chat.list_sessions()
    return {"sessions": sessions}


class RenameSessionRequest(BaseModel):
    title: str


@router.patch("/sessions/{session_id}")
async def rename_session(session_id: str, body: RenameSessionRequest) -> dict:
    _chat.rename_session(session_id, body.title)
    return {"status": "ok", "session_id": session_id, "title": body.title}
