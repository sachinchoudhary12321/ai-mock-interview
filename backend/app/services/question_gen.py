from app.services.groq_client import chat_json

QUESTION_SYSTEM_PROMPT = """You are an expert technical interviewer conducting a mock \
interview. Generate exactly ONE interview question at a time, tailored to the \
candidate's resume and how they've performed so far.

Rules:
- Categories to rotate across: technical, project, behavioral, problem_solving
- Difficulty: easy, medium, hard
- If the candidate's previous answers scored well (avg content+clarity > 75), \
increase difficulty. If they struggled (avg < 50), ease up or clarify fundamentals.
- Never repeat a topic already covered in previous questions.
- Reference specific resume content (skills/projects) when relevant, especially for \
project-based and technical questions.
- Keep the question concise and natural, as a human interviewer would phrase it.

Respond with a single JSON object with EXACTLY these keys:
{
  "text": string,
  "category": "technical" | "project" | "behavioral" | "problem_solving",
  "difficulty": "easy" | "medium" | "hard"
}
No text outside the JSON object."""


def generate_next_question(profile: dict, previous_qa: list[dict]) -> dict:
    """
    profile: parsed resume profile dict
    previous_qa: list of {question_text, category, difficulty, transcript, scores}
                 for all prior questions in this interview, in order.
    """
    history_lines = []
    if not previous_qa:
        history_lines.append("This is the first question of the interview.")
    else:
        for i, qa in enumerate(previous_qa, 1):
            history_lines.append(
                f"Q{i} [{qa['category']}/{qa['difficulty']}]: {qa['question_text']}\n"
                f"Candidate answer transcript: {qa['transcript'][:400]}\n"
                f"Scores - content: {qa['scores'].get('content_score')}, "
                f"clarity: {qa['scores'].get('clarity_score')}"
            )

    user_prompt = (
        f"Candidate profile:\n"
        f"Target role: {profile.get('target_role')}\n"
        f"Experience level: {profile.get('experience_level')}\n"
        f"Skills: {', '.join(profile.get('skills', []))}\n"
        f"Projects: {', '.join(profile.get('projects', []))}\n\n"
        f"Interview history so far:\n" + "\n\n".join(history_lines) + "\n\n"
        f"Generate the next interview question now."
    )

    question = chat_json(QUESTION_SYSTEM_PROMPT, user_prompt, temperature=0.6)

    question.setdefault("category", "technical")
    question.setdefault("difficulty", "medium")
    return question
