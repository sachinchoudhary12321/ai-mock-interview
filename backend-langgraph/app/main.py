from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database import init_db
from app.graph.graph import init_graph, close_graph
from app.routers import resume, interview, answer, report


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    init_graph()
    yield
    close_graph()


app = FastAPI(
    title="Mock Interview API — LangGraph + GPT-OSS-120B",
    version="0.2.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        settings.FRONTEND_URL,
        "http://localhost:5173", "http://127.0.0.1:5173",
        "http://localhost:5174", "http://127.0.0.1:5174",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(resume.router)
app.include_router(interview.router)
app.include_router(answer.router)
app.include_router(report.router)


@app.get("/")
def root():
    return {"status": "ok", "service": "mock-interview-langgraph-v2",
            "model": settings.LLM_MODEL}


@app.get("/health")
def health():
    return {"status": "healthy", "groq_key_configured": bool(settings.GROQ_API_KEY),
            "model": settings.LLM_MODEL}
