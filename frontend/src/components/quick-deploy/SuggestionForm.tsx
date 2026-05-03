import { Loader2, RefreshCw, Rocket, Sparkles } from "lucide-react";
import { useEffect, useState } from "react";

import { ConfirmFirstDeploy, isFirstDeploy } from "@/components/quick-deploy/ConfirmFirstDeploy";
import { RiskBadge } from "@/components/quick-deploy/RiskBadge";
import type { QuickDeploySuggestion } from "@/lib/api";
import { useServer } from "@/hooks/useServer";

interface Props {
  suggestion: QuickDeploySuggestion | null;
  loading: boolean;
  onResuggest: () => void;
  onDeploy: (params: Record<string, unknown>) => void;
  deploying: boolean;
  deployError: string | null;
}

export function SuggestionForm({
  suggestion, loading, onResuggest, onDeploy, deploying, deployError,
}: Props) {
  const { server } = useServer();
  const [pendingParams, setPendingParams] = useState<Record<string, unknown> | null>(null);
  const [edits, setEdits] = useState<Record<string, unknown>>({});
  useEffect(() => {
    setEdits(suggestion?.params ?? {});
  }, [suggestion]);

  if (loading) {
    return (
      <div className="flex h-full items-center justify-center text-[var(--color-text-muted)]">
        <Loader2 className="h-5 w-5 animate-spin" />
        <span className="ml-2 text-xs">Asking AI for suggestions...</span>
      </div>
    );
  }

  if (!suggestion) {
    return (
      <div className="flex h-full items-center justify-center p-4 text-center text-xs text-[var(--color-text-muted)]">
        Pick a market and a controller — suggestions will appear here.
      </div>
    );
  }

  const aiKeys = new Set(Object.keys(suggestion.params ?? {}));
  const entries = Object.entries(edits);
  const hasUserError = false;  // server clamps are surfaced; client schema validation is v2

  return (
    <div className="flex h-full flex-col">
      <div className="border-b border-[var(--color-border)] p-3">
        <div className="mb-1 flex items-center gap-2 text-[10px] uppercase tracking-wider text-[var(--color-text-muted)]">
          <Sparkles className="h-3 w-3 text-[var(--color-primary)]" /> AI reasoning
        </div>
        <p className="text-xs text-[var(--color-text)]">{suggestion.reasoning}</p>
      </div>

      <div className="flex-1 overflow-y-auto p-3">
        <div className="mb-2 flex items-center justify-between">
          <span className="text-[10px] uppercase tracking-wider text-[var(--color-text-muted)]">
            Parameters · all editable
          </span>
          <RiskBadge clampedFields={suggestion.clamped_fields} hasUserError={hasUserError} />
        </div>
        <div className="grid grid-cols-1 gap-2">
          {entries.map(([key, value]) => {
            const isAI = aiKeys.has(key);
            const wasClamped = suggestion.clamped_fields.includes(key);
            const valueType = typeof value;
            return (
              <label key={key} className="flex items-center gap-2 text-xs">
                <span className="flex-1 truncate text-[var(--color-text-muted)]" title={key}>
                  {key}
                </span>
                {isAI && (
                  <Sparkles
                    className={`h-3 w-3 ${wasClamped ? "text-[var(--color-warning)]" : "text-[var(--color-primary)]"}`}
                    aria-label={wasClamped ? "AI-set, clamped to cap" : "AI-set"}
                  />
                )}
                {valueType === "boolean" ? (
                  <button
                    onClick={() => setEdits({ ...edits, [key]: !value })}
                    className={`rounded border px-2 py-0.5 ${value ? "border-[var(--color-primary)] bg-[var(--color-primary)]/10 text-[var(--color-primary)]" : "border-[var(--color-border)] text-[var(--color-text-muted)]"}`}
                  >
                    {value ? "true" : "false"}
                  </button>
                ) : (
                  <input
                    type={valueType === "number" ? "number" : "text"}
                    step="any"
                    value={String(value ?? "")}
                    onChange={(e) => {
                      const v = valueType === "number"
                        ? (e.target.value === "" ? "" : Number(e.target.value))
                        : e.target.value;
                      setEdits({ ...edits, [key]: v });
                    }}
                    className="w-32 rounded border border-[var(--color-border)] bg-[var(--color-bg)] px-2 py-0.5 text-right tabular-nums"
                  />
                )}
              </label>
            );
          })}
        </div>
      </div>

      {deployError && (
        <div className="border-t border-[var(--color-red)]/30 bg-[var(--color-red)]/10 px-3 py-2 text-[11px] text-[var(--color-red)]">
          {deployError}
        </div>
      )}

      <div className="flex items-center gap-2 border-t border-[var(--color-border)] p-3">
        <button
          onClick={onResuggest}
          disabled={deploying}
          className="flex items-center gap-1 rounded border border-[var(--color-border)] px-2 py-1.5 text-xs text-[var(--color-text-muted)] hover:bg-[var(--color-surface-hover)]"
        >
          <RefreshCw className="h-3 w-3" /> Re-suggest
        </button>
        <button
          onClick={() => {
              if (server && isFirstDeploy(server)) {
                setPendingParams(edits);
              } else {
                onDeploy(edits);
              }
            }}
          disabled={deploying || hasUserError}
          className="ml-auto flex items-center gap-2 rounded-lg bg-[var(--color-primary)] px-4 py-1.5 text-xs font-bold text-white disabled:opacity-50"
        >
          {deploying ? <Loader2 className="h-3 w-3 animate-spin" /> : <Rocket className="h-3 w-3" />}
          Deploy
        </button>
      </div>
      {pendingParams && server && (
        <ConfirmFirstDeploy
          server={server}
          onConfirm={() => { onDeploy(pendingParams); setPendingParams(null); }}
          onCancel={() => setPendingParams(null)}
        />
      )}
    </div>
  );
}
