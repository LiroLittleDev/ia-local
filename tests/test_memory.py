import json
import os
import tempfile
from unittest.mock import MagicMock, patch

import pytest

from app.services.memory import MemoryService


@pytest.fixture
def memory_service(tmp_path):
    """Cria um MemoryService com caminho temporário."""
    with patch("app.services.memory.settings") as mock_settings:
        mock_settings.MEMORY_PATH = str(tmp_path / "memory")
        service = MemoryService()
        yield service


def test_add_fact(memory_service: MemoryService):
    fact = memory_service.add_fact("Usuário gosta de Python", category="interesse")
    assert fact["content"] == "Usuário gosta de Python"
    assert fact["category"] == "interesse"
    assert "id" in fact


def test_add_fact_deduplication(memory_service: MemoryService):
    memory_service.add_fact("Fato único")
    memory_service.add_fact("Fato único")
    facts = memory_service.get_facts()
    assert len(facts) == 1


def test_get_facts_by_category(memory_service: MemoryService):
    memory_service.add_fact("Fato A", category="auto")
    memory_service.add_fact("Fato B", category="manual")
    memory_service.add_fact("Fato C", category="auto")

    auto_facts = memory_service.get_facts(category="auto")
    assert len(auto_facts) == 2

    manual_facts = memory_service.get_facts(category="manual")
    assert len(manual_facts) == 1


def test_delete_fact(memory_service: MemoryService):
    fact = memory_service.add_fact("Para deletar")
    assert memory_service.delete_fact(fact["id"]) is True
    assert memory_service.get_facts() == []


def test_delete_fact_not_found(memory_service: MemoryService):
    assert memory_service.delete_fact("inexistente") is False


def test_update_profile_name(memory_service: MemoryService):
    profile = memory_service.update_profile(name="Thiago")
    assert profile["name"] == "Thiago"


def test_update_profile_interests_merge(memory_service: MemoryService):
    memory_service.update_profile(interests=["Python"])
    profile = memory_service.update_profile(interests=["IA", "Python"])
    assert "Python" in profile["interests"]
    assert "IA" in profile["interests"]
    # Sem duplicatas
    assert len(profile["interests"]) == 2


def test_update_profile_preferences(memory_service: MemoryService):
    memory_service.update_profile(preferences={"estilo": "direto"})
    profile = memory_service.update_profile(preferences={"idioma": "pt-br"})
    assert profile["preferences"]["estilo"] == "direto"
    assert profile["preferences"]["idioma"] == "pt-br"


def test_add_summary(memory_service: MemoryService):
    summary = memory_service.add_summary(
        session_id="s1",
        summary="Conversa sobre deploy",
        topics=["docker", "deploy"],
    )
    assert summary["summary"] == "Conversa sobre deploy"
    assert summary["topics"] == ["docker", "deploy"]

    # Tópicos devem ser rastreados
    topics = memory_service.get_top_topics()
    topic_names = [t["topic"] for t in topics]
    assert "docker" in topic_names
    assert "deploy" in topic_names


def test_get_summaries_limit(memory_service: MemoryService):
    for i in range(10):
        memory_service.add_summary(f"s{i}", f"Resumo {i}", [f"t{i}"])

    summaries = memory_service.get_summaries(limit=5)
    assert len(summaries) == 5


def test_build_memory_context_empty(memory_service: MemoryService):
    context = memory_service.build_memory_context()
    assert context == ""


def test_build_memory_context_with_data(memory_service: MemoryService):
    memory_service.update_profile(name="Thiago")
    memory_service.add_fact("Gosta de programação")
    memory_service.add_summary("s1", "Conversa sobre IA", ["ia"])

    context = memory_service.build_memory_context()
    assert "MEMÓRIA PERSISTENTE" in context
    assert "Thiago" in context
    assert "Gosta de programação" in context
    assert "Conversa sobre IA" in context


def test_get_stats(memory_service: MemoryService):
    memory_service.add_fact("Fato 1")
    memory_service.add_summary("s1", "Resumo", ["t1"])

    stats = memory_service.get_stats()
    assert stats["total_facts"] == 1
    assert stats["total_summaries"] == 1
    assert stats["total_topics"] == 1


def test_clear_all(memory_service: MemoryService):
    memory_service.add_fact("Fato")
    memory_service.update_profile(name="Test")
    memory_service.add_summary("s1", "Resumo", ["t1"])

    memory_service.clear_all()

    assert memory_service.get_facts() == []
    assert memory_service.get_profile()["name"] is None
    assert memory_service.get_summaries() == []
    assert memory_service.get_top_topics() == []


def test_persistence(tmp_path):
    """Verifica que os dados persistem ao recriar o serviço."""
    with patch("app.services.memory.settings") as mock_settings:
        mock_settings.MEMORY_PATH = str(tmp_path / "memory")

        service1 = MemoryService()
        service1.add_fact("Fato persistente")
        service1.update_profile(name="Teste")

        # Recriar serviço do mesmo caminho
        service2 = MemoryService()
        facts = service2.get_facts()
        assert len(facts) == 1
        assert facts[0]["content"] == "Fato persistente"
        assert service2.get_profile()["name"] == "Teste"
