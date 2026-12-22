"use client";

import { type ChangeEvent, useRef, useState } from "react";
import { ApiError, type DocumentItem, uploadDocument } from "@/lib/api";

const MAX_MB = 5;

type Status =
  | { kind: "idle" }
  | { kind: "busy"; file: string }
  | { kind: "ok"; file: string }
  | { kind: "error"; message: string };

/** The dashed "Add a document" card: pick a file, upload it, show progress. */
export function UploadCard({
  onUploaded,
  canShare = false,
}: {
  onUploaded?: (doc: DocumentItem) => void;
  canShare?: boolean;
}) {
  const fileInput = useRef<HTMLInputElement>(null);
  const [shared, setShared] = useState(false);
  const [status, setStatus] = useState<Status>({ kind: "idle" });
  const busy = status.kind === "busy";

  async function onFile(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0];
    event.target.value = ""; // lets you pick the same file again later
    if (!file) return;
    if (file.size > MAX_MB * 1_000_000) {
      setStatus({ kind: "error", message: `${file.name} is larger than ${MAX_MB} MB.` });
      return;
    }
    setStatus({ kind: "busy", file: file.name });
    try {
      const saved = await uploadDocument(file, canShare && shared);
      setStatus({ kind: "ok", file: saved.filename });
      onUploaded?.(saved);
    } catch (err) {
      setStatus({
        kind: "error",
        message: err instanceof ApiError ? err.message : "Upload failed. Is the API running?",
      });
    }
  }

  return (
    <div className="flex flex-col gap-3 rounded-[18px] border-[1.5px] border-dashed border-[#bdb6af] bg-surface px-6 py-5">
      <div className="flex flex-wrap items-center gap-4">
        <div className="min-w-[220px] flex-1">
          <p className="text-sm text-muted">
            PDF or Word files, up to {MAX_MB} MB. {canShare ? "Private unless you share it." : "Private to your account."}
          </p>
        </div>
        <button
          type="button"
          onClick={() => fileInput.current?.click()}
          disabled={busy}
          className="h-12 bg-ink px-6 font-semibold text-paper shadow-md disabled:opacity-60"
        >
          {busy ? "Uploading…" : "+ Upload a document"}
        </button>
        <input
          ref={fileInput}
          type="file"
          accept=".pdf,.docx"
          onChange={onFile}
          className="hidden"
          aria-hidden="true"
          tabIndex={-1}
        />
      </div>

      {canShare && (
        <label className="flex w-fit cursor-pointer items-center gap-3 text-sm text-body">
          <input type="checkbox" checked={shared} onChange={(e) => setShared(e.target.checked)} className="size-4 accent-ink" />
          Share with every user
        </label>
      )}

      {status.kind === "busy" && (
        <div role="status" className="flex items-center gap-3 rounded-xl bg-soft px-4 py-3.5 text-[15px] text-body">
          <span className="size-5 shrink-0 rounded-full border-2 border-line border-t-ink motion-safe:animate-spin" aria-hidden="true" />
          <span>
            Reading <strong className="font-semibold text-ink">{status.file}</strong> and making it searchable…
          </span>
        </div>
      )}

      {status.kind === "ok" && (
        <div role="status" className="flex items-center gap-3 rounded-xl bg-ink px-4 py-3.5 text-paper shadow-md">
          <span className="grid size-8 shrink-0 place-items-center rounded-full bg-paper text-ink" aria-hidden="true">
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="3" strokeLinecap="round" strokeLinejoin="round">
              <path d="M5 12.5l4.5 4.5L19 7" />
            </svg>
          </span>
          <span className="text-[15px]">
            <strong className="font-semibold">{status.file}</strong> is uploaded and ready. Ask about it below.
          </span>
          <button
            type="button"
            onClick={() => setStatus({ kind: "idle" })}
            aria-label="Dismiss"
            className="ml-auto grid size-8 shrink-0 place-items-center rounded-lg text-xl leading-none text-paper/80 hover:bg-paper/15 hover:text-paper"
          >
            ×
          </button>
        </div>
      )}

      {status.kind === "error" && (
        <div role="alert" className="flex items-center gap-3 rounded-xl border border-danger/30 bg-[#fdecea] px-4 py-3.5 text-[15px] text-danger">
          <span className="grid size-6 shrink-0 place-items-center rounded-full bg-danger text-sm font-bold text-paper" aria-hidden="true">
            !
          </span>
          {status.message}
        </div>
      )}
    </div>
  );
}