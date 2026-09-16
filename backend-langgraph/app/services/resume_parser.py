import os
from pypdf import PdfReader
from docx import Document

from app.graph.chains import profile_chain


def extract_text(filepath: str) -> str:
    ext = os.path.splitext(filepath)[1].lower()
    if ext == ".pdf":
        reader = PdfReader(filepath)
        return "\n".join(p.extract_text() or "" for p in reader.pages).strip()
    if ext == ".docx":
        doc = Document(filepath)
        return "\n".join(p.text for p in doc.paragraphs).strip()
    raise ValueError(f"Unsupported file type: {ext}. Use PDF or DOCX.")


def parse_resume_profile(raw_text: str) -> dict:
    result = profile_chain.invoke({"raw_text": raw_text[:8000]})
    return result.model_dump()
