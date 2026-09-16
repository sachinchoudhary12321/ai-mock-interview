import { useState, useRef } from "react";
import { useNavigate } from "react-router-dom";
import { uploadResume, startInterview } from "../api.js";

export default function Upload() {
  const [file, setFile] = useState(null);
  const [profile, setProfile] = useState(null);
  const [resumeId, setResumeId] = useState(null);
  const [status, setStatus] = useState("idle"); // idle | uploading | parsed | starting | error
  const [errorMsg, setErrorMsg] = useState("");
  const fileInputRef = useRef(null);
  const navigate = useNavigate();

  function handleFileSelect(e) {
    const selected = e.target.files?.[0];
    if (selected) {
      setFile(selected);
      setProfile(null);
      setResumeId(null);
      setStatus("idle");
    }
  }

  async function handleUpload() {
    if (!file) return;
    setStatus("uploading");
    setErrorMsg("");
    try {
      const result = await uploadResume(file);
      setProfile(result.profile);
      setResumeId(result.id);
      setStatus("parsed");
    } catch (err) {
      setErrorMsg(err.message);
      setStatus("error");
    }
  }

  async function handleStartInterview() {
    if (!resumeId) return;
    setStatus("starting");
    setErrorMsg("");
    try {
      const result = await startInterview(resumeId);
      navigate(`/interview/${result.interview_id}`, {
        state: {
          firstQuestion: result.current_question,
          firstQuestionNum: result.question_number,
        },
      });
    } catch (err) {
      setErrorMsg(err.message);
      setStatus("error");
    }
  }

  return (
    <div style={styles.page}>
      <div style={styles.container}>
        <p style={styles.eyebrow}>Mock interview</p>
        <h1 style={styles.heading}>
          Walk in. <em style={styles.italic}>Answer out loud.</em> Walk out sharper.
        </h1>
        <p style={styles.sub}>
          Upload your resume and we'll build an interview tailored to your skills,
          projects, and target role — questions adapt as you answer.
        </p>

        <div style={styles.uploadBox}>
          <input
            ref={fileInputRef}
            type="file"
            accept=".pdf,.docx"
            onChange={handleFileSelect}
            style={{ display: "none" }}
          />
          <button style={styles.chooseBtn} onClick={() => fileInputRef.current.click()}>
            {file ? file.name : "Choose resume (PDF or DOCX)"}
          </button>

          {file && status !== "parsed" && (
            <button
              style={styles.primaryBtn}
              onClick={handleUpload}
              disabled={status === "uploading"}
            >
              {status === "uploading" ? "Reading your resume…" : "Analyze resume"}
            </button>
          )}
        </div>

        {errorMsg && <p style={styles.error}>{errorMsg}</p>}

        {profile && status !== "starting" && (
          <div style={styles.profileCard}>
            <h2 style={styles.profileTitle}>
              {profile.candidate_name || "Candidate"} — {profile.target_role}
            </h2>
            <div style={styles.profileRow}>
              <span style={styles.profileLabel}>Experience</span>
              <span>{profile.experience_level}</span>
            </div>
            <div style={styles.profileRow}>
              <span style={styles.profileLabel}>Skills</span>
              <span>{profile.skills.join(", ")}</span>
            </div>
            <div style={styles.profileRow}>
              <span style={styles.profileLabel}>Projects</span>
              <span>{profile.projects.join(", ")}</span>
            </div>

            <button style={styles.primaryBtn} onClick={handleStartInterview}>
              Start interview →
            </button>
          </div>
        )}

        {status === "starting" && <p style={styles.loading}>Preparing your first question…</p>}
      </div>
    </div>
  );
}

const styles = {
  page: {
    minHeight: "100vh",
    display: "flex",
    justifyContent: "center",
    padding: "5rem 1.5rem",
  },
  container: { maxWidth: "640px", width: "100%" },
  eyebrow: {
    fontFamily: "var(--font-mono)",
    fontSize: "0.8rem",
    letterSpacing: "0.08em",
    textTransform: "uppercase",
    color: "var(--accent)",
    marginBottom: "0.75rem",
  },
  heading: {
    fontFamily: "var(--font-display)",
    fontSize: "2.6rem",
    lineHeight: 1.15,
    margin: "0 0 1rem 0",
    fontWeight: 500,
  },
  italic: { fontStyle: "italic", color: "var(--accent)" },
  sub: { fontSize: "1.05rem", color: "var(--muted)", lineHeight: 1.6, marginBottom: "2.5rem" },
  uploadBox: {
    display: "flex",
    flexDirection: "column",
    gap: "1rem",
    padding: "2rem",
    border: "1px dashed var(--line)",
    borderRadius: "16px",
    background: "var(--panel)",
  },
  chooseBtn: {
    padding: "0.9rem 1.2rem",
    border: "1px solid var(--line)",
    borderRadius: "10px",
    background: "var(--paper)",
    cursor: "pointer",
    fontSize: "0.95rem",
    textAlign: "left",
  },
  primaryBtn: {
    padding: "0.9rem 1.2rem",
    border: "none",
    borderRadius: "10px",
    background: "var(--ink)",
    color: "var(--paper)",
    cursor: "pointer",
    fontSize: "0.95rem",
    fontWeight: 600,
  },
  error: { color: "var(--bad)", marginTop: "1rem" },
  loading: { marginTop: "1.5rem", color: "var(--muted)" },
  profileCard: {
    marginTop: "1.5rem",
    padding: "1.75rem",
    background: "var(--panel)",
    border: "1px solid var(--line)",
    borderRadius: "16px",
    display: "flex",
    flexDirection: "column",
    gap: "0.85rem",
  },
  profileTitle: { fontFamily: "var(--font-display)", fontSize: "1.3rem", margin: "0 0 0.5rem 0" },
  profileRow: { display: "flex", gap: "0.5rem", fontSize: "0.9rem" },
  profileLabel: { color: "var(--muted)", minWidth: "90px" },
};
