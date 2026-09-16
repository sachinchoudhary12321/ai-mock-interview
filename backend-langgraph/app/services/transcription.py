from groq import Groq
from app.config import settings

_client = Groq(api_key=settings.GROQ_API_KEY)


def transcribe_audio(filepath: str) -> str:
    with open(filepath, "rb") as f:
        result = _client.audio.transcriptions.create(
            file=f,
            model=settings.STT_MODEL,
            response_format="text",
        )
    return str(result).strip()
