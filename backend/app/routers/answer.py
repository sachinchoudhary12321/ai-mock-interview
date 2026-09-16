import os
import shutil
import wave
import contextlib

from fastapi import APIRouter, UploadFile, File, HTTPException, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.config import settings
from app.models import Interview, Question, Answer, Resume
from app.schemas import SubmitAnswerResponse, AnswerEvaluation, FillerWordCount, QuestionResponse
from app.services.groq_client import transcribe_audio
from app.services.evaluator import evaluate_answer
from app.services.question_gen import generate_next_question

router = APIRouter(prefix="/api/answer", tags=["answer"])


def _estimate_duration_seconds(filepath: str) -> float:
    """
    Best-effort audio duration estimate. Works reliably for WAV; for other formats
    (webm/ogg from MediaRecorder) we fall back to a rough byte-size heuristic since
    we avoid pulling in ffmpeg as a hard dependency for the MVP.
    """
    ext = os.path.splitext(filepath)[1].lower()
    if ext == ".wav":
        try:
            with contextlib.closing(wave.open(filepath, "rb")) as wf:
                frames = wf.getnframes()
                rate = wf.getframerate()
                return frames / float(rate) if rate else 0.0
        except Exception:
            pass

    # Rough fallback: assume ~16kbps-ish voice webm/opus -> very approximate.
    # This is only used as a soft signal for pace estimation, not a scored metric.
    size_bytes = os.path.getsize(filepath)
    return max(size_bytes / 4000.0, 1.0)


@router.post("/{question_id}/submit", response_model=SubmitAnswerResponse)
async def submit_answer(
    question_id: str,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    question = db.query(Question).filter(Question.id == question_id).first()
    if not question:
        raise HTTPException(status_code=404, detail="Question not found.")

    interview = db.query(Interview).filter(Interview.id == question.interview_id).first()
    if not interview:
        raise HTTPException(status_code=404, detail="Interview not found.")

    if question.answer is not None:
        raise HTTPException(status_code=400, detail="This question has already been answered.")

    # Save audio file
    os.makedirs(settings.AUDIO_STORAGE_DIR, exist_ok=True)
    ext = os.path.splitext(file.filename or "answer.webm")[1] or ".webm"
    audio_filename = f"{question.id}{ext}"
    audio_path = os.path.join(settings.AUDIO_STORAGE_DIR, audio_filename)

    with open(audio_path, "wb") as out_file:
        shutil.copyfileobj(file.file, out_file)

    try:
        transcript = transcribe_audio(audio_path)
        if not transcript:
            raise HTTPException(
                status_code=422,
                detail="Transcription returned empty text. Please try recording your answer again.",
            )

        duration = _estimate_duration_seconds(audio_path)
        eval_result = evaluate_answer(
            question_text=question.text,
            category=question.category,
            transcript=transcript,
            audio_duration_seconds=duration,
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to process answer: {e}")

    answer = Answer(
        question_id=question.id,
        audio_filepath=audio_path,
        transcript=transcript,
        audio_duration_seconds=int(duration),
        alignment_score=eval_result["alignment_score"],
        content_score=eval_result["content_score"],
        clarity_score=eval_result["clarity_score"],
        communication_score=eval_result["communication_score"],
        pronunciation_score=eval_result["pronunciation_score"],
        confidence_score=eval_result["confidence_score"],
        strengths=eval_result["strengths"],
        weaknesses=eval_result["weaknesses"],
        suggested_answer=eval_result["suggested_answer"],
        filler_word_count=eval_result["filler_word_count"],
    )
    db.add(answer)
    db.commit()
    db.refresh(answer)

    evaluation = AnswerEvaluation(
        alignment_score=answer.alignment_score,
        content_score=answer.content_score,
        clarity_score=answer.clarity_score,
        communication_score=answer.communication_score,
        pronunciation_score=answer.pronunciation_score,
        confidence_score=answer.confidence_score,
        strengths=answer.strengths,
        weaknesses=answer.weaknesses,
        suggested_answer=answer.suggested_answer,
        filler_word_count=FillerWordCount(**answer.filler_word_count),
    )

    # Decide whether to generate the next question or end the interview
    next_index = question.order_index + 1
    if next_index >= settings.MAX_QUESTIONS:
        interview.status = "completed"
        interview.current_question_index = next_index
        db.commit()
        return SubmitAnswerResponse(
            transcript=transcript,
            evaluation=evaluation,
            next_question=None,
            interview_complete=True,
        )

    resume = db.query(Resume).filter(Resume.id == interview.resume_id).first()
    profile = {
        "target_role": resume.target_role,
        "experience_level": resume.experience_level,
        "skills": resume.skills or [],
        "projects": resume.projects or [],
    }

    previous_qa = []
    for q in sorted(interview.questions, key=lambda x: x.order_index):
        if q.answer:
            previous_qa.append({
                "question_text": q.text,
                "category": q.category,
                "difficulty": q.difficulty,
                "transcript": q.answer.transcript,
                "scores": {
                    "content_score": q.answer.content_score,
                    "clarity_score": q.answer.clarity_score,
                },
            })

    next_q_data = generate_next_question(profile, previous_qa)

    next_question = Question(
        interview_id=interview.id,
        text=next_q_data["text"],
        category=next_q_data["category"],
        difficulty=next_q_data["difficulty"],
        order_index=next_index,
    )
    db.add(next_question)
    interview.current_question_index = next_index
    db.commit()
    db.refresh(next_question)

    return SubmitAnswerResponse(
        transcript=transcript,
        evaluation=evaluation,
        next_question=QuestionResponse.model_validate(next_question),
        interview_complete=False,
    )
