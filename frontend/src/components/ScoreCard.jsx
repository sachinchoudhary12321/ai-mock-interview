function scoreColor(score) {
  if (score >= 75) return "var(--good)";
  if (score >= 50) return "var(--warn)";
  return "var(--bad)";
}

export function ScoreBar({ label, score }) {
  return (
    <div style={styles.row}>
      <span style={styles.label}>{label}</span>
      <div style={styles.track}>
        <div
          style={{
            ...styles.fill,
            width: `${Math.max(0, Math.min(100, score))}%`,
            background: scoreColor(score),
          }}
        />
      </div>
      <span style={{ ...styles.value, color: scoreColor(score) }}>{score}</span>
    </div>
  );
}

export default function ScoreCard({ scores }) {
  const entries = [
    ["Question alignment", scores.alignment_score ?? scores.alignment],
    ["Content quality", scores.content_score ?? scores.content],
    ["Clarity of thought", scores.clarity_score ?? scores.clarity],
    ["Communication", scores.communication_score ?? scores.communication],
    ["Pronunciation", scores.pronunciation_score ?? scores.pronunciation],
    ["Confidence", scores.confidence_score ?? scores.confidence],
  ];

  return (
    <div style={styles.card}>
      {entries.map(([label, score]) => (
        <ScoreBar key={label} label={label} score={score} />
      ))}
    </div>
  );
}

const styles = {
  card: { display: "flex", flexDirection: "column", gap: "0.65rem" },
  row: { display: "grid", gridTemplateColumns: "150px 1fr 36px", alignItems: "center", gap: "0.75rem" },
  label: { fontSize: "0.85rem", color: "var(--muted)" },
  track: { height: "8px", background: "var(--line)", borderRadius: "999px", overflow: "hidden" },
  fill: { height: "100%", borderRadius: "999px", transition: "width 0.4s ease" },
  value: { fontFamily: "var(--font-mono)", fontSize: "0.85rem", fontWeight: 600, textAlign: "right" },
};
