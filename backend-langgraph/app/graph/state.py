from typing import TypedDict, Literal, Optional
from pydantic import BaseModel, Field


# ---------- Structured outputs ----------

class ResumeProfileExtraction(BaseModel):
    """Structured candidate profile extracted from resume text."""
    candidate_name: Optional[str] = Field(default=None)
    target_role: str = Field(description="Most likely target job role, inferred if not explicit.")
    skills: list[str] = Field(description="Technical skills, tools, languages, frameworks.")
    projects: list[str] = Field(description="Short project names/titles only.")
    experience_level: str = Field(description='e.g. "Fresher", "1 year", "3+ years".')
    education: list[str] = Field(description="Degree + institution, one entry per item.")


class NextQuestion(BaseModel):
    """The next interview question to ask the candidate."""
    text: str = Field(description="The question, phrased naturally as a human interviewer would ask.")
    category: Literal["technical", "project", "behavioral", "problem_solving"]
    difficulty: Literal["easy", "medium", "hard"]

    # FIX 3: Reference answer generated at question-creation time
    # This is passed into the evaluator as ground truth so it can judge
    # correctness against a known-good answer rather than its own memory alone.
    reference_answer: str = Field(
        description="A concise (4-6 sentence) model answer to this question. "
                    "This is used as ground truth for evaluating the candidate's response — "
                    "not shown to the candidate."
    )

    # FIX 3b: Expected components checklist — evaluator checks which ones the candidate covered
    expected_components: list[str] = Field(
        description="3-5 key points a complete answer MUST include. "
                    "Example: ['Define RAG', 'Contrast with fine-tuning', 'Give a use case example']. "
                    "Used to score completeness objectively."
    )


class AnswerEvaluation(BaseModel):
    """Evaluation of a candidate's spoken answer."""
    alignment_score: int = Field(description="0-100: did the answer address the question asked?")
    content_score: int = Field(description="0-100: technical correctness, depth, completeness.")
    clarity_score: int = Field(description="0-100: logical structure, coherence, flow.")
    communication_score: int = Field(description="0-100: grammar, conciseness, no repetition.")
    pronunciation_score: int = Field(
        description="0-100: transcript intelligibility only. NEVER penalize accent or dialect."
    )
    confidence_score: int = Field(
        description="0-100: hesitation patterns from transcript + pace. Never use loudness."
    )

    # FIX 3b: Explicit completeness tracking
    components_covered: list[str] = Field(
        description="Which expected_components the candidate actually addressed in their answer."
    )
    components_missing: list[str] = Field(
        description="Which expected_components the candidate missed or only partially covered."
    )

    strengths: list[str] = Field(description="2-3 specific bullet points on what the candidate did well.")
    weaknesses: list[str] = Field(description="2-3 specific, actionable bullet points on what to improve.")
    suggested_answer: str = Field(
        description="A strong 3-5 sentence answer using the candidate's own stack/projects where relevant."
    )


# ---------- Per-question record ----------

class QARecord(TypedDict):
    question_id: str
    question_text: str
    category: str
    difficulty: str
    reference_answer: str       # ground truth — not shown to user
    expected_components: list   # checklist for completeness scoring
    transcript: Optional[str]
    evaluation: Optional[dict]


# ---------- Candidate profile ----------

class CandidateProfile(TypedDict):
    target_role: str
    experience_level: str
    skills: list[str]
    projects: list[str]


# ---------- Graph state ----------

class InterviewState(TypedDict):
    interview_id: str
    profile: CandidateProfile
    max_questions: int

    history: list[QARecord]
    last_evaluation: Optional[dict]
    next_difficulty_hint: Optional[str]  # "raise" | "lower" | "steady"

    status: Literal["awaiting_question", "awaiting_answer", "completed"]
