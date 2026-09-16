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
ALLOWED = {".pdf", ".docx"}


@router.post("/upload", response_model=ResumeResponse)
async def upload_resume(file: UploadFile = File(...), db: Session = Depends(get_db)):
    ext = os.path.splitext(file.filename)[1].lower()
    if ext not in ALLOWED:
        raise HTTPException(400, "Only PDF and DOCX files are supported.")

    os.makedirs(settings.RESUME_STORAGE_DIR, exist_ok=True)
    path = os.path.join(settings.RESUME_STORAGE_DIR, f"{os.urandom(8).hex()}{ext}")
    with open(path, "wb") as f:
        shutil.copyfileobj(file.file, f)

    try:
        raw = extract_text(path)
        if not raw or len(raw.strip()) < 30:
            raise HTTPException(422, "Could not extract readable text. Upload a text-based PDF.")
        profile = parse_resume_profile(raw)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(422, f"Could not read this file as PDF/DOCX: {e}")

    resume = Resume(
        filename=file.filename, raw_text=raw,
        candidate_name=profile.get("candidate_name"),
        target_role=profile.get("target_role"),
        skills=profile.get("skills"),
        projects=profile.get("projects"),
        experience_level=profile.get("experience_level"),
        education=profile.get("education"),
    )
    db.add(resume); db.commit(); db.refresh(resume)

    return ResumeResponse(
        id=resume.id, filename=resume.filename,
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
    r = db.query(Resume).filter(Resume.id == resume_id).first()
    if not r:
        raise HTTPException(404, "Resume not found.")
    return ResumeResponse(
        id=r.id, filename=r.filename,
        profile=ResumeProfile(
            candidate_name=r.candidate_name, target_role=r.target_role,
            skills=r.skills or [], projects=r.projects or [],
            experience_level=r.experience_level, education=r.education or [],
        ),
    )
