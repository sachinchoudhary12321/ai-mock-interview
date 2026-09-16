import os
from dotenv import load_dotenv

load_dotenv()


class Settings:
    GROQ_API_KEY: str = os.getenv("GROQ_API_KEY", "")
    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///./interview.db")
    FRONTEND_URL: str = os.getenv("FRONTEND_URL", "http://localhost:5173")

    # Storage paths
    RESUME_STORAGE_DIR: str = "app/storage/resumes"
    AUDIO_STORAGE_DIR: str = "app/storage/audio"

    # Groq models
    STT_MODEL: str = "whisper-large-v3"
    LLM_MODEL: str = "llama-3.3-70b-versatile"

    # Interview settings
    MAX_QUESTIONS: int = 8


settings = Settings()

if not settings.GROQ_API_KEY:
    print("WARNING: GROQ_API_KEY is not set. Add it to backend/.env")
