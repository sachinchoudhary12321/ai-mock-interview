from typing import Optional
from pydantic import BaseModel


class ResumeProfile(BaseModel):
    candidate_name:   Optional[str] = None
    target_role:      Optional[str] = None
    skills:           list[str] = []
    projects:         list[str] = []
    experience_level: Optional[str] = None
    education:        list[str] = []


class ResumeResponse(BaseModel):
    id:       str
    filename: str
    profile:  ResumeProfile

    class Config:
        from_attributes = True


class StartInterviewRequest(BaseModel):
    resume_id: str


class QuestionResponse(BaseModel):
    id:          str
    text:        str
    category:    str
    difficulty:  str
    order_index: int

    class Config:
        from_attributes = True


class InterviewStateResponse(BaseModel):
    interview_id:     str
    status:           str
    current_question: Optional[QuestionResponse] = None
    question_number:  int
    max_questions:    int


class FillerWordCount(BaseModel):
    um:               int = 0
    uh:               int = 0
    like:             int = 0
    repeated_phrases: int = 0


class AnswerEvaluation(BaseModel):
    alignment_score:     int
    content_score:       int
    clarity_score:       int
    communication_score: int
    pronunciation_score: int
    confidence_score:    int
    components_covered:  list[str] = []   # FIX 3b
    components_missing:  list[str] = []   # FIX 3b
    strengths:           list[str]
    weaknesses:          list[str]
    suggested_answer:    str
    filler_word_count:   FillerWordCount


class SubmitAnswerResponse(BaseModel):
    transcript:         str
    evaluation:         AnswerEvaluation
    next_question:      Optional[QuestionResponse] = None
    interview_complete: bool


class AnswerReportItem(BaseModel):
    question_id:         str
    question_text:       str
    category:            str
    difficulty:          str
    transcript:          str
    audio_filepath:      str
    alignment_score:     int
    content_score:       int
    clarity_score:       int
    communication_score: int
    pronunciation_score: int
    confidence_score:    int
    components_covered:  list[str] = []
    components_missing:  list[str] = []
    strengths:           list[str]
    weaknesses:          list[str]
    suggested_answer:    str


class ScoreBreakdown(BaseModel):
    alignment:     float
    content:       float
    clarity:       float
    communication: float
    pronunciation: float
    confidence:    float


class FinalReportResponse(BaseModel):
    interview_id:    str
    candidate_name:  Optional[str]
    target_role:     Optional[str]
    overall_score:   float
    score_breakdown: ScoreBreakdown
    questions:       list[AnswerReportItem]
