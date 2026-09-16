import os
from dotenv import load_dotenv

load_dotenv()


class Settings:
    GROQ_API_KEY: str = os.getenv("GROQ_API_KEY", "")
    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///./interview.db")
    CHECKPOINT_DB_PATH: str = os.getenv("CHECKPOINT_DB_PATH", "./langgraph_checkpoints.sqlite")
    FRONTEND_URL: str = os.getenv("FRONTEND_URL", "http://localhost:5173")

    RESUME_STORAGE_DIR: str = "app/storage/resumes"
    AUDIO_STORAGE_DIR: str = "app/storage/audio"

    STT_MODEL: str = "whisper-large-v3"

    # Upgraded from llama-3.3-70b-versatile (deprecated June 2026)
    # openai/gpt-oss-120b = OpenAI's open-weight MoE, 120B params,
    # matches o4-mini on benchmarks, free tier on Groq
    LLM_MODEL: str = "openai/gpt-oss-120b"

    MAX_QUESTIONS: int = 8

    # Difficulty routing thresholds (avg content+clarity from last answer)
    SCORE_RAISE_DIFFICULTY_ABOVE: int = 75
    SCORE_LOWER_DIFFICULTY_BELOW: int = 50


settings = Settings()

if not settings.GROQ_API_KEY:
    print("WARNING: GROQ_API_KEY is not set. Add it to backend-langgraph/.env")
