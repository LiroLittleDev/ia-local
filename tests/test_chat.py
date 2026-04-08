from unittest.mock import MagicMock, patch

import pytest

from app.modules.chat import ChatModule


@pytest.fixture
def chat_module():
    with patch("app.modules.chat.settings") as mock_settings:
        mock_settings.MEMORY_ENABLED = False
        mock_settings.MEMORY_AUTO_LEARN = False
        mock_settings.MEMORY_MAX_CONTEXT = 10
        mock_settings.MEMORY_LEARN_INTERVAL = 5
        with patch("app.modules.chat.LLMService") as MockLLM:
            instance = MockLLM.return_value
            instance.chat.return_value = "Resposta simulada do LLM"
            module = ChatModule()
            yield module


def test_processar_retorna_resposta(chat_module: ChatModule):
    resposta = chat_module.processar("Olá, tudo bem?", session_id="test1")
    assert resposta == "Resposta simulada do LLM"


def test_historico_incrementado(chat_module: ChatModule):
    chat_module.processar("Primeira mensagem", session_id="test2")
    history = chat_module.get_history("test2")
    # system + user + assistant = 3
    assert len(history) == 3
    assert history[1]["role"] == "user"
    assert history[1]["content"] == "Primeira mensagem"
    assert history[2]["role"] == "assistant"
    assert history[2]["content"] == "Resposta simulada do LLM"


def test_clear_history(chat_module: ChatModule):
    chat_module.processar("Msg", session_id="test3")
    assert len(chat_module.get_history("test3")) > 0
    chat_module.clear_history("test3")
    assert chat_module.get_history("test3") == []


def test_sessoes_isoladas(chat_module: ChatModule):
    chat_module.processar("Msg sessão A", session_id="a")
    chat_module.processar("Msg sessão B", session_id="b")

    history_a = chat_module.get_history("a")
    history_b = chat_module.get_history("b")

    assert any("sessão A" in m.get("content", "") for m in history_a)
    assert not any("sessão A" in m.get("content", "") for m in history_b)
    assert any("sessão B" in m.get("content", "") for m in history_b)
