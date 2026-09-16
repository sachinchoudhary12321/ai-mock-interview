import re

from app.services.groq_client import chat_json

EVAL_SYSTEM_PROMPT = """You are an expert interview coach evaluating a candidate's \
spoken answer (provided to you as a transcript) to an interview question.

Score the answer on these dimensions, each 0-100:

1. alignment_score - Did the answer actually address the question asked? Is it relevant?
2. content_score - Technical correctness, depth, completeness, use of concrete examples.
3. clarity_score - Logical structure, coherence, flow, organization of ideas.
4. communication_score - Grammar, conciseness, lack of repetition. You will separately \
be given filler word counts and speech-pace data; factor those into this score, but do \
not invent grammar issues that aren't evident in the transcript.
5. pronunciation_score - Based ONLY on transcript intelligibility (e.g. whether the \
transcript reads as coherent words vs. garbled/unintelligible fragments, which would \
suggest unclear speech). Do NOT penalize for accent, dialect, or regional word choice \
under any circumstances. If the transcript is fully coherent text, this should default \
high (85-95) since you have no direct audio signal beyond transcription quality.
6. confidence_score - Based on hesitation patterns inferable from the transcript and the \
provided pause/pace metrics (filler words, restarts, trailing off). Do NOT use loudness \
(you have no access to it) and do not penalize accent or speech style.

Also provide:
- strengths: 2-3 short bullet points on what the candidate did well
- weaknesses: 2-3 short bullet points on what could improve
- suggested_answer: a brief (3-5 sentence) example of a strong answer to this question, \
tailored to the candidate's apparent experience level

Be fair and constructive. Do not penalize non-native phrasing, accent-related word \
choices, or grammatical quirks that don't impede understanding.

Respond with a single JSON object with EXACTLY these keys:
{
  "alignment_score": int,
  "content_score": int,
  "clarity_score": int,
  "communication_score": int,
  "pronunciation_score": int,
  "confidence_score": int,
  "strengths": [string],
  "weaknesses": [string],
  "suggested_answer": string
}
No text outside the JSON object."""

FILLER_PATTERNS = {
    "um": r"\bum+\b",
    "uh": r"\buh+\b",
    "like": r"\blike\b",
}


def count_filler_words(transcript: str) -> dict:
    """Simple regex-based filler word counter, plus a naive repeated-phrase heuristic."""
    text_lower = transcript.lower()
    counts = {
        key: len(re.findall(pattern, text_lower))
        for key, pattern in FILLER_PATTERNS.items()
    }

    # Naive repeated-phrase detection: look for any 2+ word phrase repeated immediately
    # after itself (covers stutters like "I think I think the..." or "the the model").
    words = text_lower.split()
    repeated = 0
    for n in (1, 2, 3):
        for i in range(len(words) - 2 * n + 1):
            phrase = words[i:i + n]
            next_phrase = words[i + n:i + 2 * n]
            if phrase == next_phrase:
                repeated += 1

    counts["repeated_phrases"] = repeated
    return counts


def estimate_pace_metrics(transcript: str, audio_duration_seconds: float) -> dict:
    """
    Rough words-per-minute and pause estimate, used only as supporting signal for the
    LLM's communication/confidence scoring (not a hard rule).
    """
    word_count = len(transcript.split())
    if audio_duration_seconds and audio_duration_seconds > 0:
        wpm = (word_count / audio_duration_seconds) * 60
    else:
        wpm = None
    return {"word_count": word_count, "words_per_minute": wpm}


def evaluate_answer(
    question_text: str,
    category: str,
    transcript: str,
    audio_duration_seconds: float,
) -> dict:
    filler_counts = count_filler_words(transcript)
    pace = estimate_pace_metrics(transcript, audio_duration_seconds)

    user_prompt = (
        f"Question ({category}): {question_text}\n\n"
        f"Candidate's transcribed answer:\n{transcript}\n\n"
        f"Filler word counts: {filler_counts}\n"
        f"Speech pace: {pace['word_count']} words"
        + (f", ~{pace['words_per_minute']:.0f} words/min" if pace["words_per_minute"] else "")
    )

    result = chat_json(EVAL_SYSTEM_PROMPT, user_prompt, temperature=0.3)

    # Defensive defaults
    for key in [
        "alignment_score", "content_score", "clarity_score",
        "communication_score", "pronunciation_score", "confidence_score",
    ]:
        result.setdefault(key, 50)
    result.setdefault("strengths", [])
    result.setdefault("weaknesses", [])
    result.setdefault("suggested_answer", "")

    result["filler_word_count"] = filler_counts
    return result
