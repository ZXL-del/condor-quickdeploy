import { ShieldAlert } from "lucide-react";

const STORAGE_KEY = "condor_quick_deploy_confirmed_servers";

function getConfirmed(): Set<string> {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    return raw ? new Set(JSON.parse(raw)) : new Set();
  } catch {
    return new Set();
  }
}

export function isFirstDeploy(server: string): boolean {
  return !getConfirmed().has(server);
}

export function markConfirmed(server: string): void {
  const set = getConfirmed();
  set.add(server);
  localStorage.setItem(STORAGE_KEY, JSON.stringify([...set]));
}

export function ConfirmFirstDeploy({
  server, onConfirm, onCancel,
}: {
  server: string;
  onConfirm: () => void;
  onCancel: () => void;
}) {
  return (
    <>
      <div className="fixed inset-0 z-40 bg-black/50" onClick={onCancel} />
      <div className="fixed left-1/2 top-1/2 z-50 w-[420px] -translate-x-1/2 -translate-y-1/2 rounded-xl border border-[var(--color-border)] bg-[var(--color-bg)] p-5 shadow-2xl">
        <div className="flex items-center gap-2 text-[var(--color-warning)]">
          <ShieldAlert className="h-4 w-4" />
          <h3 className="text-sm font-semibold">First deploy on "{server}"</h3>
        </div>
        <p className="mt-3 text-xs text-[var(--color-text-muted)]">
          Quick Deploy will spawn a real Hummingbot bot using real capital on this server.
          You can stop it from the Bots tab at any time.
        </p>
        <div className="mt-4 flex justify-end gap-2">
          <button
            onClick={onCancel}
            className="rounded border border-[var(--color-border)] px-3 py-1.5 text-xs text-[var(--color-text-muted)] hover:bg-[var(--color-surface-hover)]"
          >
            Cancel
          </button>
          <button
            onClick={() => { markConfirmed(server); onConfirm(); }}
            className="rounded bg-[var(--color-primary)] px-3 py-1.5 text-xs font-medium text-white"
          >
            Proceed
          </button>
        </div>
      </div>
    </>
  );
}
