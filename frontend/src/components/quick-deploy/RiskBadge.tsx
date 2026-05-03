import { AlertTriangle, CheckCircle, ShieldAlert } from "lucide-react";

export function RiskBadge({
  clampedFields, hasUserError,
}: {
  clampedFields: string[];
  hasUserError: boolean;
}) {
  if (hasUserError) {
    return (
      <div className="flex items-center gap-2 rounded border border-[var(--color-red)]/40 bg-[var(--color-red)]/10 px-2 py-1 text-[10px] text-[var(--color-red)]">
        <ShieldAlert className="h-3 w-3" /> Edit exceeds risk caps — fix before deploy
      </div>
    );
  }
  if (clampedFields.length > 0) {
    return (
      <div
        className="flex items-center gap-2 rounded border border-[var(--color-warning)]/40 bg-[var(--color-warning)]/10 px-2 py-1 text-[10px] text-[var(--color-warning)]"
        title={`Clamped: ${clampedFields.join(", ")}`}
      >
        <AlertTriangle className="h-3 w-3" /> {clampedFields.length} field(s) clamped to caps
      </div>
    );
  }
  return (
    <div className="flex items-center gap-2 rounded border border-[var(--color-green)]/40 bg-[var(--color-green)]/10 px-2 py-1 text-[10px] text-[var(--color-green)]">
      <CheckCircle className="h-3 w-3" /> Within risk caps
    </div>
  );
}
