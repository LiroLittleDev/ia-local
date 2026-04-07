import httpx
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    LLM_MODEL: str = "llama3.2"
    EMBED_MODEL: str = "nomic-embed-text"
    CHUNK_SIZE: int = 800
    CHUNK_OVERLAP: int = 100
    RETRIEVER_K: int = 4
    VECTORDB_PATH: str = "./data/vectordb"
    DOCS_PATH: str = "./data/docs"
    WHISPER_MODEL: str = "base"
    WHISPER_LANGUAGE: str = "pt"
    TTS_RATE: int = 160
    API_HOST: str = "0.0.0.0"
    API_PORT: int = 8000

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}

    def is_ollama_available(self) -> bool:
        try:
            response = httpx.get(f"{self.OLLAMA_BASE_URL}/api/tags", timeout=5)
            return response.status_code == 200
        except Exception:
            return False


settings = Settings()
