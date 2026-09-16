import os
from pypdf import PdfReader
from docx import Document

from app.services.groq_client import chat_json


def extract_text(filepath: str) -> str:
    """Extract raw text from a PDF or DOCX file based on its extension."""
    ext = os.path.splitext(filepath)[1].lower()

    if ext == ".pdf":
        reader = PdfReader(filepath)
        pages_text = [page.extract_text() or "" for page in reader.pages]
        return "\n".join(pages_text).strip()

    if ext == ".docx":
        doc = Document(filepath)
        paragraphs = [p.text for p in doc.paragraphs]
        return "\n".join(paragraphs).strip()

    raise ValueError(f"Unsupported resume file type: {ext}. Use PDF or DOCX.")


PROFILE_SYSTEM_PROMPT = """You are a resume parser. Given raw resume text, extract a \
structured candidate profile. Always respond with a single JSON object with EXACTLY \
these keys:

{
  "candidate_name": string or null,
  "target_role": string,        // infer the most likely role being targeted if not explicit, e.g. "Data Engineer", "Frontend Developer", "AI/ML Engineer"
  "skills": [string],            // technical skills, tools, languages, frameworks
  "projects": [string],          // short project names/titles, not long descriptions
  "experience_level": string,   // e.g. "Fresher", "1 year", "3+ years"
  "education": [string]          // degree + institution, one entry per item
}

Do not include any text outside the JSON object."""


def parse_resume_profile(raw_text: str) -> dict:
    """Use the LLM to turn raw resume text into a structured profile dict."""
    user_prompt = f"Resume text:\n\n{raw_text[:8000]}"  # guard against extremely long resumes
    profile = chat_json(PROFILE_SYSTEM_PROMPT, user_prompt, temperature=0.2)

    # Defensive defaults in case the model omits a key
    profile.setdefault("candidate_name", None)
    profile.setdefault("target_role", "Software Engineer")
    profile.setdefault("skills", [])
    profile.setdefault("projects", [])
    profile.setdefault("experience_level", "Fresher")
    profile.setdefault("education", [])
    return profile
