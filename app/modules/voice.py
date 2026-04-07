import os
import tempfile
import wave

import numpy as np

from app.config import settings
from app.modules.base_module import BaseModule
from app.modules.chat import ChatModule
from app.utils.logger import get_logger

logger = get_logger(__name__)


class VoiceModule(BaseModule):
    def __init__(self) -> None:
        self._chat = ChatModule()
        self._whisper_model = None
        self._tts_engine = None
        logger.info("VoiceModule inicializado")

    @property
    def name(self) -> str:
        return "voice"

    def _load_whisper(self):
        if self._whisper_model is None:
            import whisper

            logger.info(f"Carregando modelo Whisper: {settings.WHISPER_MODEL}")
            self._whisper_model = whisper.load_model(settings.WHISPER_MODEL)
        return self._whisper_model

    def _load_tts(self):
        if self._tts_engine is None:
            import pyttsx3

            self._tts_engine = pyttsx3.init()
            self._tts_engine.setProperty("rate", settings.TTS_RATE)
        return self._tts_engine

    def transcrever_audio(self, audio_path: str) -> str:
        try:
            model = self._load_whisper()
            result = model.transcribe(audio_path, language=settings.WHISPER_LANGUAGE)
            text = result["text"].strip()
            logger.info(f"Transcrição: {text[:80]}...")
            return text
        except Exception as e:
            logger.error(f"Erro ao transcrever áudio: {e}")
            raise RuntimeError(f"Erro na transcrição: {e}") from e

    def transcrever_microfone(self, duracao: int = 5) -> str:
        try:
            import sounddevice as sd
        except ImportError:
            raise RuntimeError(
                "O módulo 'sounddevice' não está instalado. "
                "Instale com: pip install sounddevice"
            )

        logger.info(f"Gravando áudio do microfone por {duracao} segundos...")
        sample_rate = 16000
        audio_data = sd.rec(
            int(duracao * sample_rate),
            samplerate=sample_rate,
            channels=1,
            dtype="int16",
        )
        sd.wait()

        tmp = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
        try:
            with wave.open(tmp.name, "wb") as wf:
                wf.setnchannels(1)
                wf.setsampwidth(2)
                wf.setframerate(sample_rate)
                wf.writeframes(audio_data.tobytes())
            return self.transcrever_audio(tmp.name)
        finally:
            os.unlink(tmp.name)

    def falar(self, texto: str) -> None:
        try:
            engine = self._load_tts()
            engine.say(texto)
            engine.runAndWait()
            logger.info("TTS concluído")
        except Exception as e:
            logger.error(f"Erro no TTS: {e}")
            raise RuntimeError(f"Erro ao sintetizar voz: {e}") from e

    def processar(self, entrada: str = None, **kwargs) -> str:
        usar_microfone: bool = kwargs.get("usar_microfone", False)

        if usar_microfone:
            duracao: int = kwargs.get("duracao", 5)
            texto = self.transcrever_microfone(duracao)
        elif entrada:
            texto = self.pre_processar(entrada)
        else:
            return "Nenhuma entrada fornecida. Forneça texto ou use o microfone."

        resposta = self._chat.processar(texto)

        try:
            self.falar(resposta)
        except Exception as e:
            logger.warning(f"Não foi possível falar a resposta: {e}")

        return resposta
