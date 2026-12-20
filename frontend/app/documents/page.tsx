"use client";

import { type ChangeEvent, useCallback, useEffect, useRef, useState } from "react";
import { AppPage } from "@/components/AppPage";
import { ApiError, type DocumentItem, listDocuments, type Me, uploadDocument } from "@/lib/api";

const MAX_MB = 5;

type Status = { kind: "idle" | "busy" | "ok" | "error"; text: string };

export default function DocumentsPage() {
  return <AppPage>{(me) => <Documents me={me} />}</AppPage>;
}

function Documents({ me }: { me: Me }) {
  const [docs, setDocs] = useState<DocumentItem[] | null>(null);
  const [shared, setShared] = useState(false);
  const [status, setStatus] = useState<Status>({ kind: "idle", text: "" });
  const fileInput = useRef<HTMLInputElement>(null);
  const canUpload = me.role !== "viewer";

  const refresh = useCallback(() => {
    listDocuments()
      .then(setDocs)
      .catch(() => setDocs([]));
  }, []);

  useEffect(() => {
    refresh();
  }, [refresh]);

  async function onFile(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0];
    event.target.value = ""; // lets you pick the same file again later
    if (!file) return;
    if (file.size > MAX_MB * 1_000_000) {
      setStatus({ kind: "error", text: `${file.name} is larger than ${MAX_MB} MB.` });
      return;
    }
    setStatus({ kind: "busy", text: `Reading ${file.name} and making it searchable…` });
    try {
      const saved = await uploadDocument(file, shared);
      setStatus({ kind: "ok", text: `${saved.filename} is ready. Ask about it on the Ask page.` });
      refresh();
    } catch (err) {
      setStatus({
        kind: "error",
        text: err instanceof ApiError ? err.message : "Upload failed. Is the API running?",
      });
    }
  }

  const statusColour = { idle: "", busy: "text-body", ok: "text-ink", error: "text-danger" }[status.kind];

  return (
    <>
      <div className="flex flex-wrap items-end justify-between gap-5">
        <div>
          <h1 className="text-[44px] leading-[1.1] font-medium tracking-tight">Your documents</h1>
          <p className="mt-1.5 text-muted">Everything DocAssist can answer from: your own files and the shared ones.</p>
        </div>
        {canUpload && (
          <button
            type="button"
            onClick={() => fileInput.current?.click()}
            disabled={status.kind === "busy"}
            className="h-[52px] bg-ink px-6 text-[17px] font-semibold text-paper shadow-md disabled:opacity-60"
          >
            + Upload a document
          </button>
        )}
        <input ref={fileInput} type="file" accept=".pdf,.docx" onChange={onFile} className="hidden" aria-hidden="true" tabIndex={-1} />
      </div>

      {canUpload && (
        <section aria-label="Upload" className="flex flex-col gap-3 rounded-[20px] border border-line bg-surface px-7 py-6 shadow-sm">
          <label className="flex cursor-pointer items-center gap-3 text-[15px]">
            <input type="checkbox" checked={shared} onChange={(e) => setShared(e.target.checked)} className="size-5 accent-ink" />
            Share new uploads with everyone at your company
          </label>
          <p className="text-sm text-muted">Private by default. PDF and Word files up to {MAX_MB} MB.</p>
          {status.kind !== "idle" && (
            <p role="status" className={`text-[15px] font-medium ${statusColour}`}>
              {status.text}
            </p>
          )}
        </section>
      )}

      <div className="overflow-x-auto rounded-2xl border border-line bg-surface">
        <table className="w-full min-w-[520px] border-separate border-spacing-0 text-[15px]">
          <thead>
            <tr>
              <th scope="col" className="w-[15%] border-b border-line bg-[#faf8f6] px-5 py-3.5 text-left font-mono text-xs font-medium tracking-[0.08em] text-muted uppercase">Type</th>
              <th scope="col" className="w-[70%] border-b border-line bg-[#faf8f6] px-5 py-3.5 text-left font-mono text-xs font-medium tracking-[0.08em] text-muted uppercase">Name</th>
              <th scope="col" className="w-[15%] border-b border-line bg-[#faf8f6] px-5 py-3.5 text-left font-mono text-xs font-medium tracking-[0.08em] text-muted uppercase">ID</th>
            </tr>
          </thead>
          <tbody>
            {docs === null && (
              <tr>
                <td colSpan={3} className="px-5 py-6 text-muted">Loading…</td>
              </tr>
            )}
            {docs?.length === 0 && (
              <tr>
                <td colSpan={3} className="px-5 py-6 text-muted">No documents yet. Upload one to get started.</td>
              </tr>
            )}
            {docs?.map((doc) => (
              <tr key={doc.id}>
                <td className="border-b border-line px-5 py-4">
                  <span className="rounded-md bg-card px-2 py-1 font-mono text-[11px] font-semibold">
                    {doc.filename.toLowerCase().endsWith(".pdf") ? "PDF" : "DOC"}
                  </span>
                </td>
                <th scope="row" className="border-b border-line px-5 py-4 text-left font-semibold">{doc.filename}</th>
                <td className="border-b border-line px-5 py-4 font-mono text-sm text-muted">{doc.id}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </>
  );
}