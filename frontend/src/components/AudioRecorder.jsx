import { useState, useRef, useEffect } from "react";

/**
 * Records audio from the mic. Calls onRecordingComplete(blob) when the user stops.
 * Disabled while `disabled` is true (e.g. during upload/processing).
 */
export default function AudioRecorder({ onRecordingComplete, disabled }) {
  const [isRecording, setIsRecording] = useState(false);
  const [seconds, setSeconds] = useState(0);
  const [error, setError] = useState(null);

  const mediaRecorderRef = useRef(null);
  const chunksRef = useRef([]);
  const streamRef = useRef(null);
  const timerRef = useRef(null);

  useEffect(() => {
    return () => {
      // cleanup on unmount: stop any active stream/timer
      if (streamRef.current) {
        streamRef.current.getTracks().forEach((t) => t.stop());
      }
      if (timerRef.current) clearInterval(timerRef.current);
    };
  }, []);

  async function startRecording() {
    setError(null);
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      streamRef.current = stream;
      chunksRef.current = [];

      const recorder = new MediaRecorder(stream);
      mediaRecorderRef.current = recorder;

      recorder.ondataavailable = (e) => {
        if (e.data.size > 0) chunksRef.current.push(e.data);
      };

      recorder.onstop = () => {
        const blob = new Blob(chunksRef.current, { type: "audio/webm" });
        onRecordingComplete(blob);
        stream.getTracks().forEach((t) => t.stop());
      };

      recorder.start();
      setIsRecording(true);
      setSeconds(0);
      timerRef.current = setInterval(() => setSeconds((s) => s + 1), 1000);
    } catch (err) {
      setError(
        "Couldn't access your microphone. Check that you've granted permission and try again."
      );
    }
  }

  function stopRecording() {
    if (mediaRecorderRef.current && isRecording) {
      mediaRecorderRef.current.stop();
      setIsRecording(false);
      clearInterval(timerRef.current);
    }
  }

  function formatTime(s) {
    const m = Math.floor(s / 60);
    const sec = s % 60;
    return `${m}:${sec.toString().padStart(2, "0")}`;
  }

  return (
    <div style={styles.wrap}>
      {!isRecording ? (
        <button
          style={{ ...styles.recordBtn, opacity: disabled ? 0.5 : 1 }}
          onClick={startRecording}
          disabled={disabled}
        >
          <span style={styles.dot} /> Record answer
        </button>
      ) : (
        <button style={styles.stopBtn} onClick={stopRecording}>
          <span style={styles.stopSquare} /> Stop &nbsp;
          <span style={styles.timer}>{formatTime(seconds)}</span>
        </button>
      )}
      {error && <p style={styles.error}>{error}</p>}
    </div>
  );
}

const styles = {
  wrap: { display: "flex", flexDirection: "column", alignItems: "center", gap: "0.5rem" },
  recordBtn: {
    display: "flex",
    alignItems: "center",
    gap: "0.6rem",
    background: "var(--ink)",
    color: "var(--paper)",
    border: "none",
    borderRadius: "999px",
    padding: "0.9rem 1.8rem",
    fontSize: "1rem",
    fontWeight: 600,
    cursor: "pointer",
  },
  stopBtn: {
    display: "flex",
    alignItems: "center",
    background: "var(--bad)",
    color: "#fff",
    border: "none",
    borderRadius: "999px",
    padding: "0.9rem 1.8rem",
    fontSize: "1rem",
    fontWeight: 600,
    cursor: "pointer",
  },
  dot: {
    width: "10px",
    height: "10px",
    borderRadius: "50%",
    background: "var(--accent)",
    display: "inline-block",
  },
  stopSquare: {
    width: "10px",
    height: "10px",
    background: "#fff",
    display: "inline-block",
  },
  timer: { fontFamily: "var(--font-mono)" },
  error: { color: "var(--bad)", fontSize: "0.9rem", maxWidth: "320px", textAlign: "center" },
};
