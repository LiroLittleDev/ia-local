import chromadb
from langchain_chroma import Chroma
from langchain_core.documents import Document

from app.config import settings
from app.services.embeddings import EmbeddingsService
from app.utils.logger import get_logger

logger = get_logger(__name__)


class VectorStoreService:
    def __init__(self, collection_name: str) -> None:
        self._collection_name = collection_name
        self._embeddings_service = EmbeddingsService()
        self._vectorstore = Chroma(
            collection_name=collection_name,
            embedding_function=self._embeddings_service.embeddings,
            persist_directory=settings.VECTORDB_PATH,
        )
        logger.info(
            f"VectorStoreService inicializado — coleção: {collection_name}"
        )

    def add_documents(self, docs: list[Document]) -> None:
        logger.info(f"Indexando {len(docs)} chunks na coleção '{self._collection_name}'")
        self._vectorstore.add_documents(docs)

    def similarity_search(self, query: str, k: int | None = None) -> list[Document]:
        k = k or settings.RETRIEVER_K
        logger.info(
            f"Buscando {k} chunks relevantes na coleção '{self._collection_name}'"
        )
        return self._vectorstore.similarity_search(query, k=k)

    def delete_collection(self) -> None:
        logger.info(f"Deletando coleção: {self._collection_name}")
        self._vectorstore.delete_collection()

    @staticmethod
    def list_collections() -> list[str]:
        client = chromadb.PersistentClient(path=settings.VECTORDB_PATH)
        collections = client.list_collections()
        return [c.name for c in collections]
