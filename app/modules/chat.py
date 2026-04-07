from app.modules.base_module import BaseModule
from app.services.llm_service import LLMService
from app.utils.logger import get_logger

logger = get_logger(__name__)

DEFAULT_SYSTEM_PROMPT = (
    "Você é um assistente de IA útil, educado e prestativo. "
    "Responda sempre em português do Brasil de forma clara e objetiva."
)


class ChatModule(BaseModule):
    def __init__(self, system_prompt: str | None = None) -> None:
        self._llm = LLMService()
        self._system_prompt = system_prompt or DEFAULT_SYSTEM_PROMPT
        self._histories: dict[str, list[dict]] = {}
        self._session_titles: dict[str, str] = {}
        logger.info("ChatModule inicializado")

    @property
    def name(self) -> str:
        return "chat"

    def processar(self, entrada: str, **kwargs) -> str:
        session_id: str = kwargs.get("session_id", "default")
        entrada = self.pre_processar(entrada)

        if session_id not in self._histories:
            self._histories[session_id] = [
                {"role": "system", "content": self._system_prompt}
            ]

        self._histories[session_id].append({"role": "user", "content": entrada})

        try:
            resposta = self._llm.chat(self._histories[session_id])
        except Exception as e:
            logger.error(f"Erro no ChatModule: {e}")
            return f"Erro ao gerar resposta: {e}"

        self._histories[session_id].append(
            {"role": "assistant", "content": resposta}
        )
        return resposta

    def clear_history(self, session_id: str = "default") -> None:
        if session_id in self._histories:
            del self._histories[session_id]
        if session_id in self._session_titles:
            del self._session_titles[session_id]
        logger.info(f"Sessão '{session_id}' removida")

    def get_history(self, session_id: str = "default") -> list[dict]:
        return self._histories.get(session_id, [])

    def list_sessions(self) -> list[dict]:
        sessions = []
        for sid, history in self._histories.items():
            user_msgs = [m for m in history if m["role"] == "user"]
            preview = user_msgs[0]["content"][:60] if user_msgs else ""
            title = self._session_titles.get(sid, preview or "Nova conversa")
            sessions.append({
                "session_id": sid,
                "title": title,
                "message_count": len([m for m in history if m["role"] != "system"]),
            })
        return sessions

    def rename_session(self, session_id: str, title: str) -> None:
        self._session_titles[session_id] = title
