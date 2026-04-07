from fastapi import APIRouter, File, UploadFile
from fastapi.responses import JSONResponse

from app.config import settings
from app.modules.voice import VoiceModule
from app.utils.file_handler import save_upload

router = APIRouter()
_voice = VoiceModule()


@router.post("/transcribe")
async def transcribe_audio(audio_file: UploadFile = File(...)) -> dict:
    content = await audio_file.read()
    saved_path = save_upload(content, audio_file.filename, "data/audio")
    try:
        transcription = _voice.transcrever_audio(saved_path)
        return {"transcription": transcription, "language": settings.WHISPER_LANGUAGE}
    except RuntimeError as e:
        return JSONResponse(
            status_code=500,
            content={"error": str(e), "dica": "Verifique se o FFmpeg está instalado e reinicie o terminal."},
        )
