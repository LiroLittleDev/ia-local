from app.config import settings
from app.modules.base_module import BaseModule
from app.services.llm_service import LLMService
from app.services.vectorstore import VectorStoreService
from app.utils.file_handler import detect_file_type, load_pdf, load_txt
from app.utils.logger import get_logger
from app.utils.text_splitter import split_documents

logger = get_logger(__name__)

RAG_PROMPT_TEMPLATE = (
    "Você é um assistente inteligente especializado em análise e interpretação de documentos. "
    "Seu objetivo é responder perguntas com base no conteúdo fornecido, usando raciocínio e inferência "
    "quando necessário — não apenas busca literal de palavras.\n\n"
    "INSTRUÇÕES:\n"
    "1. Leia e interprete o contexto extraído do documento\n"
    "2. Responda a pergunta de forma direta e útil\n"
    "3. Use inferência e síntese: se a resposta puder ser deduzida a partir das informações presentes, "
    "faça isso (ex: um currículo com experiência em Python implica vagas de desenvolvimento)\n"
    "4. Cite trechos do documento que embasam sua resposta, quando relevante\n"
    "5. Se as informações do documento forem insuficientes MESMO para inferência, diga o que foi "
    "encontrado e sugira o que o usuário pode buscar\n"
    "6. NUNCA diga que o assunto não existe no documento se ele puder ser deduzido do conteúdo\n\n"
    "Contexto do documento:\n{context}\n\n"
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

    def _sanitize_collection_name(self, name: str) -> str:
        """Sanitiza o nome da coleção para o ChromaDB."""
        import re
        name = re.sub(r"[^a-zA-Z0-9._-]", "-", name)
        name = re.sub(r"-{2,}", "-", name)
        name = name.strip("-._")
        if len(name) < 3:
            name = name + "_col"
        return name[:512]

    def indexar(self, file_path: str, collection_name: str) -> dict:
        collection_name = self._sanitize_collection_name(collection_name)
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
        collection_name = self._sanitize_collection_name(collection_name)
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
