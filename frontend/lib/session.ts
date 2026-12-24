import { createId } from "@/lib/id";

const STORAGE_KEY = "rabta.sessionId";

export function getOrCreateSessionId(): string {
  try {
    const saved = window.localStorage.getItem(STORAGE_KEY);
    if (saved) return saved;

    const created = createId();
    window.localStorage.setItem(STORAGE_KEY, created);
    return created;
  } catch {
    return createId();
  }
}
