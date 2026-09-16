# Mock Interview App (MVP)

An AI-powered mock interview tool: upload a resume → get tailored interview
questions → answer by recording your voice → get scored feedback on 6
dimensions → see a final report.

This is the **MVP version**: record-per-answer (not live streaming), SQLite
(not Postgres), no Docker yet. The architecture is intentionally modular so
those can be layered in later without a rewrite.

## Stack

- **Backend**: FastAPI + SQLAlchemy + SQLite
- **Frontend**: React (Vite) + react-router-dom + recharts
- **AI**: Groq API
  - `whisper-large-v3` for speech-to-text
  - `llama-3.3-70b-versatile` for resume parsing, question generation, and answer evaluation

## Project structure

```
backend/
  app/
    main.py              FastAPI app, CORS, router registration
    config.py             env-driven settings
    database.py           SQLAlchemy engine/session
    models.py              Resume, Interview, Question, Answer tables
    schemas.py              Pydantic request/response models
    routers/
      resume.py             POST /api/resume/upload, GET /api/resume/{id}
      interview.py           POST /api/interview/start, GET /api/interview/{id}/state
      answer.py               POST /api/answer/{question_id}/submit
      report.py                GET /api/report/{interview_id}, GET /api/report/audio/{question_id}
    services/
      resume_parser.py        PDF/DOCX text extraction + LLM profile extraction
      groq_client.py           thin wrapper around Groq SDK calls
      question_gen.py          generates next question, adapts to past answers
      evaluator.py              6-dimension scoring + filler word/pace heuristics
    storage/
      resumes/                 uploaded resume files
      audio/                   recorded answer audio files

frontend/
  src/
    api.js                    fetch wrappers for backend
    App.jsx                    routes: / , /interview/:id , /report/:id
    pages/
      Upload.jsx                resume upload + parsed profile preview
      Interview.jsx              question + recorder + per-answer feedback
      Dashboard.jsx               final report, radar chart, expandable per-question detail
    components/
      AudioRecorder.jsx          MediaRecorder wrapper
      QuestionCard.jsx            question display with category/difficulty badges
      ScoreCard.jsx                score bars for the 6 dimensions
```

## Setup

### 1. Backend

```bash
cd backend
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env
# Edit .env and paste your Groq API key (https://console.groq.com/keys)

uvicorn app.main:app --reload --port 8000
```

The SQLite DB (`interview.db`) and storage folders are created automatically
on first run. Visit `http://localhost:8000/docs` for interactive API docs.

### 2. Frontend

```bash
cd frontend
npm install
npm run dev
```

Visit `http://localhost:5173`.

> The frontend's API base URL is hardcoded to `http://localhost:8000` in
> `src/api.js` — change `BASE_URL` there if you run the backend elsewhere.

## How it works

1. **Upload** — resume PDF/DOCX is parsed for text, then an LLM call extracts
   a structured profile (name, target role, skills, projects, experience level).
2. **Start interview** — first question generated from the profile (no answer
   history yet).
3. **Answer loop** — record audio in-browser → upload blob → Groq Whisper
   transcribes it → LLM scores the transcript on 6 dimensions
   (alignment, content, clarity, communication, pronunciation, confidence) →
   LLM generates the next question, informed by all previous Q&A and scores
   (harder if you're doing well, easier/clarifying if you're struggling).
4. Repeats until `MAX_QUESTIONS` (8, configurable in `config.py`) is reached.
5. **Final report** — aggregates all per-question scores, shows a radar chart,
   and lets you expand each question to see transcript, audio playback, and
   detailed feedback.

### On the audio-based scores (pronunciation, confidence)

The spec calls for evaluating pronunciation and confidence from audio signal
directly (pause frequency, intelligibility, etc.). For the MVP, these are
inferred by the LLM from the **transcript plus lightweight derived metrics**
(words-per-minute, filler word counts, naive stutter/repeat detection) rather
than a dedicated audio ML model — this is far simpler to ship and is
reasonably accurate for catching hesitation patterns and unintelligible
transcription. A real pause/prosody analysis (e.g. via audio energy/silence
detection) is a natural "advanced feature" to add later — see below.

## Known MVP limitations / what's deliberately deferred

- **No session resume after a hard refresh mid-interview** beyond re-fetching
  current state — there's no "resume my exact recording in progress" feature.
- **Audio duration estimate** for non-WAV (webm/opus from MediaRecorder) is a
  rough byte-size heuristic, not exact — it's only used as a soft signal for
  pace, not as a scored metric itself.
- **No auth** — anyone with a resume_id/interview_id can access that data.
  Fine for local/demo use, not for multi-user deployment.
- **No Docker / Postgres / WebSocket streaming** yet, per your MVP-first call.

## Suggested next steps (advanced features)

1. Swap SQLite → PostgreSQL (models.py needs no changes, just `DATABASE_URL`)
2. Add Docker Compose (backend + frontend + postgres)
3. True streaming transcription via WebSocket instead of record-then-upload
4. Real audio-based pause/prosody detection (e.g. with `librosa`) for a more
   rigorous confidence score
5. Auth + multi-user support
6. Resume-in-progress support (persist current question + allow returning to
   an unfinished interview)
