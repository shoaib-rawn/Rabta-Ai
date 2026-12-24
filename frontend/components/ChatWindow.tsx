"use client";

import { FormEvent, startTransition, useEffect, useRef, useState } from "react";
import { getHistory, HistoryItem, sendChatMessage } from "@/lib/api";
import { getOrCreateSessionId } from "@/lib/session";

type Message = { role: "user" | "assistant"; content: string };

function historyToMessages(items: HistoryItem[]): Message[] {
  return items.flatMap((item): Message[] => [
    { role: "user", content: item.message },
    { role: "assistant", content: item.response },
  ]);
}

export default function ChatWindow() {
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const [isRestoring, setIsRestoring] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const bottomRef = useRef<HTMLDivElement>(null);

  // Page khulte hi: ID yaad karo, phir purani baatein lao
  useEffect(() => {
    const id = getOrCreateSessionId();
    startTransition(() => setSessionId(id));

    getHistory(id)
      .then((items) => {
        const restored = historyToMessages(items);
        startTransition(() => setMessages((current) => [...restored, ...current]));
      })
      .catch(() => {
        startTransition(() => setError("Purani baatein load nahi ho sakin."));
      })
      .finally(() => {
        startTransition(() => setIsRestoring(false));
      });
  }, []);

  // Naya message ya loading aaye to neeche scroll
  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, isLoading]);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const text = input.trim();
    if (!text || isLoading || !sessionId) return;

    setMessages((current) => [...current, { role: "user", content: text }]);
    setInput("");
    setIsLoading(true);
    setError(null);

    try {
      const data = await sendChatMessage(sessionId, text);
      setMessages((current) => [...current, { role: "assistant", content: data.answer }]);
    } catch {
      setError("Rabta abhi jawab nahi de saka. Dobara koshish karein.");
    } finally {
      setIsLoading(false);
    }
  }

  return (
    <div className="mx-auto flex h-screen max-w-2xl flex-col bg-white">
      <header className="border-b p-4">
        <h1 className="text-xl font-semibold text-gray-900">Rabta AI</h1>
        <p className="text-sm text-gray-500">PakShop customer support</p>
      </header>

      <div className="flex-1 space-y-3 overflow-y-auto p-4">
        {isRestoring && (
          <p className="text-center text-gray-400">Purani baatein load ho rahi hain...</p>
        )}

        {!isRestoring && messages.length === 0 && (
          <p className="text-center text-gray-400">Assalam-o-Alaikum! Apna sawal poochein.</p>
        )}

        {messages.map((message, index) => (
          <div
            key={index}
            className={`flex ${message.role === "user" ? "justify-end" : "justify-start"}`}
          >
            <div
              className={`max-w-[80%] whitespace-pre-wrap rounded-2xl px-4 py-2 ${
                message.role === "user"
                  ? "bg-blue-600 text-white"
                  : "bg-gray-100 text-gray-900"
              }`}
            >
              {message.content}
            </div>
          </div>
        ))}

        {isLoading && <p className="text-sm text-gray-400">Rabta soch raha hai...</p>}
        {error && <p className="text-sm text-red-600">{error}</p>}
        <div ref={bottomRef} />
      </div>

      <form onSubmit={handleSubmit} className="flex gap-2 border-t p-4">
        <input
          value={input}
          onChange={(event) => setInput(event.target.value)}
          placeholder="Apna sawal likhein..."
          maxLength={1000}
          className="flex-1 rounded-xl border px-4 py-2 text-gray-900 focus:outline-none focus:ring-2 focus:ring-blue-500"
        />
        <button
          type="submit"
          disabled={isLoading || !input.trim() || !sessionId}
          className="rounded-xl bg-blue-600 px-4 py-2 text-white disabled:opacity-50"
        >
          Send
        </button>
      </form>
    </div>
  );
}
