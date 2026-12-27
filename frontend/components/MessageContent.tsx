import ReactMarkdown, { type Components } from "react-markdown";
import remarkGfm from "remark-gfm";

const components: Components = {
  p: ({ children }) => <p className="mb-2 last:mb-0">{children}</p>,

  h1: ({ children }) => <p className="mb-2 font-semibold">{children}</p>,
  h2: ({ children }) => <p className="mb-2 font-semibold">{children}</p>,
  h3: ({ children }) => <p className="mb-2 font-semibold">{children}</p>,

  ul: ({ children }) => <ul className="mb-2 list-disc space-y-1 ps-5 last:mb-0">{children}</ul>,
  ol: ({ children }) => <ol className="mb-2 list-decimal space-y-1 ps-5 last:mb-0">{children}</ol>,
  li: ({ children }) => <li>{children}</li>,

  strong: ({ children }) => <strong className="font-semibold">{children}</strong>,

  // AI ke likhe links clickable nahi (Day 6): AI ghara hua link de sakta hai
  a: ({ children }) => <span className="underline decoration-dotted">{children}</span>,

  code: ({ children }) => (
    <code className="rounded bg-white/70 px-1 py-0.5 text-[0.9em]">{children}</code>
  ),

  // Tables: saaf dibba, aur choti screen par left-right scroll
  table: ({ children }) => (
    <div className="my-2 overflow-x-auto rounded-lg border border-jade-100 bg-white">
      <table className="w-full text-start text-sm">{children}</table>
    </div>
  ),
  thead: ({ children }) => <thead className="bg-mint-50 text-slate-soft">{children}</thead>,
  tr: ({ children }) => <tr className="border-b border-jade-100 last:border-0">{children}</tr>,
  th: ({ children }) => (
    <th className="whitespace-nowrap px-3 py-2 text-start font-medium">{children}</th>
  ),
  td: ({ children }) => <td className="whitespace-nowrap px-3 py-1.5">{children}</td>,
};

type Props = { text: string };

export default function MessageContent({ text }: Props) {
  return (
    <ReactMarkdown remarkPlugins={[remarkGfm]} components={components}>
      {text}
    </ReactMarkdown>
  );
}
