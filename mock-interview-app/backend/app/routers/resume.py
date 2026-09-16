import os
import shutil

from fastapi import APIRouter, UploadFile, File, HTTPException, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.config import settings
from app.models import Resume
from app.schemas import ResumeResponse, ResumeProfile
from app.services.resume_parser import extract_text, parse_resume_profile

router = APIRouter(prefix="/api/resume", tags=["resume"])

ALLOWED_EXTENSIONS = {".pdf", ".docx"}


@router.post("/upload", response_model=ResumeResponse)
async def upload_resume(file: UploadFile = File(...), db: Session = Depends(get_db)):
    ext = os.path.splitext(file.filename)[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(status_code=400, detail="Only PDF and DOCX files are supported.")

    os.makedirs(settings.RESUME_STORAGE_DIR, exist_ok=True)

    resume_id_placeholder = os.urandom(8).hex()
    saved_path = os.path.join(settings.RESUME_STORAGE_DIR, f"{resume_id_placeholder}{ext}")

    with open(saved_path, "wb") as out_file:
        shutil.copyfileobj(file.file, out_file)

    try:
        raw_text = extract_text(saved_path)
        if not raw_text or len(raw_text.strip()) < 30:
            raise HTTPException(
                status_code=422,
                detail="Could not extract readable text from this file. "
                       "If it's a scanned/image-based PDF, please upload a text-based resume.",
            )

        profile = parse_resume_profile(raw_text)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to parse resume: {e}")

    resume = Resume(
        filename=file.filename,
        raw_text=raw_text,
        candidate_name=profile.get("candidate_name"),
        target_role=profile.get("target_role"),
        skills=profile.get("skills"),
        projects=profile.get("projects"),
        experience_level=profile.get("experience_level"),
        education=profile.get("education"),
    )
    db.add(resume)
    db.commit()
    db.refresh(resume)

    return ResumeResponse(
        id=resume.id,
        filename=resume.filename,
        profile=ResumeProfile(
            candidate_name=resume.candidate_name,
            target_role=resume.target_role,
            skills=resume.skills or [],
            projects=resume.projects or [],
            experience_level=resume.experience_level,
            education=resume.education or [],
        ),
    )


@router.get("/{resume_id}", response_model=ResumeResponse)
def get_resume(resume_id: str, db: Session = Depends(get_db)):
    resume = db.query(Resume).filter(Resume.id == resume_id).first()
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found.")

    return ResumeResponse(
        id=resume.id,
        filename=resume.filename,
        profile=ResumeProfile(
            candidate_name=resume.candidate_name,
            target_role=resume.target_role,
            skills=resume.skills or [],
            projects=resume.projects or [],
            experience_level=resume.experience_level,
            education=resume.education or [],
        ),
    )
