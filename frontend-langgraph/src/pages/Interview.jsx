import { useState, useEffect } from "react";
import { useParams, useNavigate, useLocation } from "react-router-dom";
import AudioRecorder from "../components/AudioRecorder.jsx";
import QuestionCard from "../components/QuestionCard.jsx";
import ScoreCard from "../components/ScoreCard.jsx";
import { submitAnswer, getInterviewState } from "../api.js";

const MAX_QUESTIONS = 8;

export default function Interview() {
  const { interviewId } = useParams();
  const navigate = useNavigate();
  const location = useLocation();

  // The first question is created by /api/interview/start and handed to us via
  // router navigation state (see Upload.jsx's navigate() call). On a hard refresh
  // this state is lost, so we re-fetch the current state from the backend instead.
  const [currentQuestion, setCurrentQuestion] = useState(
    () => location.state?.firstQuestion || null
  );
  const [questionNumber, setQuestionNumber] = useState(
    () => location.state?.firstQuestionNum || 1
  );
  const [recovering, setRecovering] = useState(!location.state?.firstQuestion);
  const [status, setStatus] = useState("answering"); // answering | processing | feedback | complete
  const [lastResult, setLastResult] = useState(null);
  const [errorMsg, setErrorMsg] = useState("");

  useEffect(() => {
    if (currentQuestion) return; // already have it from navigation state
    let cancelled = false;
    (async () => {
      try {
        const state = await getInterviewState(interviewId);
        if (cancelled) return;
        if (state.status === "completed") {
          navigate(`/report/${interviewId}`, { replace: true });
          return;
        }
        if (state.current_question) {
          setCurrentQuestion(state.current_question);
          setQuestionNumber(state.question_number);
        }
      } catch {
        // leave currentQuestion null; render handles the "not found" case below
      } finally {
        if (!cancelled) setRecovering(false);
      }
    })();
    return () => {
      cancelled = true;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [interviewId]);

  async function handleRecordingComplete(blob) {
    if (!currentQuestion) return;
    setStatus("processing");
    setErrorMsg("");
    try {
      const result = await submitAnswer(interviewId, currentQuestion.id, blob);
      setLastResult(result);
      setStatus("feedback");
    } catch (err) {
      setErrorMsg(err.message);
      setStatus("answering");
    }
  }

  function handleContinue() {
    if (!lastResult) return;
    if (lastResult.interview_complete || !lastResult.next_question) {
      navigate(`/report/${interviewId}`);
      return;
    }
    setCurrentQuestion(lastResult.next_question);
    setQuestionNumber((n) => n + 1);
    setLastResult(null);
    setStatus("answering");
  }

  if (recovering) {
    return (
      <div style={styles.page}>
        <div style={styles.container}>
          <p style={styles.processingText}>Loading your interview…</p>
        </div>
      </div>
    );
  }

  if (!currentQuestion) {
    return (
      <div style={styles.page}>
        <div style={styles.container}>
          <p style={styles.recoveryText}>
            We couldn't find this interview session. It may not exist, or something
            went wrong loading it.
          </p>
          <button style={styles.primaryBtn} onClick={() => navigate("/")}>
            ← Back to upload
          </button>
        </div>
      </div>
    );
  }

  return (
    <div style={styles.page}>
      <div style={styles.container}>
        <p style={styles.eyebrow}>Mock interview in progress</p>

        {status === "answering" && (
          <>
            <QuestionCard
              question={currentQuestion}
              questionNumber={questionNumber}
              maxQuestions={MAX_QUESTIONS}
            />
            <div style={styles.recorderArea}>
              <AudioRecorder onRecordingComplete={handleRecordingComplete} disabled={false} />
              <p style={styles.hint}>Speak your answer, then press stop when you're done.</p>
            </div>
            {errorMsg && <p style={styles.error}>{errorMsg}</p>}
          </>
        )}

        {status === "processing" && (
          <div style={styles.processingBox}>
            <p style={styles.processingText}>Transcribing and evaluating your answer…</p>
          </div>
        )}

        {status === "feedback" && lastResult && (
          <div style={styles.feedbackCard}>
            <h2 style={styles.feedbackTitle}>Your answer</h2>
            <p style={styles.transcript}>{lastResult.transcript}</p>

            <ScoreCard scores={lastResult.evaluation} />

            <div style={styles.feedbackLists}>
              <div>
                <h3 style={styles.listTitle}>Strengths</h3>
                <ul style={styles.list}>
                  {lastResult.evaluation.strengths.map((s, i) => (
                    <li key={i}>{s}</li>
                  ))}
                </ul>
              </div>
              <div>
                <h3 style={styles.listTitle}>Could improve</h3>
                <ul style={styles.list}>
                  {lastResult.evaluation.weaknesses.map((w, i) => (
                    <li key={i}>{w}</li>
                  ))}
                </ul>
              </div>
            </div>

            <div style={styles.suggested}>
              <h3 style={styles.listTitle}>A strong answer might sound like</h3>
              <p>{lastResult.evaluation.suggested_answer}</p>
            </div>

            <button style={styles.primaryBtn} onClick={handleContinue}>
              {lastResult.interview_complete ? "See final report →" : "Next question →"}
            </button>
          </div>
        )}
      </div>
    </div>
  );
}

const styles = {
  page: { minHeight: "100vh", display: "flex", justifyContent: "center", padding: "4rem 1.5rem" },
  container: { maxWidth: "680px", width: "100%" },
  eyebrow: {
    fontFamily: "var(--font-mono)",
    fontSize: "0.8rem",
    letterSpacing: "0.08em",
    textTransform: "uppercase",
    color: "var(--accent)",
    marginBottom: "1.5rem",
  },
  recorderArea: {
    display: "flex",
    flexDirection: "column",
    alignItems: "center",
    gap: "0.75rem",
    marginTop: "2.5rem",
  },
  hint: { color: "var(--muted)", fontSize: "0.9rem" },
  error: { color: "var(--bad)", marginTop: "1rem", textAlign: "center" },
  processingBox: { padding: "3rem 0", textAlign: "center" },
  processingText: { color: "var(--muted)", fontSize: "1.05rem" },
  feedbackCard: {
    background: "var(--panel)",
    border: "1px solid var(--line)",
    borderRadius: "16px",
    padding: "2rem",
    display: "flex",
    flexDirection: "column",
    gap: "1.5rem",
  },
  feedbackTitle: { fontFamily: "var(--font-display)", fontSize: "1.3rem", margin: 0 },
  transcript: {
    fontFamily: "var(--font-mono)",
    fontSize: "0.9rem",
    lineHeight: 1.6,
    color: "var(--ink)",
    background: "var(--paper)",
    padding: "1rem",
    borderRadius: "10px",
    border: "1px solid var(--line)",
  },
  feedbackLists: { display: "grid", gridTemplateColumns: "1fr 1fr", gap: "1.5rem" },
  listTitle: { fontSize: "0.85rem", textTransform: "uppercase", letterSpacing: "0.04em", color: "var(--muted)", marginBottom: "0.5rem" },
  list: { margin: 0, paddingLeft: "1.1rem", fontSize: "0.92rem", lineHeight: 1.6 },
  suggested: { background: "var(--accent-soft)", padding: "1.25rem", borderRadius: "10px", fontSize: "0.92rem", lineHeight: 1.6 },
  primaryBtn: {
    padding: "0.9rem 1.2rem",
    border: "none",
    borderRadius: "10px",
    background: "var(--ink)",
    color: "var(--paper)",
    cursor: "pointer",
    fontSize: "0.95rem",
    fontWeight: 600,
    alignSelf: "flex-start",
  },
  recoveryText: { color: "var(--muted)", lineHeight: 1.6, marginBottom: "1.5rem" },
};
