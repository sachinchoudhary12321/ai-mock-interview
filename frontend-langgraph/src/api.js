const BASE_URL = "http://localhost:8001";

async function handleResponse(res) {
  if (!res.ok) {
    let detail = `Request failed (${res.status})`;
    try {
      const body = await res.json();
      detail = body.detail || detail;
    } catch {
      // ignore parse failure, use default detail
    }
    throw new Error(detail);
  }
  return res.json();
}

export async function uploadResume(file) {
  const formData = new FormData();
  formData.append("file", file);
  const res = await fetch(`${BASE_URL}/api/resume/upload`, {
    method: "POST",
    body: formData,
  });
  return handleResponse(res);
}

export async function startInterview(resumeId) {
  const res = await fetch(`${BASE_URL}/api/interview/start`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ resume_id: resumeId }),
  });
  return handleResponse(res);
}

export async function getInterviewState(interviewId) {
  const res = await fetch(`${BASE_URL}/api/interview/${interviewId}/state`);
  return handleResponse(res);
}

export async function submitAnswer(interviewId, questionId, audioBlob) {
  const formData = new FormData();
  formData.append("file", audioBlob, "answer.webm");
  const res = await fetch(`${BASE_URL}/api/answer/${interviewId}/${questionId}/submit`, {
    method: "POST",
    body: formData,
  });
  return handleResponse(res);
}

export async function getFinalReport(interviewId) {
  const res = await fetch(`${BASE_URL}/api/report/${interviewId}`);
  return handleResponse(res);
}

export function getAudioUrl(questionId) {
  return `${BASE_URL}/api/report/audio/${questionId}`;
}
