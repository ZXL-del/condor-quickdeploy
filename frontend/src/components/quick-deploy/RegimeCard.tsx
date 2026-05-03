import type { QuickDeploySnapshot } from "@/lib/api";

const REGIME_LABELS: Record<string, string> = {
  range_low_vol: "Range · Low vol",
  range_high_vol: "Range · High vol",
  trend_up: "Trend Up",
  trend_down: "Trend Down",
  breakout: "Breakout",
};

export function RegimeCard({ snapshot }: { snapshot: QuickDeploySnapshot }) {
  const atrPct = (snapshot.indicators.atr_14 * 100).toFixed(2);
  return (
    <div className="rounded border border-[var(--color-border)] p-3">
      <div className="text-[10px] uppercase tracking-wider text-[var(--color-text-muted)]">Regime</div>
      <div className="mt-0.5 text-sm font-semibold">
        {REGIME_LABELS[snapshot.regime_label] ?? snapshot.regime_label}
      </div>
      <div className="mt-1 text-[11px] text-[var(--color-text-muted)]">
        ATR-14: {atrPct}% · RSI-14: {snapshot.indicators.rsi_14.toFixed(0)}
      </div>
    </div>
  );
}
