"use client";

import { startTransition, useEffect, useState } from "react";
import ChatWindow from "@/components/ChatWindow";
import Sidebar from "@/components/Sidebar";
import { ApiError, deleteHistory } from "@/lib/api";
import { useBusiness } from "@/lib/business";
import {
  ChatSession,
  createSession,
  DEFAULT_TITLE,
  readCurrentId,
  readSessions,
  writeCurrentId,
  writeSessions,
} from "@/lib/session";

const MAX_TITLE_LENGTH = 40;

export default function ChatApp() {
  const [sessions, setSessions] = useState<ChatSession[]>([]);
  const [currentId, setCurrentId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [isMenuOpen, setIsMenuOpen] = useState(false);
  const business = useBusiness();

  // Page khulte hi: browser ki tijori se chats ki list lao
  useEffect(() => {
    let saved = readSessions();
    let current = readCurrentId();

    if (current && !saved.some((s) => s.id === current)) {
      saved = [{ id: current, title: DEFAULT_TITLE, createdAt: new Date().toISOString() }, ...saved];
    }
    if (saved.length === 0) {
      saved = [createSession()];
    }
    if (!current || !saved.some((s) => s.id === current)) {
      current = saved[0].id;
    }

    writeSessions(saved);
    writeCurrentId(current);

    const finalCurrent = current;
    startTransition(() => {
      setSessions(saved);
      setCurrentId(finalCurrent);
    });
  }, []);

  // Mobile drawer: Escape dabane par band
  useEffect(() => {
    if (!isMenuOpen) return;

    function handleKeyDown(event: KeyboardEvent) {
      if (event.key === "Escape") setIsMenuOpen(false);
    }

    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, [isMenuOpen]);

  function updateSessions(next: ChatSession[]) {
    setSessions(next);
    writeSessions(next);
  }

  function selectSession(id: string) {
    setCurrentId(id);
    writeCurrentId(id);
    setError(null);
    setIsMenuOpen(false);
  }

  function handleNewChat() {
    // Pehle se koi khaali chat ho, to nayi banane ke bajaye wahi kholo
    const emptyChat = sessions.find((session) => session.title === DEFAULT_TITLE);
    if (emptyChat) {
      selectSession(emptyChat.id);
      return;
    }

    const session = createSession();
    updateSessions([session, ...sessions]);
    selectSession(session.id);
  }

  function handleFirstMessage(id: string, text: string) {
    const title = text.length > MAX_TITLE_LENGTH ? `${text.slice(0, MAX_TITLE_LENGTH)}...` : text;
    updateSessions(
      sessions.map((s) => (s.id === id && s.title === DEFAULT_TITLE ? { ...s, title } : s))
    );
  }

  async function handleDelete(id: string) {
    const storeName = business?.display_name ?? "the store";
    const confirmed = window.confirm(
      `Delete this chat? Its messages will also be removed from ${storeName}'s records.`
    );
    if (!confirmed) return;

    try {
      await deleteHistory(id);
    } catch (err) {
      if (!(err instanceof ApiError && err.status === 404)) {
        setError("This chat wasn't deleted. Check your connection and try again.");
        return;
      }
    }

    const remaining = sessions.filter((s) => s.id !== id);
    if (remaining.length === 0) {
      const session = createSession();
      updateSessions([session]);
      selectSession(session.id);
      return;
    }

    updateSessions(remaining);
    if (id === currentId) selectSession(remaining[0].id);
  }

  const sidebar = (
    <Sidebar
      sessions={sessions}
      currentId={currentId}
      onNewChat={handleNewChat}
      onSelect={selectSession}
      onDelete={handleDelete}
    />
  );

  return (
    <div className="flex h-dvh bg-white">
      <aside className="hidden w-72 shrink-0 border-r border-jade-100 md:block">{sidebar}</aside>

      {isMenuOpen && (
        <div className="fixed inset-0 z-40 md:hidden" role="dialog" aria-modal="true" aria-label="Chats">
          <button
            type="button"
            aria-label="Close chats"
            onClick={() => setIsMenuOpen(false)}
            className="absolute inset-0 bg-ink/40"
          />
          <div className="relative h-full w-72 max-w-[85vw] shadow-xl">{sidebar}</div>
        </div>
      )}

      <main className="flex min-w-0 flex-1 flex-col">
        {error && (
          <p role="alert" className="bg-red-50 px-4 py-2 text-center text-sm text-red-700">
            {error}
          </p>
        )}
        <div className="min-h-0 flex-1">
          {currentId && (
            <ChatWindow
              key={currentId}
              sessionId={currentId}
              onFirstMessage={(text) => handleFirstMessage(currentId, text)}
              onOpenMenu={() => setIsMenuOpen(true)}
            />
          )}
        </div>
      </main>
    </div>
  );
}
