import { useState, useEffect } from "react";
import { useParams } from "react-router-dom";
import {
  ResponsiveContainer,
  RadarChart,
  PolarGrid,
  PolarAngleAxis,
  PolarRadiusAxis,
  Radar,
} from "recharts";
import ScoreCard from "../components/ScoreCard.jsx";
import { getFinalReport, getAudioUrl } from "../api.js";

export default function Dashboard() {
  const { interviewId } = useParams();
  const [report, setReport] = useState(null);
  const [error, setError] = useState("");
  const [expandedIndex, setExpandedIndex] = useState(null);

  useEffect(() => {
    let cancelled = false;
    (async () => {
      try {
        const data = await getFinalReport(interviewId);
        if (!cancelled) setReport(data);
      } catch (err) {
        if (!cancelled) setError(err.message);
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [interviewId]);

  if (error) {
    return (
      <div style={styles.page}>
        <p style={styles.error}>{error}</p>
      </div>
    );
  }

  if (!report) {
    return (
      <div style={styles.page}>
        <p style={styles.loading}>Compiling your final report…</p>
      </div>
    );
  }

  const radarData = [
    { dimension: "Alignment", score: report.score_breakdown.alignment },
    { dimension: "Content", score: report.score_breakdown.content },
    { dimension: "Clarity", score: report.score_breakdown.clarity },
    { dimension: "Communication", score: report.score_breakdown.communication },
    { dimension: "Pronunciation", score: report.score_breakdown.pronunciation },
    { dimension: "Confidence", score: report.score_breakdown.confidence },
  ];

  return (
    <div style={styles.page}>
      <div style={styles.container}>
        <p style={styles.eyebrow}>Final report</p>
        <h1 style={styles.heading}>
          {report.candidate_name || "Candidate"}
          <span style={styles.roleTag}> — {report.target_role}</span>
        </h1>

        <div style={styles.overallRow}>
          <div style={styles.overallScore}>
            <span style={styles.overallNumber}>{report.overall_score}</span>
            <span style={styles.overallLabel}>Overall score / 100</span>
          </div>
          <div style={styles.radarWrap}>
            <ResponsiveContainer width="100%" height={220}>
              <RadarChart data={radarData}>
                <PolarGrid stroke="var(--line)" />
                <PolarAngleAxis dataKey="dimension" tick={{ fontSize: 11, fill: "var(--muted)" }} />
                <PolarRadiusAxis domain={[0, 100]} tick={false} axisLine={false} />
                <Radar dataKey="score" stroke="var(--accent)" fill="var(--accent)" fillOpacity={0.25} />
              </RadarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <h2 style={styles.sectionTitle}>Question-by-question breakdown</h2>

        <div style={styles.questionList}>
          {report.questions.map((q, i) => {
            const isOpen = expandedIndex === i;
            return (
              <div key={i} style={styles.questionItem}>
                <button
                  style={styles.questionHeader}
                  onClick={() => setExpandedIndex(isOpen ? null : i)}
                >
                  <span style={styles.questionNum}>Q{i + 1}</span>
                  <span style={styles.questionText}>{q.question_text}</span>
                  <span style={styles.chevron}>{isOpen ? "−" : "+"}</span>
                </button>

                {isOpen && (
                  <div style={styles.questionDetail}>
                    <audio controls src={getAudioUrl(q.question_id)} style={styles.audioPlayer} />
                    <p style={styles.transcript}>{q.transcript}</p>

                    <ScoreCard scores={q} />

                    <div style={styles.feedbackLists}>
                      <div>
                        <h3 style={styles.listTitle}>Strengths</h3>
                        <ul style={styles.list}>
                          {q.strengths.map((s, j) => <li key={j}>{s}</li>)}
                        </ul>
                      </div>
                      <div>
                        <h3 style={styles.listTitle}>Could improve</h3>
                        <ul style={styles.list}>
                          {q.weaknesses.map((w, j) => <li key={j}>{w}</li>)}
                        </ul>
                      </div>
                    </div>

                    <div style={styles.suggested}>
                      <h3 style={styles.listTitle}>A strong answer might sound like</h3>
                      <p>{q.suggested_answer}</p>
                    </div>
                  </div>
                )}
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}

const styles = {
  page: { minHeight: "100vh", display: "flex", justifyContent: "center", padding: "4rem 1.5rem" },
  container: { maxWidth: "760px", width: "100%" },
  eyebrow: {
    fontFamily: "var(--font-mono)",
    fontSize: "0.8rem",
    letterSpacing: "0.08em",
    textTransform: "uppercase",
    color: "var(--accent)",
    marginBottom: "0.75rem",
  },
  heading: { fontFamily: "var(--font-display)", fontSize: "2rem", margin: "0 0 2rem 0", fontWeight: 500 },
  roleTag: { color: "var(--muted)", fontSize: "1.2rem" },
  overallRow: {
    display: "grid",
    gridTemplateColumns: "200px 1fr",
    alignItems: "center",
    gap: "1.5rem",
    background: "var(--panel)",
    border: "1px solid var(--line)",
    borderRadius: "16px",
    padding: "1.5rem",
    marginBottom: "2.5rem",
  },
  overallScore: { display: "flex", flexDirection: "column", alignItems: "center" },
  overallNumber: { fontFamily: "var(--font-display)", fontSize: "3.5rem", fontWeight: 600, color: "var(--accent)" },
  overallLabel: { fontSize: "0.8rem", color: "var(--muted)", textAlign: "center" },
  radarWrap: { minHeight: "220px" },
  sectionTitle: { fontFamily: "var(--font-display)", fontSize: "1.3rem", marginBottom: "1rem" },
  questionList: { display: "flex", flexDirection: "column", gap: "0.75rem" },
  questionItem: { border: "1px solid var(--line)", borderRadius: "12px", background: "var(--panel)", overflow: "hidden" },
  questionHeader: {
    width: "100%",
    display: "flex",
    alignItems: "center",
    gap: "0.85rem",
    padding: "1rem 1.25rem",
    background: "none",
    border: "none",
    cursor: "pointer",
    textAlign: "left",
    fontSize: "0.95rem",
  },
  questionNum: { fontFamily: "var(--font-mono)", color: "var(--accent)", fontWeight: 600, fontSize: "0.85rem" },
  questionText: { flex: 1, color: "var(--ink)" },
  chevron: { color: "var(--muted)", fontSize: "1.1rem" },
  questionDetail: {
    padding: "0 1.25rem 1.5rem 1.25rem",
    display: "flex",
    flexDirection: "column",
    gap: "1.25rem",
    borderTop: "1px solid var(--line)",
  },
  audioPlayer: { width: "100%", marginTop: "1rem" },
  transcript: {
    fontFamily: "var(--font-mono)",
    fontSize: "0.88rem",
    lineHeight: 1.6,
    background: "var(--paper)",
    padding: "1rem",
    borderRadius: "10px",
    border: "1px solid var(--line)",
  },
  feedbackLists: { display: "grid", gridTemplateColumns: "1fr 1fr", gap: "1.5rem" },
  listTitle: { fontSize: "0.8rem", textTransform: "uppercase", letterSpacing: "0.04em", color: "var(--muted)", marginBottom: "0.5rem" },
  list: { margin: 0, paddingLeft: "1.1rem", fontSize: "0.9rem", lineHeight: 1.6 },
  suggested: { background: "var(--accent-soft)", padding: "1.1rem", borderRadius: "10px", fontSize: "0.9rem", lineHeight: 1.6 },
  error: { color: "var(--bad)" },
  loading: { color: "var(--muted)" },
};
