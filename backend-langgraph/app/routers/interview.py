from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.config import settings
from app.models import Resume, Interview
from app.schemas import StartInterviewRequest, InterviewStateResponse, QuestionResponse
from app.graph.graph import get_graph

router = APIRouter(prefix="/api/interview", tags=["interview"])


def _interrupt_to_question(payload: dict, order_index: int) -> QuestionResponse:
    return QuestionResponse(
        id=payload["question_id"],
        text=payload["question_text"],
        category=payload["category"],
        difficulty=payload["difficulty"],
        order_index=order_index,
    )


@router.post("/start", response_model=InterviewStateResponse)
def start_interview(body: StartInterviewRequest, db: Session = Depends(get_db)):
    resume = db.query(Resume).filter(Resume.id == body.resume_id).first()
    if not resume:
        raise HTTPException(404, "Resume not found.")

    interview = Interview(resume_id=resume.id, status="in_progress",
                          current_question_index=0)
    db.add(interview); db.commit(); db.refresh(interview)

    initial_state = {
        "interview_id": interview.id,
        "profile": {
            "target_role":      resume.target_role      or "Software Engineer",
            "experience_level": resume.experience_level or "Fresher",
            "skills":           resume.skills           or [],
            "projects":         resume.projects         or [],
        },
        "max_questions":        settings.MAX_QUESTIONS,
        "history":              [],
        "last_evaluation":      None,
        "next_difficulty_hint": None,
        "status":               "awaiting_question",
    }

    try:
        result = get_graph().invoke(
            initial_state,
            config={"configurable": {"thread_id": interview.id}},
        )
    except Exception as e:
        raise HTTPException(500, f"Failed to generate first question: {e}")

    interrupts = result.get("__interrupt__")
    if not interrupts:
        raise HTTPException(500, "Graph did not pause for an answer as expected.")

    return InterviewStateResponse(
        interview_id=interview.id,
        status=interview.status,
        current_question=_interrupt_to_question(interrupts[0].value, 0),
        question_number=1,
        max_questions=settings.MAX_QUESTIONS,
    )


@router.get("/{interview_id}/state", response_model=InterviewStateResponse)
def get_interview_state(interview_id: str, db: Session = Depends(get_db)):
    interview = db.query(Interview).filter(Interview.id == interview_id).first()
    if not interview:
        raise HTTPException(404, "Interview not found.")

    if interview.status == "completed":
        return InterviewStateResponse(
            interview_id=interview.id, status="completed",
            current_question=None,
            question_number=interview.current_question_index,
            max_questions=settings.MAX_QUESTIONS,
        )

    config   = {"configurable": {"thread_id": interview.id}}
    snapshot = get_graph().get_state(config)
    if not snapshot or not snapshot.values:
        raise HTTPException(404, "No graph state found for this interview.")

    interrupts = snapshot.tasks[0].interrupts if snapshot.tasks else None
    if not interrupts:
        raise HTTPException(409, "Interview is not currently awaiting an answer.")

    history_len = len(snapshot.values.get("history", []))
    return InterviewStateResponse(
        interview_id=interview.id,
        status=interview.status,
        current_question=_interrupt_to_question(interrupts[0].value, history_len - 1),
        question_number=history_len,
        max_questions=settings.MAX_QUESTIONS,
    )
