import uuid
from datetime import datetime

from sqlalchemy import Column, String, Text, DateTime, ForeignKey, Integer, JSON
from sqlalchemy.orm import relationship

from app.database import Base


def gen_uuid() -> str:
    return str(uuid.uuid4())


class Resume(Base):
    __tablename__ = "resumes"

    id = Column(String, primary_key=True, default=gen_uuid)
    filename = Column(String, nullable=False)
    raw_text = Column(Text, nullable=False)

    # Parsed profile fields
    candidate_name = Column(String, nullable=True)
    target_role = Column(String, nullable=True)
    skills = Column(JSON, nullable=True)        # list[str]
    projects = Column(JSON, nullable=True)       # list[str]
    experience_level = Column(String, nullable=True)  # e.g. "Fresher", "2 years"
    education = Column(JSON, nullable=True)      # list[str]

    created_at = Column(DateTime, default=datetime.utcnow)

    interviews = relationship("Interview", back_populates="resume", cascade="all, delete-orphan")


class Interview(Base):
    __tablename__ = "interviews"

    id = Column(String, primary_key=True, default=gen_uuid)
    resume_id = Column(String, ForeignKey("resumes.id"), nullable=False)

    status = Column(String, default="in_progress")  # in_progress | completed
    current_question_index = Column(Integer, default=0)

    # Aggregate scores, filled in when interview completes
    overall_score = Column(Integer, nullable=True)
    score_breakdown = Column(JSON, nullable=True)  # {alignment, content, clarity, communication, pronunciation, confidence}

    created_at = Column(DateTime, default=datetime.utcnow)
    completed_at = Column(DateTime, nullable=True)

    resume = relationship("Resume", back_populates="interviews")
    questions = relationship("Question", back_populates="interview", cascade="all, delete-orphan", order_by="Question.order_index")


class Question(Base):
    __tablename__ = "questions"

    id = Column(String, primary_key=True, default=gen_uuid)
    interview_id = Column(String, ForeignKey("interviews.id"), nullable=False)

    text = Column(Text, nullable=False)
    category = Column(String, nullable=False)    # technical | project | behavioral | problem_solving
    difficulty = Column(String, nullable=False)  # easy | medium | hard
    order_index = Column(Integer, nullable=False)

    created_at = Column(DateTime, default=datetime.utcnow)

    interview = relationship("Interview", back_populates="questions")
    answer = relationship("Answer", back_populates="question", uselist=False, cascade="all, delete-orphan")


class Answer(Base):
    __tablename__ = "answers"

    id = Column(String, primary_key=True, default=gen_uuid)
    question_id = Column(String, ForeignKey("questions.id"), nullable=False)

    audio_filepath = Column(String, nullable=False)
    transcript = Column(Text, nullable=False)
    audio_duration_seconds = Column(Integer, nullable=True)

    # Scores (0-100)
    alignment_score = Column(Integer, nullable=True)
    content_score = Column(Integer, nullable=True)
    clarity_score = Column(Integer, nullable=True)
    communication_score = Column(Integer, nullable=True)
    pronunciation_score = Column(Integer, nullable=True)
    confidence_score = Column(Integer, nullable=True)

    strengths = Column(JSON, nullable=True)      # list[str]
    weaknesses = Column(JSON, nullable=True)     # list[str]
    suggested_answer = Column(Text, nullable=True)
    filler_word_count = Column(JSON, nullable=True)  # {"um": 3, "uh": 1, "like": 2}

    created_at = Column(DateTime, default=datetime.utcnow)

    question = relationship("Question", back_populates="answer")
