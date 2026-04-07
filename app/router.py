from app.config import settings
from app.modules.chat import ChatModule
from app.modules.rag import RAGModule
from app.modules.voice import VoiceModule
from app.utils.logger import get_logger

logger = get_logger(__name__)

MODOS_VALIDOS = ("chat", "rag", "voice")


class AIRouter:
    def __init__(self) -> None:
        self._modo_atual: str = "chat"
        self._chat: ChatModule | None = None
        self._rag: RAGModule | None = None
        self._voice: VoiceModule | None = None

    @property
    def chat(self) -> ChatModule:
        if self._chat is None:
            self._chat = ChatModule()
        return self._chat

    @property
    def rag(self) -> RAGModule:
        if self._rag is None:
            self._rag = RAGModule()
        return self._rag

    @property
    def voice(self) -> VoiceModule:
        if self._voice is None:
            self._voice = VoiceModule()
        return self._voice

    def set_modo(self, modo: str) -> None:
        modo = modo.lower().strip()
        if modo not in MODOS_VALIDOS:
            raise ValueError(
                f"Modo inválido: '{modo}'. Use: {', '.join(MODOS_VALIDOS)}"
            )
        self._modo_atual = modo
        logger.info(f"Modo alterado para: {modo}")

    def processar(self, entrada: str, **kwargs) -> str:
        if self._modo_atual == "chat":
            return self.chat.processar(entrada, **kwargs)
        elif self._modo_atual == "rag":
            return self.rag.processar(entrada, **kwargs)
        elif self._modo_atual == "voice":
            return self.voice.processar(entrada, **kwargs)
        else:
            return f"Modo desconhecido: {self._modo_atual}"

    def get_status(self) -> dict:
        modulos_carregados = []
        if self._chat is not None:
            modulos_carregados.append("chat")
        if self._rag is not None:
            modulos_carregados.append("rag")
        if self._voice is not None:
            modulos_carregados.append("voice")

        return {
            "modo_atual": self._modo_atual,
            "ollama_disponivel": settings.is_ollama_available(),
            "modulos_carregados": modulos_carregados,
        }
