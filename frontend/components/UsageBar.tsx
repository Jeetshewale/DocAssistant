import type { Usage } from "@/lib/api";

export function UsageBar({ usage }: { usage: Usage | null }) {
  if (!usage || usage.unlimited) return null; // admins have no limit
  const leftPercent = Math.max(0, Math.min(100, Math.round((usage.left / usage.limit) * 100)));

  return (
    <div className="flex items-center gap-2.5 rounded-full bg-soft px-3 py-1.5 text-sm text-body">
      <span className="h-1.5 w-12 rounded-full bg-line" aria-hidden="true">
        <span className="block h-1.5 rounded-full bg-ink" style={{ width: `${leftPercent}%` }} />
      </span>
      {usage.left} of {usage.limit} questions left today
    </div>
  );
}