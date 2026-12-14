const API_BASE = (
  import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000/api"
).replace(/\/+$/, "");

const DEFAULT_TIMEOUT_MS = 45000;

async function request(path, options = {}) {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), DEFAULT_TIMEOUT_MS);

  try {
    const res = await fetch(`${API_BASE}${path}`, {
      ...options,
      signal: controller.signal,
      headers: {
        "Content-Type": "application/json",
        ...(options.headers || {}),
      },
    });

    if (!res.ok) {
      let detail = `Request failed (${res.status})`;
      try {
        const body = await res.json();
        if (body?.detail) detail = String(body.detail);
      } catch {
        // Ignore non-JSON error body
      }
      if (res.status === 429) {
        throw new Error("Groq rate limit reached (429). Please wait a few seconds and try again.");
      }
      throw new Error(detail);
    }

    return await res.json();
  } catch (err) {
    if (err.name === "AbortError") {
      throw new Error("Request timed out. Please try again.");
    }
    if (err instanceof TypeError) {
      throw new Error(`Cannot reach backend at ${API_BASE}. Ensure FastAPI is running.`);
    }
    throw err;
  } finally {
    clearTimeout(timer);
  }
}

export function fetchHealth() {
  return request("/health");
}

export function fetchDocuments() {
  return request("/documents");
}

export function resetConversation() {
  return request("/reset", { method: "POST" });
}

export function sendChatMessage({ question, threadId, docTypeFilter, model }) {
  return request("/chat", {
    method: "POST",
    body: JSON.stringify({
      question,
      thread_id: threadId || null,
      doc_type_filter: docTypeFilter || null,
      model: model || "20b",
    }),
  });
}

export async function transcribeAudio(audioBlob) {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), DEFAULT_TIMEOUT_MS);

  const ext = audioBlob.type?.includes("mp4")
    ? "mp4"
    : audioBlob.type?.includes("ogg")
      ? "ogg"
      : "webm";

  const formData = new FormData();
  formData.append("file", audioBlob, `recording.${ext}`);

  try {
    const res = await fetch(`${API_BASE}/voice/transcribe`, {
      method: "POST",
      body: formData,
      signal: controller.signal,
    });

    if (!res.ok) {
      let detail = `Transcription failed (${res.status})`;
      try {
        const body = await res.json();
        if (body?.detail) detail = String(body.detail);
      } catch {
        // Ignore non-JSON error body
      }
      if (res.status === 429) {
        throw new Error("Groq rate limit reached (429). Please wait a few seconds and try again.");
      }
      throw new Error(detail);
    }

    return await res.json();
  } catch (err) {
    if (err.name === "AbortError") {
      throw new Error("Voice transcription timed out. Please try again.");
    }
    if (err instanceof TypeError) {
      throw new Error(`Cannot reach backend at ${API_BASE}. Ensure FastAPI is running.`);
    }
    throw err;
  } finally {
    clearTimeout(timer);
  }
}
