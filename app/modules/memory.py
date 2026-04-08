"""
Módulo de aprendizado automático.

Usa o próprio LLM para extrair informações de conversas,
gerando fatos, preferências e resumos que são armazenados
na memória persistente.
"""

import json
import re

from app.services.llm_service import LLMService
from app.services.memory import MemoryService
from app.utils.logger import get_logger

logger = get_logger(__name__)

EXTRACT_PROMPT = """Analise a conversa abaixo entre o usuário e a IA. Extraia informações relevantes em formato JSON.

REGRAS:
- Extraia APENAS informações explícitas da conversa, não invente nada
- Se o usuário mencionou seu nome, profissão, interesses, preferências, etc., capture
- Identifique os tópicos principais da conversa
- Crie um resumo curto (1-2 frases) da conversa
- Se não houver informação em algum campo, deixe vazio

Responda APENAS com o JSON, sem texto adicional:
{{
    "user_name": null ou "nome se mencionado",
    "interests": ["lista", "de", "interesses mencionados"],
    "preferences": {{"chave": "valor se mencionado"}},
    "facts": ["fato 1 sobre o usuário", "fato 2"],
    "topics": ["tópico1", "tópico2"],
    "summary": "Resumo curto da conversa"
}}

CONVERSA:
{conversation}

JSON:"""


class LearningEngine:
    def __init__(self) -> None:
        self._llm = LLMService()
        self._memory = MemoryService()
        logger.info("LearningEngine inicializado")

    @property
    def memory(self) -> MemoryService:
        return self._memory

    def extract_from_conversation(
        self, messages: list[dict], session_id: str
    ) -> dict:
        """Extrai aprendizados de uma lista de mensagens usando o LLM."""
        # Filtrar mensagens de sistema
        user_msgs = [
            m for m in messages if m["role"] in ("user", "assistant")
        ]
        if len(user_msgs) < 2:
            return {"status": "skipped", "reason": "conversa muito curta"}

        # Formatar conversa
        conversation_text = "\n".join(
            f"{'Usuário' if m['role'] == 'user' else 'IA'}: {m['content']}"
            for m in user_msgs[-20:]  # Últimas 20 mensagens no máximo
        )

        prompt = EXTRACT_PROMPT.format(conversation=conversation_text)

        try:
            raw = self._llm.generate(prompt)
            data = self._parse_json_response(raw)
            if not data:
                return {"status": "error", "reason": "resposta não-JSON do LLM"}

            learned = self._apply_learnings(data, session_id)
            logger.info(
                f"Aprendizado extraído da sessão {session_id}: {learned}"
            )
            return {"status": "ok", "learned": learned}

        except Exception as e:
            logger.error(f"Erro ao extrair aprendizados: {e}")
            return {"status": "error", "reason": str(e)}

    def _parse_json_response(self, raw: str) -> dict | None:
        """Tenta parsear JSON da resposta do LLM."""
        # Tentar extrair JSON de blocos ```json ... ```
        match = re.search(r"```json\s*(.*?)\s*```", raw, re.DOTALL)
        if match:
            raw = match.group(1)

        # Tentar extrair JSON de { ... }
        match = re.search(r"\{.*\}", raw, re.DOTALL)
        if match:
            raw = match.group(0)

        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            logger.warning(f"Falha ao parsear JSON do LLM: {raw[:200]}")
            return None

    def _apply_learnings(self, data: dict, session_id: str) -> dict:
        """Aplica os aprendizados extraídos na memória."""
        learned = {"facts": 0, "profile_updates": 0, "summary": False}

        # Atualizar nome
        if data.get("user_name"):
            self._memory.update_profile(name=data["user_name"])
            learned["profile_updates"] += 1

        # Atualizar interesses
        if data.get("interests") and isinstance(data["interests"], list):
            valid = [i for i in data["interests"] if isinstance(i, str) and i.strip()]
            if valid:
                self._memory.update_profile(interests=valid)
                learned["profile_updates"] += 1

        # Atualizar preferências
        if data.get("preferences") and isinstance(data["preferences"], dict):
            valid = {
                k: v
                for k, v in data["preferences"].items()
                if isinstance(k, str) and isinstance(v, str)
            }
            if valid:
                self._memory.update_profile(preferences=valid)
                learned["profile_updates"] += 1

        # Adicionar fatos
        if data.get("facts") and isinstance(data["facts"], list):
            for fact in data["facts"]:
                if isinstance(fact, str) and fact.strip():
                    self._memory.add_fact(fact, category="auto")
                    learned["facts"] += 1

        # Adicionar resumo
        topics = data.get("topics", [])
        if not isinstance(topics, list):
            topics = []
        topics = [t for t in topics if isinstance(t, str) and t.strip()]

        summary = data.get("summary", "")
        if isinstance(summary, str) and summary.strip():
            self._memory.add_summary(session_id, summary, topics)
            learned["summary"] = True

        return learned

    def should_learn(self, messages: list[dict]) -> bool:
        """Avalia se a conversa tem conteúdo suficiente para aprender."""
        user_msgs = [m for m in messages if m["role"] == "user"]
        if len(user_msgs) < 2:
            return False
        # Pelo menos 100 chars de conteúdo total do usuário
        total_chars = sum(len(m["content"]) for m in user_msgs)
        return total_chars >= 100

        return learned

    def should_learn(self, message_count: int) -> bool:
        """Determina se deve executar aprendizado automático."""
        interval = getattr(settings, "MEMORY_LEARN_INTERVAL", 5)
        return message_count > 0 and message_count % interval == 0


# Importar settings aqui para evitar circular
from app.config import settings  # noqa: E402
