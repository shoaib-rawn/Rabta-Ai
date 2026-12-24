const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const response = await fetch(`${API_URL}${path}`, {
    ...options,
    headers: options.body
      ? { "Content-Type": "application/json", ...options.headers }
      : options.headers,
  });

  if (!response.ok) {
    const detail = await response.text();
    throw new Error(`Request failed (${response.status}): ${detail}`);
  }

  return response.json() as Promise<T>;
}

export type HealthResponse = { status: string };

export function getHealth() {
  return request<HealthResponse>("/health");
}

export type ChatResponse = {
  session_id: string;
  answer: string;
  conversation_id: number;
};
export function sendChatMessage(sessionId: string, message: string) {
  return request<ChatResponse>("/chat", {
    method: "POST",
    body: JSON.stringify({ session_id: sessionId, message }),
  });
}

export type HistoryItem = {
  id: number;
  session_id: string;
  message: string;
  response: string;
  created_at: string;
  rating: number | null;
};

export function getHistory(sessionId: string) {
  return request<HistoryItem[]>(`/history/${encodeURIComponent(sessionId)}`);
}
