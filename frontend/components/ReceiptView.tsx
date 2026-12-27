"use client";

import { startTransition, useEffect, useState } from "react";
import WhatsAppButton from "@/components/WhatsAppButton";
import { ApiError, getReceipt, Receipt } from "@/lib/api";

const STATUS_LABELS: Record<string, string> = {
  pending: "Received",
  confirmed: "Confirmed",
  shipped: "Shipped",
  delivered: "Delivered",
  cancelled: "Cancelled",
};

function money(amount: number) {
  return `Rs ${amount.toLocaleString("en-PK")}`;
}

function formatDate(value: string | null) {
  if (!value) return "";
  const utc = /[zZ]|[+-]\d\d:\d\d$/.test(value) ? value : `${value}Z`;
  return new Date(utc).toLocaleString("en-PK", {
    timeZone: "Asia/Karachi",
    dateStyle: "medium",
    timeStyle: "short",
  });
}

// null = dukaan batayegi, 0 = muft. Dono alag baatein hain
function deliveryLabel(fee: number | null) {
  if (fee === null) return "To be confirmed";
  return fee === 0 ? "Free" : money(fee);
}

type Props = { orderId: string; sessionId: string };

export default function ReceiptView({ orderId, sessionId }: Props) {
  const [receipt, setReceipt] = useState<Receipt | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let ignore = false;
    getReceipt(orderId, sessionId)
      .then((data) => {
        if (!ignore) startTransition(() => setReceipt(data));
      })
      .catch((err) => {
        if (ignore) return;
        const message =
          err instanceof ApiError && err.status === 404
            ? "This receipt was not found. Open it from the chat where you placed the order."
            : "Couldn't load the receipt. Check your connection and try again.";
        startTransition(() => setError(message));
      });
    return () => {
      ignore = true;
    };
  }, [orderId, sessionId]);

  if (error) {
    return <p className="mx-auto max-w-xl p-6 text-sm text-red-700">{error}</p>;
  }
  if (!receipt) {
    return <p className="mx-auto max-w-xl p-6 text-sm text-slate-soft">Loading receipt...</p>;
  }

  return (
    <main className="mx-auto max-w-xl p-6 text-ink">
      <header className="border-b border-jade-100 pb-4">
        <h1 className="text-xl font-semibold">{receipt.store.name}</h1>
        {receipt.store.address && (
          <p className="text-sm text-slate-soft">{receipt.store.address}</p>
        )}
        <p className="mt-3 text-sm font-medium text-jade-700">Order confirmation</p>
      </header>

      <dl className="mt-4 grid grid-cols-[auto_1fr] gap-x-6 gap-y-1 text-sm">
        <dt className="text-slate-soft">Order ID</dt>
        <dd className="text-right font-medium">{receipt.order_id}</dd>
        <dt className="text-slate-soft">Date</dt>
        <dd className="text-right">{formatDate(receipt.created_at)}</dd>
        <dt className="text-slate-soft">Status</dt>
        <dd className="text-right">{STATUS_LABELS[receipt.status] ?? receipt.status}</dd>
        <dt className="text-slate-soft">Customer</dt>
        <dd className="text-right">{receipt.customer_name}</dd>
        <dt className="text-slate-soft">Mobile</dt>
        <dd className="text-right">{receipt.phone}</dd>
        {receipt.address && (
          <>
            <dt className="text-slate-soft">Deliver to</dt>
            <dd className="break-words text-right" dir="auto">{receipt.address}</dd>
          </>
        )}
      </dl>

      <table className="mt-6 w-full text-sm">
        <thead className="border-b border-jade-100 text-left text-slate-soft">
          <tr>
            <th className="py-2 font-medium">Item</th>
            <th className="py-2 text-right font-medium">Price</th>
            <th className="py-2 text-right font-medium">Qty</th>
            <th className="py-2 text-right font-medium">Total</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-jade-100">
          {receipt.items.map((item) => (
            <tr key={`${item.name}-${item.size}`}>
              <td className="py-2">
                {item.name}
                {item.size && (
                  <span className="whitespace-nowrap text-slate-soft">{` \u00b7 ${item.size}`}</span>
                )}
              </td>
              <td className="whitespace-nowrap py-2 text-right">{money(item.unit_price)}</td>
              <td className="py-2 text-right">{item.quantity}</td>
              <td className="whitespace-nowrap py-2 text-right">{money(item.line_total)}</td>
            </tr>
          ))}
        </tbody>
        <tfoot>
          <tr className="border-t border-jade-100">
            <td className="pt-2" colSpan={3}>Items total</td>
            <td className="whitespace-nowrap pt-2 text-right">{money(receipt.items_total)}</td>
          </tr>
          <tr>
            <td className="py-2" colSpan={3}>Delivery</td>
            <td className="whitespace-nowrap py-2 text-right">
              {deliveryLabel(receipt.delivery_fee)}
            </td>
          </tr>
          <tr className="border-t-2 border-jade-700 font-semibold">
            <td className="py-2" colSpan={3}>Total</td>
            <td className="whitespace-nowrap py-2 text-right">{money(receipt.total)}</td>
          </tr>
        </tfoot>
      </table>

      {receipt.delivery_note && (
        <p className="mt-4 text-sm text-slate-soft">{receipt.delivery_note}</p>
      )}
      <p className="mt-1 text-xs text-slate-soft">{receipt.note}</p>

      <div className="mt-6 flex gap-2 print:hidden">
        <button
          type="button"
          onClick={() => window.print()}
          className="rounded-lg bg-jade-700 px-4 py-2 text-sm text-white hover:bg-jade-700/90"
        >
          Print / Save as PDF
        </button>
        <WhatsAppButton
          message={`Assalam-o-Alaikum, mera order ${receipt.order_id} ke baare mein sawal hai.`}
        />
      </div>
    </main>
  );
}
