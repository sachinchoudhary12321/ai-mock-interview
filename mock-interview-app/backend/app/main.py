from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config import settings
from app.database import init_db
from app.routers import resume, interview, answer, report
from dotenv import load_dotenv
load_dotenv()

app = FastAPI(title="Mock Interview API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.FRONTEND_URL, "http://localhost:5173", "http://127.0.0.1:5173"],

    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(resume.router)
app.include_router(interview.router)
app.include_router(answer.router)
app.include_router(report.router)


@app.on_event("startup")
def on_startup():
    init_db()


@app.get("/")
def root():
    return {"status": "ok", "service": "mock-interview-api"}


@app.get("/health")
def health():
    return {"status": "healthy", "groq_key_configured": bool(settings.GROQ_API_KEY)}
