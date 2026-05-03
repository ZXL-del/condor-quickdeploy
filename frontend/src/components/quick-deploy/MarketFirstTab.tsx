import { Loader2 } from "lucide-react";
import { useState } from "react";

import { RegimeCard } from "@/components/quick-deploy/RegimeCard";
import { SuggestionForm } from "@/components/quick-deploy/SuggestionForm";
import { useDeploy, useResuggest, useSnapshot, useSuggest } from "@/hooks/useQuickDeploy";
import type { Mode } from "@/lib/api";

interface Props {
  server: string;
  connector: string;
  pair: string;
  capital: number;
  mode: Mode;
}

export function MarketFirstTab({ server, connector, pair, capital, mode }: Props) {
  const { data: snap, isFetching: snapLoading } = useSnapshot(server, connector, pair);

  // Rank-mode call — controller omitted
  const rankArgs = snap ? { connector, pair, capital_quote: capital, mode } : null;
  const { data: rankData, isFetching: rankLoading } = useSuggest(server, rankArgs);
  const ranked = rankData?.suggestions ?? [];

  const [picked, setPicked] = useState<{ type: string; name: string } | null>(null);
  const suggestArgs = picked
    ? { connector, pair, capital_quote: capital, mode, controller: picked }
    : null;
  const { data: pickedData, isFetching: pickedLoading } = useSuggest(server, suggestArgs);
  const onResuggest = useResuggest(server);
  const deploy = useDeploy(server);
  const suggestion = pickedData?.suggestions?.[0] ?? null;

  return (
    <div className="flex h-full">
      <div className="w-72 shrink-0 overflow-y-auto border-r border-[var(--color-border)] p-3">
        {snapLoading && !snap && (
          <div className="flex items-center gap-2 text-xs text-[var(--color-text-muted)]">
            <Loader2 className="h-3 w-3 animate-spin" /> Loading snapshot...
          </div>
        )}
        {snap && <RegimeCard snapshot={snap} />}

        <div className="mt-3 text-[10px] uppercase tracking-wider text-[var(--color-text-muted)]">
          AI-ranked controllers
        </div>
        {rankLoading && !ranked.length && (
          <div className="mt-2 flex items-center gap-2 text-xs text-[var(--color-text-muted)]">
            <Loader2 className="h-3 w-3 animate-spin" /> Asking AI...
          </div>
        )}
        <div className="mt-2 grid grid-cols-1 gap-1">
          {ranked.slice(0, 3).map((s) => {
            const active = picked?.type === s.controller_type && picked?.name === s.controller_name;
            return (
              <button
                key={`${s.controller_type}-${s.controller_name}`}
                onClick={() => setPicked({ type: s.controller_type, name: s.controller_name })}
                className={`rounded border px-2 py-1.5 text-left text-xs ${
                  active
                    ? "border-[var(--color-primary)] bg-[var(--color-primary)]/10"
                    : "border-[var(--color-border)] hover:bg-[var(--color-surface-hover)]"
                }`}
              >
                <div className="flex items-center justify-between font-medium">
                  <span>{s.controller_name}</span>
                  <span className="text-[10px] text-[var(--color-text-muted)]">{s.score.toFixed(2)}</span>
                </div>
                <div className="mt-0.5 text-[10px] leading-snug text-[var(--color-text-muted)]">
                  {s.reasoning}
                </div>
              </button>
            );
          })}
        </div>
      </div>

      <div className="flex-1">
        <SuggestionForm
          suggestion={suggestion}
          loading={pickedLoading && !!picked}
          onResuggest={onResuggest}
          onDeploy={(params) => {
            if (!picked) return;
            deploy.mutate({
              controller_type: picked.type,
              controller_name: picked.name,
              params,
            });
          }}
          deploying={deploy.isPending}
          deployError={deploy.error instanceof Error ? deploy.error.message : null}
        />
      </div>
    </div>
  );
}
