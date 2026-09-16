import os

from fastapi import APIRouter, HTTPException, Depends
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Interview, Resume, Question
from app.schemas import FinalReportResponse, AnswerReportItem, ScoreBreakdown

router = APIRouter(prefix="/api/report", tags=["report"])

SCORE_FIELDS = [
    "alignment_score", "content_score", "clarity_score",
    "communication_score", "pronunciation_score", "confidence_score",
]


@router.get("/{interview_id}", response_model=FinalReportResponse)
def get_final_report(interview_id: str, db: Session = Depends(get_db)):
    interview = db.query(Interview).filter(Interview.id == interview_id).first()
    if not interview:
        raise HTTPException(status_code=404, detail="Interview not found.")

    resume = db.query(Resume).filter(Resume.id == interview.resume_id).first()

    answered_questions = [q for q in interview.questions if q.answer is not None]
    if not answered_questions:
        raise HTTPException(status_code=400, detail="No answered questions yet for this interview.")

    sums = {field: 0 for field in SCORE_FIELDS}
    items = []

    for q in sorted(answered_questions, key=lambda x: x.order_index):
        a = q.answer
        for field in SCORE_FIELDS:
            sums[field] += getattr(a, field)

        items.append(AnswerReportItem(
            question_id=q.id,
            question_text=q.text,
            category=q.category,
            difficulty=q.difficulty,
            transcript=a.transcript,
            audio_filepath=a.audio_filepath,
            alignment_score=a.alignment_score,
            content_score=a.content_score,
            clarity_score=a.clarity_score,
            communication_score=a.communication_score,
            pronunciation_score=a.pronunciation_score,
            confidence_score=a.confidence_score,
            strengths=a.strengths or [],
            weaknesses=a.weaknesses or [],
            suggested_answer=a.suggested_answer or "",
        ))

    n = len(answered_questions)
    breakdown = ScoreBreakdown(
        alignment=round(sums["alignment_score"] / n, 1),
        content=round(sums["content_score"] / n, 1),
        clarity=round(sums["clarity_score"] / n, 1),
        communication=round(sums["communication_score"] / n, 1),
        pronunciation=round(sums["pronunciation_score"] / n, 1),
        confidence=round(sums["confidence_score"] / n, 1),
    )
    overall = round(sum(breakdown.model_dump().values()) / 6, 1)

    # Persist aggregate on the interview row for quick future lookups
    interview.overall_score = int(overall)
    interview.score_breakdown = breakdown.model_dump()
    db.commit()

    return FinalReportResponse(
        interview_id=interview.id,
        candidate_name=resume.candidate_name if resume else None,
        target_role=resume.target_role if resume else None,
        overall_score=overall,
        score_breakdown=breakdown,
        questions=items,
    )


@router.get("/audio/{question_id}")
def get_answer_audio(question_id: str, db: Session = Depends(get_db)):
    question = db.query(Question).filter(Question.id == question_id).first()
    if not question or not question.answer:
        raise HTTPException(status_code=404, detail="Audio not found.")

    path = question.answer.audio_filepath
    if not os.path.exists(path):
        raise HTTPException(status_code=404, detail="Audio file missing on disk.")

    return FileResponse(path)
