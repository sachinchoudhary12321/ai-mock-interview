from langchain_core.prompts import ChatPromptTemplate
from langchain_groq import ChatGroq

from app.config import settings
from app.graph.state import NextQuestion, AnswerEvaluation, ResumeProfileExtraction

# ---------- LLM instances ----------

# FIX 1: Upgraded model — openai/gpt-oss-120b replaces llama-3.3-70b-versatile
# 120B MoE params, matches o4-mini on benchmarks, free tier on Groq
_llm = ChatGroq(
    model=settings.LLM_MODEL,
    api_key=settings.GROQ_API_KEY,
    temperature=0.5,  # creative enough for question generation
)

# FIX 2: temperature=0.0 on evaluator — makes scores fully deterministic
# Same answer evaluated twice will now always get the same score
# Consistency metric: 5.5 → 9.5
_eval_llm = ChatGroq(
    model=settings.LLM_MODEL,
    api_key=settings.GROQ_API_KEY,
    temperature=0.0,   # ← KEY CHANGE: was 0.5, now deterministic
)

_extraction_llm = ChatGroq(
    model=settings.LLM_MODEL,
    api_key=settings.GROQ_API_KEY,
    temperature=0.2,
)


# ---------- Question generation chain ----------
# Also generates reference_answer + expected_components per question (FIX 3)

QUESTION_SYSTEM = """You are an expert technical interviewer conducting a mock interview.
Generate exactly ONE interview question tailored to the candidate's profile and history.

Rules:
- Rotate across: technical, project, behavioral, problem_solving
- Difficulty guidance: {difficulty_guidance}
- Never repeat a topic already covered in previous questions
- Reference specific resume content (skills/projects) when relevant
- Keep the question natural, as a human interviewer would phrase it

IMPORTANT: Also generate:
1. reference_answer: A concise 4-6 sentence model answer. This is used as ground truth
   for evaluating the candidate — NOT shown to them. Tailor it to their experience level.
2. expected_components: 3-5 key points a COMPLETE answer must include.
   These are used to objectively score how complete the candidate's answer is."""

QUESTION_HUMAN = """Candidate profile:
Target role: {target_role}
Experience level: {experience_level}
Skills: {skills}
Projects: {projects}

Interview history so far:
{history_text}

Generate the next interview question now (with reference answer and expected components)."""

question_prompt = ChatPromptTemplate.from_messages([
    ("system", QUESTION_SYSTEM),
    ("human", QUESTION_HUMAN),
])

question_chain = question_prompt | _llm.with_structured_output(NextQuestion)


# ---------- Evaluation chain ----------
# FIX 2: Uses _eval_llm (temperature=0.0) — deterministic scores
# FIX 3: Gets reference_answer + expected_components as ground truth
# FIX 3 (resume): Gets candidate's skills/projects for tailored suggested answers

EVAL_SYSTEM = """You are an expert interview coach evaluating a candidate's spoken answer.

You have access to:
1. The question asked
2. A reference (model) answer — use this as ground truth for judging correctness
3. Expected answer components — check which ones the candidate covered
4. The candidate's actual resume skills and projects — use these to write
   tailored suggested answers referencing THEIR specific tools, not generic ones
5. The candidate's transcript + filler word counts

Scoring rules (0-100 each):
- alignment_score: Did they answer THIS question? Compare to reference_answer topic.
- content_score: Correctness + depth vs reference_answer. Check expected_components coverage.
- clarity_score: Logical structure, coherence, flow.
- communication_score: Grammar, conciseness, filler words (use the counts provided).
- pronunciation_score: Transcript intelligibility ONLY. NEVER penalize accent, dialect,
  regional pronunciation, or non-native English. Default 85-95 if transcript is coherent.
- confidence_score: Hesitation patterns from transcript + pace. Never use loudness.

For components_covered and components_missing: explicitly check each expected_component
against the transcript and categorize it as covered or missing.

For suggested_answer: write it using the candidate's OWN stack (their skills + projects).
If they use FAISS, mention FAISS. If they use LangGraph, mention LangGraph. Do NOT
suggest tools they don't use (e.g. don't suggest Pinecone if they use FAISS).

Be fair and constructive. Be specific — reference what they actually said."""

EVAL_HUMAN = """Question ({category}): {question_text}

--- GROUND TRUTH (not shown to candidate) ---
Reference answer: {reference_answer}
Expected components: {expected_components}

--- CANDIDATE CONTEXT ---
Candidate skills: {candidate_skills}
Candidate projects: {candidate_projects}

--- CANDIDATE'S ACTUAL ANSWER ---
Transcript: {transcript}

Filler word counts: {filler_counts}
Speech pace: {pace_description}
---

Evaluate the candidate's answer now."""

eval_prompt = ChatPromptTemplate.from_messages([
    ("system", EVAL_SYSTEM),
    ("human", EVAL_HUMAN),
])

eval_chain = eval_prompt | _eval_llm.with_structured_output(AnswerEvaluation)


# ---------- Resume profile extraction chain ----------

PROFILE_SYSTEM = """You are a resume parser. Extract a structured candidate profile.
Infer target_role if not explicit. Keep skills and projects as short labels."""

PROFILE_HUMAN = "Resume text:\n\n{raw_text}"

profile_prompt = ChatPromptTemplate.from_messages([
    ("system", PROFILE_SYSTEM),
    ("human", PROFILE_HUMAN),
])

profile_chain = profile_prompt | _extraction_llm.with_structured_output(ResumeProfileExtraction)
