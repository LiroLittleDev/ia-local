"""
Serviço de memória persistente para aprendizado contínuo.

Armazena fatos, preferências, resumos de conversa e frequência de tópicos
em um arquivo JSON local. A IA usa essas memórias para contextualizar
respostas futuras, evoluindo com o tempo.
"""

import json
import os
import uuid
from datetime import datetime
from pathlib import Path

from app.config import settings
from app.utils.logger import get_logger

logger = get_logger(__name__)

DEFAULT_BRAIN = {
    "user_profile": {
        "name": None,
        "language": "pt-br",
        "interests": [],
        "preferences": {},
    },
    "facts": [],
    "conversation_summaries": [],
    "topic_frequency": {},
}


class MemoryService:
    def __init__(self) -> None:
        self._memory_path = getattr(settings, "MEMORY_PATH", "./data/memory")
        self._brain_file = os.path.join(self._memory_path, "brain.json")
        self._brain: dict = self._load_brain()
        logger.info(
            f"MemoryService inicializado — {len(self._brain['facts'])} fatos, "
            f"{len(self._brain['conversation_summaries'])} resumos"
        )

    def _load_brain(self) -> dict:
        os.makedirs(self._memory_path, exist_ok=True)
        if os.path.exists(self._brain_file):
            try:
                with open(self._brain_file, "r", encoding="utf-8") as f:
                    data = json.load(f)
                # Garantir que todas as chaves existam
                for key, default in DEFAULT_BRAIN.items():
                    if key not in data:
                        data[key] = default
                return data
            except (json.JSONDecodeError, IOError) as e:
                logger.warning(f"Erro ao carregar brain.json, criando novo: {e}")
        return json.loads(json.dumps(DEFAULT_BRAIN))

    def _save_brain(self) -> None:
        os.makedirs(self._memory_path, exist_ok=True)
        with open(self._brain_file, "w", encoding="utf-8") as f:
            json.dump(self._brain, f, ensure_ascii=False, indent=2)

    # ── Fatos ──────────────────────────────────────

    def add_fact(self, content: str, category: str = "geral") -> dict:
        """Adiciona um fato aprendido à memória."""
        # Evitar duplicatas exatas
        for fact in self._brain["facts"]:
            if fact["content"].strip().lower() == content.strip().lower():
                logger.info(f"Fato duplicado ignorado: {content[:60]}")
                return fact

        fact = {
            "id": str(uuid.uuid4())[:8],
            "content": content.strip(),
            "category": category,
            "created_at": datetime.now().isoformat(),
            "relevance": 1.0,
        }
        self._brain["facts"].append(fact)
        self._save_brain()
        logger.info(f"Fato adicionado [{category}]: {content[:60]}")
        return fact

    def get_facts(self, category: str | None = None) -> list[dict]:
        facts = self._brain["facts"]
        if category:
            facts = [f for f in facts if f["category"] == category]
        return sorted(facts, key=lambda f: f.get("relevance", 0), reverse=True)

    def delete_fact(self, fact_id: str) -> bool:
        before = len(self._brain["facts"])
        self._brain["facts"] = [
            f for f in self._brain["facts"] if f["id"] != fact_id
        ]
        if len(self._brain["facts"]) < before:
            self._save_brain()
            logger.info(f"Fato deletado: {fact_id}")
            return True
        return False

    # ── Perfil do Usuário ──────────────────────────

    def update_profile(self, **kwargs) -> dict:
        profile = self._brain["user_profile"]
        for key, value in kwargs.items():
            if key in profile:
                if isinstance(profile[key], list) and isinstance(value, list):
                    # Merge sem duplicatas
                    existing = set(profile[key])
                    profile[key] = list(existing | set(value))
                elif isinstance(profile[key], dict) and isinstance(value, dict):
                    profile[key].update(value)
                else:
                    profile[key] = value
        self._save_brain()
        logger.info(f"Perfil atualizado: {kwargs}")
        return profile

    def get_profile(self) -> dict:
        return self._brain["user_profile"]

    # ── Resumos de Conversa ────────────────────────

    def add_summary(
        self, session_id: str, summary: str, topics: list[str]
    ) -> dict:
        entry = {
            "session_id": session_id,
            "summary": summary.strip(),
            "topics": topics,
            "created_at": datetime.now().isoformat(),
        }
        self._brain["conversation_summaries"].append(entry)

        # Atualizar frequência de tópicos
        for topic in topics:
            topic_lower = topic.lower().strip()
            self._brain["topic_frequency"][topic_lower] = (
                self._brain["topic_frequency"].get(topic_lower, 0) + 1
            )

        self._save_brain()
        logger.info(
            f"Resumo salvo para sessão {session_id}: {summary[:60]}..."
        )
        return entry

    def get_summaries(self, limit: int = 20) -> list[dict]:
        return self._brain["conversation_summaries"][-limit:]

    # ── Tópicos ────────────────────────────────────

    def get_top_topics(self, limit: int = 10) -> list[dict]:
        topics = self._brain["topic_frequency"]
        sorted_topics = sorted(topics.items(), key=lambda x: x[1], reverse=True)
        return [
            {"topic": t, "count": c} for t, c in sorted_topics[:limit]
        ]

    # ── Contexto para Injeção ──────────────────────

    def build_memory_context(self, max_facts: int = 10) -> str:
        """Constrói contexto de memória para injetar no system prompt."""
        parts = []

        # Perfil do usuário
        profile = self._brain["user_profile"]
        profile_parts = []
        if profile.get("name"):
            profile_parts.append(f"Nome do usuário: {profile['name']}")
        if profile.get("interests"):
            profile_parts.append(
                f"Interesses: {', '.join(profile['interests'])}"
            )
        if profile.get("preferences"):
            prefs = "; ".join(
                f"{k}: {v}" for k, v in profile["preferences"].items()
            )
            profile_parts.append(f"Preferências: {prefs}")
        if profile_parts:
            parts.append("PERFIL DO USUÁRIO:\n" + "\n".join(profile_parts))

        # Fatos relevantes
        facts = self.get_facts()[:max_facts]
        if facts:
            fact_lines = [f"- {f['content']}" for f in facts]
            parts.append(
                "FATOS APRENDIDOS SOBRE O USUÁRIO:\n" + "\n".join(fact_lines)
            )

        # Resumos recentes
        summaries = self.get_summaries(limit=5)
        if summaries:
            sum_lines = [f"- {s['summary']}" for s in summaries[-3:]]
            parts.append(
                "RESUMO DE CONVERSAS ANTERIORES:\n" + "\n".join(sum_lines)
            )

        if not parts:
            return ""

        return (
            "\n\n--- MEMÓRIA PERSISTENTE ---\n"
            "Use estas informações para personalizar suas respostas. "
            "Você se lembra de conversas anteriores com este usuário.\n\n"
            + "\n\n".join(parts)
            + "\n--- FIM DA MEMÓRIA ---\n"
        )

    # ── Estatísticas ───────────────────────────────

    def get_stats(self) -> dict:
        return {
            "total_facts": len(self._brain["facts"]),
            "total_summaries": len(self._brain["conversation_summaries"]),
            "total_topics": len(self._brain["topic_frequency"]),
            "top_topics": self.get_top_topics(5),
            "profile": self.get_profile(),
            "memory_file": os.path.abspath(self._brain_file),
        }

    # ── Reset ──────────────────────────────────────

    def clear_all(self) -> None:
        self._brain = json.loads(json.dumps(DEFAULT_BRAIN))
        self._save_brain()
        logger.info("Memória completamente limpa")
