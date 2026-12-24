const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export class ApiError extends Error {
  status: number;

  constructor(status: number, detail: string) {
    super(`Request failed (${status}): ${detail}`);
    this.status = status;
  }
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const response = await fetch(`${API_URL}${path}`, {
    ...options,
    headers: options.body
      ? { "Content-Type": "application/json", ...options.headers }
      : options.headers,
  });

  if (!response.ok) {
    const detail = await response.text();
    throw new ApiError(response.status, detail);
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

export type RatingResponse = { conversation_id: number; rating: number };

export function rateConversation(conversationId: number, rating: number) {
  return request<RatingResponse>(`/conversations/${conversationId}/rating`, {
    method: "PATCH",
    body: JSON.stringify({ rating }),
  });
}

export type DeleteResponse = { message: string; deleted_records: number };

export function deleteHistory(sessionId: string) {
  return request<DeleteResponse>(`/history/${encodeURIComponent(sessionId)}`, {
    method: "DELETE",
  });
}
