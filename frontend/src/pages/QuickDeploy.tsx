import { useState } from "react";
import { Sparkles } from "lucide-react";

import { useServer } from "@/hooks/useServer";

export function QuickDeploy() {
  const { server } = useServer();
  const [tab, setTab] = useState<"market" | "controller">("market");

  if (!server) {
    return <p className="p-6 text-[var(--color-text-muted)]">Select a server</p>;
  }

  return (
    <div className="-m-6 flex h-[calc(100%+3rem)] flex-col">
      <div className="flex items-center gap-3 border-b border-[var(--color-border)] bg-[var(--color-surface)] px-4 py-3">
        <Sparkles className="h-4 w-4 text-[var(--color-primary)]" />
        <h1 className="text-sm font-semibold">Quick Deploy</h1>
        <div className="ml-auto flex">
          <button
            onClick={() => setTab("market")}
            className={`px-3 py-1.5 text-xs ${tab === "market" ? "border-b-2 border-[var(--color-primary)] text-[var(--color-primary)]" : "text-[var(--color-text-muted)]"}`}
          >
            Market-first
          </button>
          <button
            onClick={() => setTab("controller")}
            className={`px-3 py-1.5 text-xs ${tab === "controller" ? "border-b-2 border-[var(--color-primary)] text-[var(--color-primary)]" : "text-[var(--color-text-muted)]"}`}
          >
            Controller-first
          </button>
        </div>
      </div>
      <div className="flex-1 p-4 text-sm text-[var(--color-text-muted)]">
        {tab === "market" ? "Market-first tab — coming next task" : "Controller-first tab — coming next task"}
      </div>
    </div>
  );
}
