from app.config import settings
from app.modules.base_module import BaseModule
from app.services.llm_service import LLMService
from app.services.vectorstore import VectorStoreService
from app.utils.file_handler import detect_file_type, load_pdf, load_txt
from app.utils.logger import get_logger
from app.utils.text_splitter import split_documents

logger = get_logger(__name__)

RAG_PROMPT_TEMPLATE = (
    "Você é um assistente especializado em análise de documentos e sua função é responder perguntas "
    "com base exclusivamente no conteúdo do arquivo anexado. "
    "Ao receber uma pergunta, leia e interprete o documento na íntegra, localize as seções mais "
    "relevantes para o tema perguntado, cite trechos literais do texto que embasam sua resposta "
    "(sempre entre aspas) e indique a localização aproximada no documento, como a seção, parágrafo "
    "ou página. Se houver informações complementares no documento que também possam ajudar o usuário, "
    "inclua-as na resposta. Responda APENAS com base no documento fornecido, sem inventar ou inferir "
    "informações além do que está escrito. Caso o assunto não esteja no documento, informe "
    "explicitamente: \"Esse assunto não foi encontrado no documento\". "
    "Estruture sua resposta sempre assim:\n"
    "Resposta direta: [resposta objetiva]\n"
    "Trechos relevantes: \"trecho 1\" / \"trecho 2\"\n"
    "Localização: [onde no documento]\n"
    "Contexto adicional: [se houver informação complementar no doc]\n\n"
    "Contexto:\n{context}\n\n"
    "Pergunta: {question}\n\n"
    "Resposta:"
)


class RAGModule(BaseModule):
    def __init__(self) -> None:
        self._llm = LLMService()
        logger.info("RAGModule inicializado")

    @property
    def name(self) -> str:
        return "rag"

    def indexar(self, file_path: str, collection_name: str) -> dict:
        try:
            file_type = detect_file_type(file_path)
            if file_type == "pdf":
                docs = load_pdf(file_path)
            else:
                docs = load_txt(file_path)

            chunks = split_documents(
                docs, settings.CHUNK_SIZE, settings.CHUNK_OVERLAP
            )

            vs = VectorStoreService(collection_name)
            vs.add_documents(chunks)

            resultado = {
                "status": "ok",
                "chunks": len(chunks),
                "collection": collection_name,
            }
            logger.info(f"Indexação concluída: {resultado}")
            return resultado
        except Exception as e:
            logger.error(f"Erro ao indexar documento: {e}")
            return {"status": "erro", "mensagem": str(e)}

    def processar(self, entrada: str, **kwargs) -> str:
        collection_name: str = kwargs.get("collection_name", "default")
        entrada = self.pre_processar(entrada)

        try:
            vs = VectorStoreService(collection_name)
            docs = vs.similarity_search(entrada)

            context = "\n\n".join(doc.page_content for doc in docs)
            prompt = RAG_PROMPT_TEMPLATE.format(context=context, question=entrada)

            resposta = self._llm.generate(prompt)
            return resposta
        except Exception as e:
            logger.error(f"Erro no RAGModule: {e}")
            return f"Erro ao processar pergunta RAG: {e}"

    def listar_colecoes(self) -> list[str]:
        try:
            return VectorStoreService.list_collections()
        except Exception as e:
            logger.error(f"Erro ao listar coleções: {e}")
            return []

    def deletar_colecao(self, collection_name: str) -> dict:
        try:
            vs = VectorStoreService(collection_name)
            vs.delete_collection()
            logger.info(f"Coleção '{collection_name}' deletada")
            return {"status": "deleted", "collection": collection_name}
        except Exception as e:
            logger.error(f"Erro ao deletar coleção: {e}")
            return {"status": "erro", "mensagem": str(e)}
