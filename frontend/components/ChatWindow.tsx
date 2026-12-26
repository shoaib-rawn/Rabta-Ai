"use client";

import {
  type KeyboardEvent,
  startTransition,
  SubmitEvent,
  useEffect,
  useRef,
  useState,
} from "react";
import MessageContent from "@/components/MessageContent";
import RatingButtons from "@/components/RatingButtons";
import WhatsAppButton from "@/components/WhatsAppButton";
import { MenuIcon, SendIcon } from "@/components/icons";
import { getHealth, getHistory, HistoryItem, rateConversation, sendChatMessage } from "@/lib/api";
import { useBusiness } from "@/lib/business";
import { createId } from "@/lib/id";
import { isUrduScript } from "@/lib/script";

type Message = {
  key: string;
  role: "user" | "assistant";
  content: string;
  conversationId?: number;
  rating?: number | null;
};

type Props = {
  sessionId: string;
  onFirstMessage: (text: string) => void;
  onOpenMenu: () => void;
};

type BackendStatus = "checking" | "online" | "offline";

// Bot ke jawab mein order ID (jaise NF-7K3Q9A) dhoondhne ke liye
const ORDER_ID_PATTERN = /\bNF-[A-Z0-9]{6}\b/;

// Sirf wahi kaam jo Rabta WAQAI karta hai
const CAPABILITIES = [
  { icon: "💰", label: "Prices and sizes" },
  { icon: "🛒", label: "Place an order" },
  { icon: "📦", label: "Track your order" },
  { icon: "🧾", label: "Get your receipt" },
  { icon: "✅", label: "Check stock" },
  { icon: "🗣️", label: "English · اردو · Roman Urdu" },
];

const STATUS_LABELS: Record<BackendStatus, string> = {
  checking: "Connecting",
  online: "Online",
  offline: "Offline",
};

const STATUS_DOTS: Record<BackendStatus, string> = {
  checking: "bg-amber-500",
  online: "bg-emerald-600",
  offline: "bg-red-600",
};

function historyToMessages(items: HistoryItem[]): Message[] {
  return items.flatMap((item): Message[] => [
    { key: `${item.id}-user`, role: "user", content: item.message },
    {
      key: `${item.id}-assistant`,
      role: "assistant",
      content: item.response,
      conversationId: item.id,
      rating: item.rating,
    },
  ]);
}

export default function ChatWindow({ sessionId, onFirstMessage, onOpenMenu }: Props) {
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const [isRestoring, setIsRestoring] = useState(true);
  const [status, setStatus] = useState<BackendStatus>("checking");
  const [error, setError] = useState<string | null>(null);
  const business = useBusiness();
  const bottomRef = useRef<HTMLDivElement>(null);

  // Is chat ki purani baatein, aur backend ka haal
  useEffect(() => {
    let ignore = false;

    getHealth()
      .then((data) => {
        if (!ignore) startTransition(() => setStatus(data.status === "healthy" ? "online" : "offline"));
      })
      .catch(() => {
        if (!ignore) startTransition(() => setStatus("offline"));
      });

    getHistory(sessionId)
      .then((items) => {
        if (!ignore) startTransition(() => setMessages(historyToMessages(items)));
      })
      .catch(() => {
        if (!ignore) startTransition(() => setError("Couldn't load this chat's earlier messages."));
      })
      .finally(() => {
        if (!ignore) startTransition(() => setIsRestoring(false));
      });

    return () => {
      ignore = true;
    };
  }, [sessionId]);

  // Naya message ya loading aaye to neeche scroll
  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth", block: "end" });
  }, [messages, isLoading]);

  async function sendText(raw: string) {
    const text = raw.trim();
    if (!text || isLoading || isRestoring) return;

    if (messages.length === 0) onFirstMessage(text);

    setMessages((current) => [
      ...current,
      { key: `local-${createId()}`, role: "user", content: text },
    ]);
    setInput("");
    setIsLoading(true);
    setError(null);

    try {
      const data = await sendChatMessage(sessionId, text);
      setMessages((current) => [
        ...current,
        {
          key: `${data.conversation_id}-assistant`,
          role: "assistant",
          content: data.answer,
          conversationId: data.conversation_id,
          rating: null,
        },
      ]);
      setStatus("online");
    } catch {
      setError("Rabta couldn't reply. Check your connection and send the message again.");
      setStatus("offline");
    } finally {
      setIsLoading(false);
    }
  }

  function handleSubmit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault();
    void sendText(input);
  }

  function handleKeyDown(event: KeyboardEvent<HTMLTextAreaElement>) {
    if (event.key === "Enter" && !event.shiftKey && !event.nativeEvent.isComposing) {
      event.preventDefault();
      void sendText(input);
    }
  }

  async function handleRate(conversationId: number, rating: number) {
    const previous = messages.find((m) => m.conversationId === conversationId)?.rating ?? null;

    setMessages((current) =>
      current.map((m) => (m.conversationId === conversationId ? { ...m, rating } : m))
    );

    try {
      await rateConversation(conversationId, rating);
    } catch {
      setMessages((current) =>
        current.map((m) => (m.conversationId === conversationId ? { ...m, rating: previous } : m))
      );
      setError("Your rating wasn't saved. Try again.");
    }
  }

  const canSend = !isLoading && !isRestoring && input.trim().length > 0;

  return (
    <div className="flex h-full flex-col">
      <header className="flex items-center gap-3 border-b border-jade-100 px-4 py-3">
        <button
          type="button"
          onClick={onOpenMenu}
          aria-label="Open chats"
          className="-ml-1 rounded-lg p-1.5 text-ink hover:bg-mint-50 focus-visible:outline-2 focus-visible:outline-jade-700 md:hidden"
        >
          <MenuIcon />
        </button>
        <div className="min-w-0 flex-1">
          <h1 className="truncate font-semibold text-ink">{business?.display_name ?? "Rabta"}</h1>
        </div>
        <div className="flex shrink-0 items-center gap-3">
          <WhatsAppButton />
          <p className="flex items-center gap-1.5 text-xs text-slate-soft">
            <span className={`h-2 w-2 rounded-full ${STATUS_DOTS[status]}`} aria-hidden="true" />
            {STATUS_LABELS[status]}
          </p>
        </div>
      </header>

      <div className="flex-1 overflow-y-auto">
        <div
          className="mx-auto w-full max-w-3xl space-y-4 px-4 py-6"
          role="log"
          aria-live="polite"
          aria-label="Conversation"
        >
          {isRestoring && <p className="text-sm text-slate-soft">Loading this chat...</p>}

          {!isRestoring && messages.length === 0 && (
            <div className="pt-6 md:pt-14">
              <h2 className="text-2xl font-semibold text-ink md:text-3xl">
                What are you looking for today?
              </h2>
              <p className="mt-2 text-slate-soft">I can help you with:</p>

              <ul className="mt-5 flex flex-wrap gap-2" aria-label="What Rabta can do">
                {CAPABILITIES.map((item) => (
                  <li
                    key={item.label}
                    className="inline-flex items-center gap-2 rounded-full border border-jade-100 bg-mint-50 px-4 py-2 text-sm font-medium text-jade-700"
                  >
                    <span aria-hidden="true">{item.icon}</span>
                    {item.label}
                  </li>
                ))}
              </ul>

              <p className="mt-6 text-sm text-slate-soft">
                Type your question below. For example:{" "}
                <span className="font-medium text-ink">&ldquo;taramira oil 250 ml do&rdquo;</span>
              </p>
              <p className="mt-1 text-sm text-slate-soft">
                Want to talk to a person? Use the WhatsApp button at the top.
              </p>
            </div>
          )}

          {messages.map((message) => {
            const isUser = message.role === "user";
            const urdu = isUrduScript(message.content);
            const orderId = isUser ? undefined : message.content.match(ORDER_ID_PATTERN)?.[0];

            return (
              <div
                key={message.key}
                className={`flex flex-col ${isUser ? "items-end" : "items-start"}`}
              >
                <div
                  dir="auto"
                  lang={urdu ? "ur" : undefined}
                  className={`max-w-[85%] px-4 py-2.5 md:max-w-[75%] ${
                    isUser
                      ? "rounded-2xl rounded-br-md bg-jade-700 text-white"
                      : "rounded-2xl rounded-bl-md border border-jade-100 bg-mint-50 text-ink"
                  } ${urdu ? "urdu-text" : "leading-relaxed"}`}
                >
                  {isUser ? (
                    <p className="whitespace-pre-wrap">{message.content}</p>
                  ) : (
                    <MessageContent text={message.content} />
                  )}
                </div>

                {orderId && (
                  <div className="mt-2 flex flex-wrap gap-2">
                    <a
                      href={`/receipt/${orderId}?session=${encodeURIComponent(sessionId)}`}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="rounded-lg bg-jade-700 px-2.5 py-1 text-xs text-white hover:bg-jade-700/90 sm:text-sm"
                    >
                      View receipt
                    </a>
                    <WhatsAppButton
                      message={`Assalam-o-Alaikum, mera order ${orderId} ke baare mein sawal hai.`}
                    />
                  </div>
                )}

                {!isUser && message.conversationId !== undefined && (
                  <RatingButtons
                    rating={message.rating}
                    onRate={(rating) => handleRate(message.conversationId!, rating)}
                  />
                )}
              </div>
            );
          })}

          {isLoading && (
            <div className="flex items-center gap-1.5 px-1" aria-label="Rabta is typing">
              <span className="h-2 w-2 rounded-full bg-jade-700/60 motion-safe:animate-bounce" />
              <span className="h-2 w-2 rounded-full bg-jade-700/60 motion-safe:animate-bounce [animation-delay:150ms]" />
              <span className="h-2 w-2 rounded-full bg-jade-700/60 motion-safe:animate-bounce [animation-delay:300ms]" />
            </div>
          )}

          {error && (
            <p role="alert" className="text-sm text-red-700">
              {error}
            </p>
          )}

          <div ref={bottomRef} />
        </div>
      </div>

      <form
        onSubmit={handleSubmit}
        className="border-t border-jade-100 px-4 pt-3 pb-[max(0.75rem,env(safe-area-inset-bottom))]"
      >
        <div className="mx-auto flex w-full max-w-3xl items-end gap-2">
          <label htmlFor="chat-input" className="sr-only">
            Message
          </label>
          <textarea
            id="chat-input"
            value={input}
            onChange={(event) => setInput(event.target.value)}
            onKeyDown={handleKeyDown}
            placeholder="Type your question..."
            rows={1}
            maxLength={1000}
            dir="auto"
            className="max-h-40 min-h-11 flex-1 resize-none rounded-xl border border-jade-100 px-4 py-2.5 text-ink [field-sizing:content] placeholder:text-slate-soft focus:border-jade-700 focus:outline-none"
          />
          <button
            type="submit"
            disabled={!canSend}
            aria-label="Send message"
            className="grid h-11 w-11 shrink-0 place-items-center rounded-xl bg-jade-700 text-white hover:bg-jade-700/90 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-jade-700 disabled:opacity-40"
          >
            <SendIcon />
          </button>
        </div>
        <p className="mx-auto mt-2 w-full max-w-3xl text-center text-xs text-slate-soft">
          Rabta is an AI assistant and can make mistakes. Your order is placed only after you
          confirm the total.
        </p>
      </form>
    </div>
  );
}
