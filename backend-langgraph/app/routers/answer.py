import os
import shutil

from fastapi import APIRouter, UploadFile, File, HTTPException, Depends
from sqlalchemy.orm import Session
from langgraph.types import Command

from app.database import get_db
from app.config import settings
from app.models import Interview, Question, Answer
from app.schemas import (
    SubmitAnswerResponse, AnswerEvaluation, FillerWordCount, QuestionResponse,
)
from app.graph.graph import get_graph
from app.services.transcription import transcribe_audio
from app.routers.interview import _interrupt_to_question

router = APIRouter(prefix="/api/answer", tags=["answer"])


@router.post("/{interview_id}/{question_id}/submit",
             response_model=SubmitAnswerResponse)
async def submit_answer(
    interview_id: str,
    question_id:  str,
    file: UploadFile = File(...),
    db:   Session    = Depends(get_db),
):
    interview = db.query(Interview).filter(Interview.id == interview_id).first()
    if not interview:
        raise HTTPException(404, "Interview not found.")
    if interview.status == "completed":
        raise HTTPException(400, "This interview is already completed.")

    graph  = get_graph()
    config = {"configurable": {"thread_id": interview.id}}
    snap   = graph.get_state(config)

    if not snap or not snap.tasks or not snap.tasks[0].interrupts:
        raise HTTPException(409, "Interview is not currently awaiting an answer.")

    pending = snap.tasks[0].interrupts[0].value
    if pending["question_id"] != question_id:
        raise HTTPException(409, "This question is not the one currently pending.")

    # Save audio
    os.makedirs(settings.AUDIO_STORAGE_DIR, exist_ok=True)
    ext  = os.path.splitext(file.filename or "answer.webm")[1] or ".webm"
    path = os.path.join(settings.AUDIO_STORAGE_DIR, f"{question_id}{ext}")
    with open(path, "wb") as f:
        shutil.copyfileobj(file.file, f)

    # Transcribe outside the graph — prevents replay issues
    try:
        transcript = transcribe_audio(path)
        if not transcript:
            raise HTTPException(422, "Transcription returned empty. Please re-record.")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, f"Transcription failed: {e}")

    # Resume graph with transcript
    try:
        result = graph.invoke(Command(resume=transcript), config=config)
    except Exception as e:
        raise HTTPException(500, f"Graph processing failed: {e}")

    history = result["history"]
    answered = next((qa for qa in reversed(history)
                     if qa["question_id"] == question_id), None)
    if not answered or answered["evaluation"] is None:
        raise HTTPException(500, "Could not find evaluation for submitted answer.")

    ev = answered["evaluation"]

    # Persist finalized Q&A to SQL so report router can read it without touching graph state
    q_row = Question(
        id=answered["question_id"],
        interview_id=interview.id,
        text=answered["question_text"],
        category=answered["category"],
        difficulty=answered["difficulty"],
        order_index=history.index(answered),
        reference_answer=answered.get("reference_answer"),
        expected_components=answered.get("expected_components"),
    )
    db.add(q_row)

    a_row = Answer(
        question_id=q_row.id,
        audio_filepath=path,
        transcript=transcript,
        audio_duration_seconds=0,
        alignment_score=ev["alignment_score"],
        content_score=ev["content_score"],
        clarity_score=ev["clarity_score"],
        communication_score=ev["communication_score"],
        pronunciation_score=ev["pronunciation_score"],
        confidence_score=ev["confidence_score"],
        components_covered=ev.get("components_covered", []),
        components_missing=ev.get("components_missing", []),
        strengths=ev["strengths"],
        weaknesses=ev["weaknesses"],
        suggested_answer=ev["suggested_answer"],
        filler_word_count=ev["filler_word_count"],
    )
    db.add(a_row)
    interview.current_question_index = len(history)

    interview_complete = result.get("status") == "completed"
    next_question: QuestionResponse | None = None

    if interview_complete:
        interview.status = "completed"
    else:
        interrupts = result.get("__interrupt__")
        if not interrupts:
            raise HTTPException(500, "Graph did not pause for next answer as expected.")
        next_question = _interrupt_to_question(interrupts[0].value, len(history) - 1)

    db.commit()

    return SubmitAnswerResponse(
        transcript=transcript,
        evaluation=AnswerEvaluation(
            alignment_score=ev["alignment_score"],
            content_score=ev["content_score"],
            clarity_score=ev["clarity_score"],
            communication_score=ev["communication_score"],
            pronunciation_score=ev["pronunciation_score"],
            confidence_score=ev["confidence_score"],
            components_covered=ev.get("components_covered", []),
            components_missing=ev.get("components_missing", []),
            strengths=ev["strengths"],
            weaknesses=ev["weaknesses"],
            suggested_answer=ev["suggested_answer"],
            filler_word_count=FillerWordCount(**ev["filler_word_count"]),
        ),
        next_question=next_question,
        interview_complete=interview_complete,
    )
