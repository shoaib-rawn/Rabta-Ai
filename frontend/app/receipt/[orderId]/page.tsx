"use client";

import { Suspense } from "react";
import { useParams, useSearchParams } from "next/navigation";
import ReceiptView from "@/components/ReceiptView";

function ReceiptContent() {
  const params = useParams<{ orderId: string }>();
  const searchParams = useSearchParams();
  return (
    <ReceiptView
      orderId={params.orderId}
      sessionId={searchParams.get("session") ?? ""}
    />
  );
}

export default function ReceiptPage() {
  return (
    <Suspense fallback={<p className="p-6 text-sm text-slate-soft">Loading receipt...</p>}>
      <ReceiptContent />
    </Suspense>
  );
}
