import re
import uuid

from langgraph.types import interrupt

from app.config import settings
from app.graph.state import InterviewState
from app.graph.chains import question_chain, eval_chain

FILLER_PATTERNS = {
    "um": r"\bum+\b",
    "uh": r"\buh+\b",
    "like": r"\blike\b",
}


def _count_filler_words(transcript: str) -> dict:
    text_lower = transcript.lower()
    counts = {key: len(re.findall(pattern, text_lower)) for key, pattern in FILLER_PATTERNS.items()}
    words = text_lower.split()
    repeated = 0
    for n in (1, 2, 3):
        for i in range(len(words) - 2 * n + 1):
            if words[i:i + n] == words[i + n:i + 2 * n]:
                repeated += 1
    counts["repeated_phrases"] = repeated
    return counts


def _build_history_text(history: list[dict]) -> str:
    if not history:
        return "This is the first question of the interview."
    lines = []
    for i, qa in enumerate(history, 1):
        line = f"Q{i} [{qa['category']}/{qa['difficulty']}]: {qa['question_text']}"
        if qa.get("transcript"):
            line += f"\nCandidate: {qa['transcript'][:300]}"
        if qa.get("evaluation"):
            ev = qa["evaluation"]
            line += f"\nScores — content: {ev.get('content_score')}, clarity: {ev.get('clarity_score')}"
        lines.append(line)
    return "\n\n".join(lines)


def _difficulty_guidance(hint) -> str:
    if hint == "raise":
        return "Candidate is performing well — increase difficulty for this question."
    if hint == "lower":
        return "Candidate is struggling — ease up or ask a clarifying fundamentals question."
    return "Keep difficulty steady relative to the previous question."


# ---------- Nodes ----------
#
# VERIFIED DESIGN: generate_question_node has NO interrupt() — runs to completion
# and is checkpointed as done. await_answer_node contains ONLY interrupt() so
# re-running it from the top on resume is harmless (no LLM call before interrupt).
# See graph.py comments for full explanation.

def generate_question_node(state: InterviewState) -> dict:
    """
    Generate next question. Also generates reference_answer + expected_components
    (FIX 3) which are stored in state and passed to evaluate_answer_node later.
    No interrupt() here — safe from duplicate LLM calls on resume.
    """
    profile = state["profile"]
    history_text = _build_history_text(state["history"])
    guidance = _difficulty_guidance(state.get("next_difficulty_hint"))

    result = question_chain.invoke({
        "target_role": profile["target_role"],
        "experience_level": profile["experience_level"],
        "skills": ", ".join(profile["skills"]),
        "projects": ", ".join(profile["projects"]),
        "history_text": history_text,
        "difficulty_guidance": guidance,
    })

    new_record = {
        "question_id": str(uuid.uuid4()),
        "question_text": result.text,
        "category": result.category,
        "difficulty": result.difficulty,
        "reference_answer": result.reference_answer,       # FIX 3: stored for evaluator
        "expected_components": result.expected_components, # FIX 3b: stored for evaluator
        "transcript": None,
        "evaluation": None,
    }

    return {"history": state["history"] + [new_record]}


def await_answer_node(state: InterviewState) -> dict:
    """
    Only contains interrupt() — safe to re-run from top on resume since
    nothing precedes the interrupt call. Receives transcript via Command(resume=).
    """
    current = state["history"][-1]

    transcript = interrupt({
        "question_id": current["question_id"],
        "question_text": current["question_text"],
        "category": current["category"],
        "difficulty": current["difficulty"],
    })

    updated = {**current, "transcript": transcript}
    return {"history": state["history"][:-1] + [updated]}


def evaluate_answer_node(state: InterviewState) -> dict:
    """
    Evaluate the answer using:
    - reference_answer as ground truth (FIX 3)
    - expected_components for completeness scoring (FIX 3b)
    - candidate resume profile for tailored suggested answers (FIX resume)
    - filler word counts from Python (always exact)
    Uses temperature=0.0 eval_chain for deterministic scores (FIX 2).
    """
    profile = state["profile"]
    history = state["history"]
    current = history[-1]
    transcript = current["transcript"]

    filler_counts = _count_filler_words(transcript)
    pace_description = f"{len(transcript.split())} words"

    eval_result = eval_chain.invoke({
        "category": current["category"],
        "question_text": current["question_text"],

        # FIX 3: ground truth reference
        "reference_answer": current["reference_answer"],
        "expected_components": current["expected_components"],

        # FIX resume: candidate's own stack for tailored feedback
        "candidate_skills": ", ".join(profile["skills"]),
        "candidate_projects": ", ".join(profile["projects"]),

        "transcript": transcript,
        "filler_counts": filler_counts,
        "pace_description": pace_description,
    })

    evaluation_dict = eval_result.model_dump()
    evaluation_dict["filler_word_count"] = filler_counts

    updated = {**current, "evaluation": evaluation_dict}
    new_history = history[:-1] + [updated]

    return {
        "history": new_history,
        "last_evaluation": evaluation_dict,
    }


def route_after_answer(state: InterviewState) -> str:
    if len(state["history"]) >= state["max_questions"]:
        return "complete"
    return "continue"


def set_difficulty_hint_node(state: InterviewState) -> dict:
    ev = state["last_evaluation"]
    avg = (ev["content_score"] + ev["clarity_score"]) / 2
    if avg > settings.SCORE_RAISE_DIFFICULTY_ABOVE:
        hint = "raise"
    elif avg < settings.SCORE_LOWER_DIFFICULTY_BELOW:
        hint = "lower"
    else:
        hint = "steady"
    return {"next_difficulty_hint": hint}


def mark_complete_node(state: InterviewState) -> dict:
    return {"status": "completed"}
