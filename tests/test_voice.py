from unittest.mock import MagicMock, patch, call

import pytest

from app.modules.voice import VoiceModule


@pytest.fixture
def voice_module():
    with patch("app.modules.voice.ChatModule") as MockChat:
        chat_instance = MockChat.return_value
        chat_instance.processar.return_value = "Resposta de voz simulada"
        module = VoiceModule()
        yield module


@patch("app.modules.voice.whisper")
def test_transcrever_audio(mock_whisper_import, voice_module):
    with patch.object(voice_module, "_load_whisper") as mock_load:
        mock_model = MagicMock()
        mock_model.transcribe.return_value = {"text": "Texto transcrito do áudio"}
        mock_load.return_value = mock_model

        resultado = voice_module.transcrever_audio("audio.wav")

        assert resultado == "Texto transcrito do áudio"
        mock_model.transcribe.assert_called_once()


def test_falar_chama_engine(voice_module):
    with patch.object(voice_module, "_load_tts") as mock_load:
        mock_engine = MagicMock()
        mock_load.return_value = mock_engine

        voice_module.falar("Olá mundo")

        mock_engine.say.assert_called_once_with("Olá mundo")
        mock_engine.runAndWait.assert_called_once()
