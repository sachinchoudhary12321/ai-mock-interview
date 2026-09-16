import json
from groq import Groq

from app.config import settings

_client = Groq(api_key=settings.GROQ_API_KEY)


def transcribe_audio(filepath: str) -> str:
    """Send an audio file to Groq Whisper and return the transcript text."""
    with open(filepath, "rb") as f:
        result = _client.audio.transcriptions.create(
            file=f,
            model=settings.STT_MODEL,
            response_format="text",
        )
    # response_format="text" returns a plain string already
    return str(result).strip()


def chat_json(system_prompt: str, user_prompt: str, temperature: float = 0.4) -> dict:
    """
    Call the Groq chat model and force a JSON object response.
    Raises ValueError if the model does not return valid JSON.
    """
    response = _client.chat.completions.create(
        model=settings.LLM_MODEL,
        temperature=temperature,
        response_format={"type": "json_object"},
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
    )
    raw = response.choices[0].message.content
    try:
        return json.loads(raw)
    except json.JSONDecodeError as e:
        raise ValueError(f"Groq did not return valid JSON: {raw[:500]}") from e
