import { useQuery } from "@tanstack/react-query";
import { useMemo, useState } from "react";

import { SuggestionForm } from "@/components/quick-deploy/SuggestionForm";
import { useDeploy, useResuggest, useSuggest } from "@/hooks/useQuickDeploy";
import { api, type Mode } from "@/lib/api";

interface Props {
  server: string;
  connector: string;
  pair: string;
  capital: number;
  mode: Mode;
}

export function ControllerFirstTab({ server, connector, pair, capital, mode }: Props) {
  const [picked, setPicked] = useState<{ type: string; name: string } | null>(null);
  const [search, setSearch] = useState("");

  const { data: catalog } = useQuery({
    queryKey: ["available-configs", server],
    queryFn: () => api.getAvailableConfigs(server),
    enabled: !!server,
  });

  const groups = catalog?.controller_types ?? {};

  const all = useMemo(() => {
    const out: { type: string; name: string }[] = [];
    for (const [t, names] of Object.entries(groups)) {
      for (const n of names) out.push({ type: t, name: n });
    }
    return out;
  }, [groups]);

  const filtered = useMemo(() => {
    if (!search.trim()) return all;
    const q = search.toLowerCase();
    return all.filter((c) => c.name.toLowerCase().includes(q) || c.type.toLowerCase().includes(q));
  }, [all, search]);

  const suggestArgs = picked
    ? { connector, pair, capital_quote: capital, mode, controller: picked }
    : null;
  const { data: suggestData, isFetching } = useSuggest(server, suggestArgs);
  const onResuggest = useResuggest(server);
  const deploy = useDeploy(server);
  const suggestion = suggestData?.suggestions?.[0] ?? null;

  return (
    <div className="flex h-full">
      <div className="w-72 shrink-0 overflow-y-auto border-r border-[var(--color-border)] p-3">
        <input
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          placeholder="Search controllers..."
          className="mb-3 w-full rounded border border-[var(--color-border)] bg-[var(--color-bg)] px-2 py-1.5 text-xs"
        />
        <div className="grid grid-cols-1 gap-1">
          {filtered.map((c) => {
            const active = picked?.type === c.type && picked?.name === c.name;
            return (
              <button
                key={`${c.type}-${c.name}`}
                onClick={() => setPicked(c)}
                className={`rounded border px-2 py-1.5 text-left text-xs ${
                  active
                    ? "border-[var(--color-primary)] bg-[var(--color-primary)]/10 text-[var(--color-primary)]"
                    : "border-[var(--color-border)] text-[var(--color-text)] hover:bg-[var(--color-surface-hover)]"
                }`}
              >
                <div className="font-medium">{c.name}</div>
                <div className="text-[10px] text-[var(--color-text-muted)]">{c.type}</div>
              </button>
            );
          })}
        </div>
      </div>

      <div className="flex-1">
        <SuggestionForm
          suggestion={suggestion}
          loading={isFetching && !!picked}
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
