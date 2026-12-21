"use client";

import { useEffect, useMemo, useState } from "react";
import { AppPage } from "@/components/AppPage";
import { getTrace, listTraces, type TraceDetail, type TraceSummary } from "@/lib/api";

const STEP_NAMES: Record<string, string> = { generate: "Model call" };

function when(iso: string): string {
  const date = new Date(iso);
  const sameDay = date.toDateString() === new Date().toDateString();
  return sameDay
    ? date.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })
    : date.toLocaleDateString([], { day: "numeric", month: "short" });
}

function OutcomeBadge({ outcome }: { outcome: string }) {
  const blocked = outcome.startsWith("blocked");
  const failed = outcome === "error" || outcome === "max_steps";
  const colours = blocked || failed ? "bg-[#fdecea] text-danger" : "bg-card text-ink";
  return <span className={`rounded-full px-2.5 py-0.5 text-[13px] font-semibold ${colours}`}>{outcome.replace(":", ": ")}</span>;
}

export default function AdminPage() {
  return (
    <AppPage>
      {(me) =>
        me.role === "admin" ? (
          <Admin />
        ) : (
          <div className="flex flex-col gap-2">
            <h1 className="text-[44px] font-medium tracking-tight">Admins only</h1>
            <p className="text-muted">Traces show other people&apos;s questions, so only admins can see them.</p>
          </div>
        )
      }
    </AppPage>
  );
}

function Admin() {
  const [traces, setTraces] = useState<TraceSummary[] | null>(null);
  const [selected, setSelected] = useState<string | null>(null);
  const [detail, setDetail] = useState<TraceDetail | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    listTraces(20)
      .then((rows) => {
        setTraces(rows);
        setSelected(rows[0]?.id ?? null);
      })
      .catch(() => setError("Couldn't load traces. Is the API running?"));
  }, []);

  useEffect(() => {
    if (!selected) return;
    getTrace(selected)
      .then(setDetail)
      .catch(() => setDetail(null));
  }, [selected]);

  const stats = useMemo(() => {
    const rows = traces ?? [];
    const answered = rows.filter((t) => t.outcome === "answered");
    const blocked = rows.filter((t) => t.outcome.startsWith("blocked")).length;
    const avg = answered.length ? answered.reduce((sum, t) => sum + t.duration_ms, 0) / answered.length : 0;
    return [
      { label: "Questions", value: String(rows.length) },
      { label: "Answered", value: String(answered.length) },
      { label: "Blocked", value: String(blocked) },
      { label: "Average answer time", value: `${(avg / 1000).toFixed(1)} s` },
    ];
  }, [traces]);

  const total = detail?.steps.reduce((sum, s) => sum + s.ms, 0) || 1;

  return (
    <>
      <div>
        <h1 className="text-[44px] leading-[1.1] font-medium tracking-tight">Traces</h1>
        <p className="mt-1.5 text-muted">The latest 20 questions, step by step. Personal details are masked.</p>
      </div>
      {error && (
        <p role="alert" className="text-danger">
          {error}
        </p>
      )}

      <div className="grid grid-cols-2 gap-4 sm:grid-cols-4">
        {stats.map((s) => (
          <div key={s.label} className="rounded-2xl border border-line bg-surface px-5 py-4">
            <p className="text-sm text-muted">{s.label}</p>
            <p className="text-[34px] leading-tight font-medium tracking-tight">{s.value}</p>
          </div>
        ))}
      </div>

      <div className="flex flex-wrap items-start gap-6">
        <div className="min-w-0 flex-[999_1_560px] overflow-x-auto rounded-2xl border border-line bg-surface">
          <table className="w-full min-w-[600px] border-separate border-spacing-0 text-[15px]">
            <thead>
              <tr>
                {["Time", "Question", "Outcome", "Took", "Rating"].map((h) => (
                  <th key={h} scope="col" className="border-b border-line bg-[#faf8f6] px-4 py-3 text-left font-mono text-xs font-medium tracking-[0.08em] text-muted uppercase">
                    {h}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {traces?.length === 0 && (
                <tr>
                  <td colSpan={5} className="px-4 py-6 text-muted">No questions yet.</td>
                </tr>
              )}
              {traces?.map((t) => {
                const active = t.id === selected;
                return (
                  <tr key={t.id} className={active ? "bg-soft" : undefined}>
                    <td className="border-b border-line px-4 py-3 text-body">{when(t.started_at)}</td>
                    <th scope="row" className="border-b border-line px-4 py-3 text-left font-normal">
                      <button type="button" onClick={() => setSelected(t.id)} aria-pressed={active} className="text-left hover:underline">
                        {t.question || <em className="text-muted">Not stored: blocked before the model saw it</em>}
                      </button>
                    </th>
                    <td className="border-b border-line px-4 py-3"><OutcomeBadge outcome={t.outcome} /></td>
                    <td className="border-b border-line px-4 py-3 text-body">{(t.duration_ms / 1000).toFixed(1)} s</td>
                    <td className="border-b border-line px-4 py-3 font-semibold">{t.rating > 0 ? `+${t.rating}` : t.rating < 0 ? t.rating : "–"}</td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>

        <aside aria-label="Trace details" className="flex flex-[1_1_360px] flex-col gap-5 rounded-[18px] border border-line bg-surface p-6 shadow-sm">
          {!detail ? (
            <p className="text-muted">Select a question to see its steps.</p>
          ) : (
            <>
              <div className="flex items-center justify-between gap-3">
                <h2 className="text-[22px] font-medium">Trace details</h2>
                <span className="font-mono text-xs text-muted">{detail.id.slice(0, 8)}</span>
              </div>
              <div className="flex flex-col gap-1">
                <span className="font-mono text-xs tracking-[0.08em] text-muted uppercase">Answer</span>
                <p>{detail.answer || <em className="text-muted">No answer</em>}</p>
              </div>
              <div className="flex flex-col gap-3">
                <span className="font-mono text-xs tracking-[0.08em] text-muted uppercase">Steps</span>
                {detail.steps.length === 0 && <p className="text-sm text-muted">No steps: stopped before the model was called.</p>}
                {detail.steps.map((s) => (
                  <div key={s.seq} className="flex flex-col gap-1">
                    <div className="flex justify-between gap-3 text-sm">
                      <span>
                        {s.seq} · {STEP_NAMES[s.name] ?? s.name}
                        {!s.ok && <span className="ml-1 text-danger">(failed)</span>}
                      </span>
                      <span className="font-mono text-body">{s.ms.toLocaleString()} ms</span>
                    </div>
                    <div className="h-2 rounded-full bg-soft" aria-hidden="true">
                      <div className={`h-2 rounded-full ${s.kind === "tool" ? "bg-ink" : "bg-[#a39d96]"}`} style={{ width: `${Math.max(3, (s.ms / total) * 100)}%` }} />
                    </div>
                  </div>
                ))}
              </div>
              {detail.feedback.map((f, i) => (
                <div key={i} className="rounded-xl bg-soft px-4 py-3 text-[15px]">
                  <strong className="font-semibold">Rated {f.rating > 0 ? "+1 (helpful)" : "−1 (not helpful)"}</strong>
                  {f.comment && <p className="text-body">&ldquo;{f.comment}&rdquo;</p>}
                </div>
              ))}
            </>
          )}
        </aside>
      </div>
    </>
  );
}