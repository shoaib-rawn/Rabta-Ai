"use client";

import { useBusiness } from "@/lib/business";
import { whatsappLink } from "@/lib/whatsapp";

type Props = { message?: string };

export default function WhatsAppButton({ message }: Props) {
  const business = useBusiness();
  if (!business?.whatsapp) return null;

  const text = message ?? `Assalam-o-Alaikum, mujhe ${business.display_name} se ek sawal poochna hai.`;

  return (
    <a
      href={whatsappLink(business.whatsapp, text)}
      target="_blank"
      rel="noopener noreferrer"
      className="shrink-0 rounded-lg border border-jade-700 px-2.5 py-1 text-xs text-jade-700 hover:bg-jade-100 sm:text-sm"
    >
      <span className="hidden sm:inline">Chat on </span>WhatsApp
    </a>
  );
}
