import { TrashIcon } from "@/components/icons";
import { ChatSession } from "@/lib/session";
import RateList from "@/components/RateList";
type Props = {
  sessions: ChatSession[];
  currentId: string | null;
  onNewChat: () => void;
  onSelect: (id: string) => void;
  onDelete: (id: string) => void;
};
import { useBusiness } from "@/lib/business";
export default function Sidebar({ sessions, currentId, onNewChat, onSelect, onDelete }: Props) {
  const business = useBusiness();
  return (
    <div className="flex h-full flex-col bg-mint-50">
      <div className="flex items-center gap-3 px-4 pt-5 pb-4">
        <span
          className="grid h-10 w-10 place-items-center rounded-full bg-jade-700 font-urdu text-xl text-white"
          aria-hidden="true"
        >
          ر
        </span>
        <div>
          <p className="font-semibold text-ink">{business?.display_name ?? "Customer Support"}</p>
          <p className="text-xs text-slate-soft">{business?.tagline ?? "Natures Fresh Organic Store"}</p>
        </div>
      </div>

      <div className="px-3">
        <button
          type="button"
          onClick={onNewChat}
          className="w-full rounded-lg border border-jade-700 px-4 py-2 text-sm font-medium text-jade-700 hover:bg-jade-100 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-jade-700"
        >
          New chat
        </button>
      </div>
      <div className="pt-3">
        <RateList />
      </div>
      <p className="px-4 pt-5 pb-2 text-xs text-slate-soft">Your chats on this device</p>

      <nav aria-label="Chats" className="flex-1 overflow-y-auto px-2 pb-4">
        <ul className="space-y-0.5">
          {sessions.map((session) => {
            const active = session.id === currentId;
            return (
              <li
                key={session.id}
                className={`group flex items-center rounded-lg ${
                  active ? "bg-jade-100" : "hover:bg-jade-100/60"
                }`}
              >
                <button
                  type="button"
                  onClick={() => onSelect(session.id)}
                  aria-current={active ? "true" : undefined}
                  className="min-w-0 flex-1 truncate px-3 py-2 text-left text-sm text-ink focus-visible:outline-2 focus-visible:outline-jade-700"
                >
                  {session.title}
                </button>
                <button
                  type="button"
                  onClick={() => onDelete(session.id)}
                  aria-label={`Delete chat: ${session.title}`}
                  className="mr-1 rounded p-1.5 text-slate-soft hover:text-red-700 focus-visible:opacity-100 focus-visible:outline-2 focus-visible:outline-jade-700 md:opacity-0 md:group-hover:opacity-100"
                >
                  <TrashIcon className="h-4 w-4" />
                </button>
              </li>
            );
          })}
        </ul>
      </nav>
    </div>
  );
}
