"use client";

import { useEffect, useState } from "react";
import { getHealth } from "@/lib/api";

type BackendStatus = "checking" | "online" | "offline";

const LABELS: Record<BackendStatus, string> = {
  checking: "Checking backend...",
  online: "Backend is online",
  offline: "Backend is offline",
};

const DOT_COLORS: Record<BackendStatus, string> = {
  checking: "bg-yellow-400",
  online: "bg-green-500",
  offline: "bg-red-500",
};

export default function Home() {
  const [status, setStatus] = useState<BackendStatus>("checking");

  useEffect(() => {
    getHealth()
      .then((data) => setStatus(data.status === "healthy" ? "online" : "offline"))
      .catch(() => setStatus("offline"));
  }, []);

  return (
    <main className="flex min-h-screen items-center justify-center bg-gray-50">
      <div className="rounded-2xl bg-white p-8 shadow">
        <h1 className="text-2xl font-semibold text-gray-900">Rabta AI</h1>
        <p className="mt-3 flex items-center gap-2 text-gray-600">
          <span className={`h-3 w-3 rounded-full ${DOT_COLORS[status]}`} />
          {LABELS[status]}
        </p>
      </div>
    </main>
  );
}
