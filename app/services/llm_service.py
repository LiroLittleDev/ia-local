from typing import Generator

import ollama

from app.config import settings
from app.utils.logger import get_logger

logger = get_logger(__name__)


class LLMService:
    def __init__(self, model_name: str | None = None) -> None:
        self.model_name = model_name or settings.LLM_MODEL
        logger.info(f"LLMService inicializado com modelo: {self.model_name}")

    def chat(self, messages: list[dict]) -> str:
        try:
            response = ollama.chat(model=self.model_name, messages=messages)
            return response["message"]["content"]
        except Exception as e:
            logger.error(f"Erro ao chamar ollama.chat: {e}")
            raise RuntimeError(f"Erro na comunicação com o Ollama: {e}") from e

    def stream_chat(self, messages: list[dict]) -> Generator[str, None, None]:
        try:
            stream = ollama.chat(
                model=self.model_name, messages=messages, stream=True
            )
            for chunk in stream:
                content = chunk["message"]["content"]
                if content:
                    yield content
        except Exception as e:
            logger.error(f"Erro no stream_chat: {e}")
            raise RuntimeError(f"Erro no streaming com o Ollama: {e}") from e

    def generate(self, prompt: str) -> str:
        try:
            response = ollama.generate(model=self.model_name, prompt=prompt)
            return response["response"]
        except Exception as e:
            logger.error(f"Erro ao chamar ollama.generate: {e}")
            raise RuntimeError(f"Erro na geração com o Ollama: {e}") from e
