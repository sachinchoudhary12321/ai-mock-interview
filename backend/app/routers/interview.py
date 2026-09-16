from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.config import settings
from app.models import Resume, Interview, Question
from app.schemas import StartInterviewRequest, InterviewStateResponse, QuestionResponse
from app.services.question_gen import generate_next_question

router = APIRouter(prefix="/api/interview", tags=["interview"])


@router.post("/start", response_model=InterviewStateResponse)
def start_interview(payload: StartInterviewRequest, db: Session = Depends(get_db)):
    resume = db.query(Resume).filter(Resume.id == payload.resume_id).first()
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found.")

    interview = Interview(resume_id=resume.id, status="in_progress", current_question_index=0)
    db.add(interview)
    db.commit()
    db.refresh(interview)

    profile = {
        "target_role": resume.target_role,
        "experience_level": resume.experience_level,
        "skills": resume.skills or [],
        "projects": resume.projects or [],
    }

    first_question = generate_next_question(profile, previous_qa=[])

    question = Question(
        interview_id=interview.id,
        text=first_question["text"],
        category=first_question["category"],
        difficulty=first_question["difficulty"],
        order_index=0,
    )
    db.add(question)
    db.commit()
    db.refresh(question)

    return InterviewStateResponse(
        interview_id=interview.id,
        status=interview.status,
        current_question=QuestionResponse.model_validate(question),
        question_number=1,
        max_questions=settings.MAX_QUESTIONS,
    )


@router.get("/{interview_id}/state", response_model=InterviewStateResponse)
def get_interview_state(interview_id: str, db: Session = Depends(get_db)):
    interview = db.query(Interview).filter(Interview.id == interview_id).first()
    if not interview:
        raise HTTPException(status_code=404, detail="Interview not found.")

    current_question = None
    if interview.questions:
        for q in interview.questions:
            if q.order_index == interview.current_question_index:
                current_question = q
                break

    return InterviewStateResponse(
        interview_id=interview.id,
        status=interview.status,
        current_question=QuestionResponse.model_validate(current_question) if current_question else None,
        question_number=interview.current_question_index + 1,
        max_questions=settings.MAX_QUESTIONS,
    )
