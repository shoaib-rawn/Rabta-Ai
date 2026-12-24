import { createId } from "@/lib/id";

const CURRENT_KEY = "rabta.sessionId";
const SESSIONS_KEY = "rabta.sessions";

export const DEFAULT_TITLE = "Nayi chat";

export type ChatSession = { id: string; title: string; createdAt: string };

export function createSession(): ChatSession {
  return {
    id: createId(),
    title: DEFAULT_TITLE,
    createdAt: new Date().toISOString(),
  };
}

export function readSessions(): ChatSession[] {
  try {
    const raw = window.localStorage.getItem(SESSIONS_KEY);
    const parsed: unknown = raw ? JSON.parse(raw) : [];
    return Array.isArray(parsed) ? (parsed as ChatSession[]) : [];
  } catch {
    return [];
  }
}

export function writeSessions(sessions: ChatSession[]) {
  try {
    window.localStorage.setItem(SESSIONS_KEY, JSON.stringify(sessions));
  } catch {
    // Storage band ho to chat phir bhi chale
  }
}

export function readCurrentId(): string | null {
  try {
    return window.localStorage.getItem(CURRENT_KEY);
  } catch {
    return null;
  }
}

export function writeCurrentId(id: string) {
  try {
    window.localStorage.setItem(CURRENT_KEY, id);
  } catch {
    // Storage band ho to chat phir bhi chale
  }
}
