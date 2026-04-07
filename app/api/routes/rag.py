from fastapi import APIRouter, File, Form, UploadFile
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from app.config import settings
from app.modules.rag import RAGModule
from app.utils.file_handler import save_upload
from app.utils.logger import get_logger

router = APIRouter()
_rag = RAGModule()
logger = get_logger(__name__)


class RAGQueryRequest(BaseModel):
    question: str
    collection_name: str


@router.post("/index")
async def index_document(
    file: UploadFile = File(...),
    collection_name: str = Form(...),
) -> dict:
    logger.info(f"[UPLOAD] Recebido: filename='{file.filename}', collection='{collection_name}', content_type='{file.content_type}'")
    try:
        content = await file.read()
        logger.info(f"[UPLOAD] Arquivo lido: {len(content)} bytes")
        saved_path = save_upload(content, file.filename, settings.DOCS_PATH)
        logger.info(f"[UPLOAD] Arquivo salvo em: {saved_path}")
        result = _rag.indexar(saved_path, collection_name)
        logger.info(f"[UPLOAD] Resultado da indexação: {result}")
        return result
    except Exception as e:
        logger.error(f"[UPLOAD] ERRO ao indexar: {type(e).__name__}: {e}")
        return JSONResponse(status_code=500, content={"status": "erro", "mensagem": str(e)})


@router.post("/query")
async def query_rag(body: RAGQueryRequest) -> dict:
    logger.info(f"[QUERY] Pergunta na coleção '{body.collection_name}': '{body.question[:80]}...'")
    try:
        answer = _rag.processar(body.question, collection_name=body.collection_name)
        logger.info(f"[QUERY] Resposta gerada: {len(answer)} chars")
        return {"answer": answer, "collection": body.collection_name}
    except Exception as e:
        logger.error(f"[QUERY] ERRO: {type(e).__name__}: {e}")
        return JSONResponse(status_code=500, content={"answer": f"Erro: {e}", "collection": body.collection_name})


@router.get("/collections")
async def list_collections() -> dict:
    collections = _rag.listar_colecoes()
    logger.info(f"[COLLECTIONS] {len(collections)} coleções encontradas: {collections}")
    return {"collections": collections}


@router.delete("/collections/{collection_name}")
async def delete_collection(collection_name: str) -> dict:
    logger.info(f"[DELETE] Deletando coleção: '{collection_name}'")
    result = _rag.deletar_colecao(collection_name)
    logger.info(f"[DELETE] Resultado: {result}")
    return result
