import { useQuery } from "@tanstack/react-query";

import { ExchangeSelector } from "@/components/market/ExchangeSelector";
import { PairSelector } from "@/components/market/PairSelector";
import { api, type Mode } from "@/lib/api";

interface TopBarProps {
  server: string;
  connector: string;
  pair: string;
  capital: number;
  mode: Mode;
  tab: "market" | "controller";
  onConnector: (c: string) => void;
  onPair: (p: string) => void;
  onCapital: (n: number) => void;
  onMode: (m: Mode) => void;
  onTab: (t: "market" | "controller") => void;
}

const MODES: Mode[] = ["low", "balanced", "aggressive"];

export function TopBar(p: TopBarProps) {
  const { data: connectors = [] } = useQuery({
    queryKey: ["connected-exchanges", p.server],
    queryFn: () => api.getConnectedExchanges(p.server),
    enabled: !!p.server,
  });

  return (
    <div className="flex items-center border-b border-[var(--color-border)] bg-[var(--color-surface)]">
      <div className="flex items-center border-r border-[var(--color-border)]">
        <PairSelector
          server={p.server} connector={p.connector} value={p.pair}
          onChange={p.onPair}
        />
        <div className="border-l border-[var(--color-border)]">
          <ExchangeSelector connectors={connectors} value={p.connector} onChange={p.onConnector} />
        </div>
      </div>

      <div className="flex items-center gap-2 border-r border-[var(--color-border)] px-3 py-2 text-xs">
        <span className="text-[var(--color-text-muted)]">Capital</span>
        <input
          type="number"
          value={p.capital}
          onChange={(e) => p.onCapital(Number(e.target.value) || 0)}
          className="w-20 rounded border border-[var(--color-border)] bg-[var(--color-bg)] px-2 py-1 text-right tabular-nums"
        />
        <span className="text-[var(--color-text-muted)]">USDT</span>
      </div>

      <div className="flex items-center gap-2 border-r border-[var(--color-border)] px-3 py-2 text-xs">
        <span className="text-[var(--color-text-muted)]">Mode</span>
        <div className="flex overflow-hidden rounded border border-[var(--color-border)]">
          {MODES.map((m) => (
            <button
              key={m}
              onClick={() => p.onMode(m)}
              className={`px-2 py-0.5 capitalize ${
                p.mode === m
                  ? "bg-[var(--color-primary)] text-white"
                  : "bg-[var(--color-bg)] text-[var(--color-text-muted)]"
              }`}
            >
              {m}
            </button>
          ))}
        </div>
      </div>

      <div className="ml-auto flex">
        {(["market", "controller"] as const).map((t) => (
          <button
            key={t}
            onClick={() => p.onTab(t)}
            className={`px-3 py-2 text-xs ${
              p.tab === t
                ? "border-b-2 border-[var(--color-primary)] text-[var(--color-primary)]"
                : "text-[var(--color-text-muted)]"
            }`}
          >
            {t === "market" ? "Market-first" : "Controller-first"}
          </button>
        ))}
      </div>
    </div>
  );
}
