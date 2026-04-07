from langchain_ollama import OllamaEmbeddings

from app.config import settings
from app.utils.logger import get_logger

logger = get_logger(__name__)


class EmbeddingsService:
    def __init__(self, model_name: str | None = None) -> None:
        self._model_name = model_name or settings.EMBED_MODEL
        self._embeddings = OllamaEmbeddings(
            model=self._model_name,
            base_url=settings.OLLAMA_BASE_URL,
        )
        logger.info(f"EmbeddingsService inicializado com modelo: {self._model_name}")

    @property
    def embeddings(self) -> OllamaEmbeddings:
        return self._embeddings

    def embed_query(self, text: str) -> list[float]:
        try:
            return self._embeddings.embed_query(text)
        except Exception as e:
            logger.error(f"Erro ao gerar embeddings: {e}")
            raise RuntimeError(f"Erro ao gerar embeddings: {e}") from e
