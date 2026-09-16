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
        raise HTTPException(404, "Interview not found.")

    resume = db.query(Resume).filter(Resume.id == interview.resume_id).first()
    answered = [q for q in interview.questions if q.answer is not None]
    if not answered:
        raise HTTPException(400, "No answered questions yet.")

    sums  = {f: 0 for f in SCORE_FIELDS}
    items = []

    for q in sorted(answered, key=lambda x: x.order_index):
        a = q.answer
        for f in SCORE_FIELDS:
            sums[f] += getattr(a, f)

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
            components_covered=a.components_covered or [],
            components_missing=a.components_missing or [],
            strengths=a.strengths or [],
            weaknesses=a.weaknesses or [],
            suggested_answer=a.suggested_answer or "",
        ))

    n = len(answered)
    breakdown = ScoreBreakdown(
        alignment=round(sums["alignment_score"]     / n, 1),
        content=round(sums["content_score"]         / n, 1),
        clarity=round(sums["clarity_score"]         / n, 1),
        communication=round(sums["communication_score"] / n, 1),
        pronunciation=round(sums["pronunciation_score"] / n, 1),
        confidence=round(sums["confidence_score"]   / n, 1),
    )
    overall = round(sum(breakdown.model_dump().values()) / 6, 1)

    interview.overall_score   = int(overall)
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
def get_audio(question_id: str, db: Session = Depends(get_db)):
    q = db.query(Question).filter(Question.id == question_id).first()
    if not q or not q.answer:
        raise HTTPException(404, "Audio not found.")
    p = q.answer.audio_filepath
    if not os.path.exists(p):
        raise HTTPException(404, "Audio file missing on disk.")
    return FileResponse(p)
