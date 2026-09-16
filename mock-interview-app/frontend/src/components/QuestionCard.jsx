const CATEGORY_LABELS = {
  technical: "Technical",
  project: "Project-based",
  behavioral: "Behavioral",
  problem_solving: "Problem-solving",
};

export default function QuestionCard({ question, questionNumber, maxQuestions }) {
  return (
    <div style={styles.card}>
      <div style={styles.meta}>
        <span style={styles.badge}>
          {CATEGORY_LABELS[question.category] || question.category}
        </span>
        <span style={{ ...styles.badge, ...styles.difficultyBadge[question.difficulty] }}>
          {question.difficulty}
        </span>
        <span style={styles.progress}>
          Question {questionNumber} of {maxQuestions}
        </span>
      </div>
      <p style={styles.text}>{question.text}</p>
    </div>
  );
}

const styles = {
  card: {
    background: "var(--panel)",
    border: "1px solid var(--line)",
    borderRadius: "16px",
    padding: "2rem",
  },
  meta: { display: "flex", alignItems: "center", gap: "0.6rem", marginBottom: "1.2rem", flexWrap: "wrap" },
  badge: {
    fontSize: "0.75rem",
    fontWeight: 600,
    textTransform: "uppercase",
    letterSpacing: "0.04em",
    padding: "0.25rem 0.7rem",
    borderRadius: "999px",
    background: "var(--accent-soft)",
    color: "var(--accent)",
  },
  difficultyBadge: {
    easy: { background: "#e3efe6", color: "var(--good)" },
    medium: { background: "#f3ead7", color: "var(--warn)" },
    hard: { background: "#f3e0da", color: "var(--bad)" },
  },
  progress: { marginLeft: "auto", fontSize: "0.8rem", color: "var(--muted)", fontFamily: "var(--font-mono)" },
  text: { fontFamily: "var(--font-display)", fontSize: "1.5rem", lineHeight: 1.4, margin: 0 },
};
