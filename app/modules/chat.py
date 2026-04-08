from app.config import settings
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
        self._message_counts: dict[str, int] = {}

        # Memória e aprendizado
        self._learning_engine = None
        if settings.MEMORY_ENABLED:
            from app.modules.memory import LearningEngine
            self._learning_engine = LearningEngine()
            logger.info("ChatModule inicializado com memória persistente")
        else:
            logger.info("ChatModule inicializado (memória desativada)")

    @property
    def name(self) -> str:
        return "chat"

    def processar(self, entrada: str, **kwargs) -> str:
        session_id: str = kwargs.get("session_id", "default")
        entrada = self.pre_processar(entrada)

        if session_id not in self._histories:
            # Construir system prompt com memória
            system_content = self._system_prompt
            if self._learning_engine:
                memory_ctx = self._learning_engine.memory.build_memory_context(
                    max_facts=settings.MEMORY_MAX_CONTEXT
                )
                if memory_ctx:
                    system_content += "\n" + memory_ctx
            self._histories[session_id] = [
                {"role": "system", "content": system_content}
            ]
            self._message_counts[session_id] = 0

        self._histories[session_id].append({"role": "user", "content": entrada})
        self._message_counts[session_id] = self._message_counts.get(session_id, 0) + 1

        try:
            resposta = self._llm.chat(self._histories[session_id])
        except Exception as e:
            logger.error(f"Erro no ChatModule: {e}")
            return f"Erro ao gerar resposta: {e}"

        self._histories[session_id].append(
            {"role": "assistant", "content": resposta}
        )

        # Aprendizado automático
        if (
            self._learning_engine
            and settings.MEMORY_AUTO_LEARN
            and self._message_counts[session_id] % settings.MEMORY_LEARN_INTERVAL == 0
        ):
            self._auto_learn(session_id)

        return resposta

    def clear_history(self, session_id: str = "default") -> None:
        # Aprender da conversa antes de limpar
        if self._learning_engine and session_id in self._histories:
            self._auto_learn(session_id)
        if session_id in self._histories:
            del self._histories[session_id]
        if session_id in self._session_titles:
            del self._session_titles[session_id]
        if session_id in self._message_counts:
            del self._message_counts[session_id]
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

    # ── Memória e Aprendizado ─────────────────────

    def _auto_learn(self, session_id: str) -> None:
        """Executa aprendizado automático em background."""
        if not self._learning_engine:
            return
        try:
            history = self._histories.get(session_id, [])
            result = self._learning_engine.extract_from_conversation(
                history, session_id
            )
            logger.info(f"Aprendizado automático [{session_id}]: {result}")
        except Exception as e:
            logger.warning(f"Erro no aprendizado automático: {e}")

    def force_learn(self, session_id: str = "default") -> dict:
        """Força o aprendizado para uma sessão específica."""
        if not self._learning_engine:
            return {"status": "disabled", "reason": "memória desativada"}
        history = self._histories.get(session_id, [])
        if not history:
            return {"status": "skipped", "reason": "sem histórico"}
        return self._learning_engine.extract_from_conversation(
            history, session_id
        )

    def get_memory_stats(self) -> dict:
        """Retorna estatísticas da memória."""
        if not self._learning_engine:
            return {"enabled": False}
        stats = self._learning_engine.memory.get_stats()
        stats["enabled"] = True
        return stats
