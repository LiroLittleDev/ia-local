import json
import uuid

from fastapi import APIRouter
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from app.modules.web_search import WebSearchModule
from app.modules.deep_research import deep_research, stop_research
from app.utils.logger import get_logger

router = APIRouter()
_web = WebSearchModule()
logger = get_logger(__name__)


class WebSearchRequest(BaseModel):
    query: str
    max_results: int = 5
    save_to_memory: bool = True


class DeepResearchRequest(BaseModel):
    topic: str
    max_rounds: int = 10


@router.post("/search")
async def web_search(body: WebSearchRequest) -> dict:
    logger.info(f"[WEB] Busca: '{body.query[:80]}'")
    try:
        answer = _web.processar(
            body.query,
            max_results=body.max_results,
            save_to_memory=body.save_to_memory,
        )
        return {"answer": answer, "query": body.query}
    except Exception as e:
        logger.error(f"[WEB] ERRO: {e}")
        return {"answer": f"Erro na busca: {e}", "query": body.query}


@router.get("/cache")
async def cache_stats() -> dict:
    return _web.get_cached_searches()


@router.delete("/cache")
async def clear_cache() -> dict:
    _web.clear_cache()
    return {"status": "cleared"}


@router.post("/research")
async def start_research(body: DeepResearchRequest):
    research_id = str(uuid.uuid4())[:8]
    logger.info(f"[RESEARCH] Iniciando pesquisa profunda: '{body.topic}' (id={research_id})")

    def event_stream():
        try:
            for event in deep_research(body.topic, research_id, max_rounds=body.max_rounds):
                evt_type = event.get("event", "message")
                data = json.dumps(event.get("data", {}), ensure_ascii=False)
                yield f"event: {evt_type}\ndata: {data}\n\n"
        except GeneratorExit:
            logger.warning(f"[RESEARCH] Stream fechado pelo cliente (id={research_id})")
            stop_research(research_id)
        except Exception as e:
            logger.error(f"[RESEARCH] Erro no stream (id={research_id}): {e}", exc_info=True)
            error_data = json.dumps({"message": f"Erro interno: {str(e)}"}, ensure_ascii=False)
            yield f"event: error\ndata: {error_data}\n\n"
            done_data = json.dumps({"total_facts": 0, "rounds": 0, "topic": body.topic}, ensure_ascii=False)
            yield f"event: done\ndata: {done_data}\n\n"

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Research-Id": research_id,
        },
    )


@router.post("/research/stop/{research_id}")
async def stop_research_endpoint(research_id: str) -> dict:
    stop_research(research_id)
    return {"status": "stopped", "research_id": research_id}
