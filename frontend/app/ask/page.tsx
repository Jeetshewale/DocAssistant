"use client";

import { useRouter } from "next/navigation";
import { type FormEvent, useEffect, useState } from "react";
import { AnswerCard } from "@/components/AnswerCard";
import { Header } from "@/components/Header";
import { UploadCard } from "@/components/UploadCard";
import { UsageBar } from "@/components/UsageBar";
import { ApiError, ask, type AskResult, getUsage, listDocuments, type Usage } from "@/lib/api";
import { useMe } from "@/lib/useMe";

const SUGGESTIONS = [
  "Summarise this document in three points",
  "What are the key dates or deadlines?",
  "What does it say about costs or fees?",
];

function messageFor(err: unknown): string {
  if (!(err instanceof ApiError)) return "Can't reach the server. Is the API running?";
  if (err.status === 400) return "That question was blocked by a safety check. Try asking it differently.";
  if (err.status === 429) return "You've reached today's question limit. It resets at midnight UTC.";
  if (err.status === 503) return "The AI service is busy. Please try again in a minute.";
  return err.message;
}

export default function AskPage() {
  const me = useMe();
  const router = useRouter();
  const [question, setQuestion] = useState("");
  const [asked, setAsked] = useState("");
  const [result, setResult] = useState<AskResult | null>(null);
  const [usage, setUsage] = useState<Usage | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [docCount, setDocCount] = useState<number | null>(null);
  const [needsUpload, setNeedsUpload] = useState(false);

  useEffect(() => {
    if (!me) return;
    getUsage().then(setUsage).catch(() => undefined);
    listDocuments()
      .then((docs) => setDocCount(docs.length))
      .catch(() => undefined);
  }, [me]);

  async function submit(text: string) {
    const q = text.trim();
    if (!q || busy) return;
      if (docCount === 0) {
      setResult(null);
      setError(null);
      setNeedsUpload(true);
      return; // no documents yet: don't spend a question or a Gemini call
    }
    setNeedsUpload(false);
    setBusy(true);
    setError(null);
    try {
      setResult(await ask(q));
      setAsked(q);
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) {
        router.replace("/login");
        return;
      }
      setError(messageFor(err));
    } finally {
      setBusy(false);
      getUsage().then(setUsage).catch(() => undefined); // refresh "questions left"
    }
  }

  function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    void submit(question);
  }

  if (!me) return null; // checking who's logged in

  return (
    <>
      <Header me={me} />
      <main className="mx-auto flex max-w-[880px] flex-col gap-10 px-6 pt-16 pb-20 sm:px-8">
        <form onSubmit={onSubmit} className="flex flex-col gap-4">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <span className="font-mono text-[13px] tracking-[0.12em] text-muted uppercase">Ask your documents</span>
            <UsageBar usage={usage} />
          </div>
          <label htmlFor="question" className="text-5xl leading-[1.05] font-medium tracking-tight">
            What would you like to <span className="text-muted">know</span>?
          </label>
          <p className="text-muted">Answers come only from documents you can access, and every fact links to its source.</p>

          {me.role !== "viewer" && (
            <UploadCard
              onUploaded={() => {
                setDocCount((count) => (count ?? 0) + 1);
                setNeedsUpload(false);
              }}
            />
          )}

          <div className="flex items-center gap-2.5 rounded-2xl border border-line bg-surface py-2 pr-2 pl-5 shadow-sm focus-within:border-ink">
            <input
              id="question"
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
              maxLength={2000}
              placeholder="Ask anything about your documents…"
              className="h-12 min-w-0 flex-1 bg-transparent text-lg outline-none placeholder:text-muted"
            />
            <button type="submit" disabled={busy || !question.trim()} className="h-12 rounded-xl bg-card px-6 font-semibold text-ink disabled:opacity-50">
              {busy ? "Thinking…" : "Ask"}
            </button>
          </div>

          <div className={`flex flex-wrap gap-2 text-sm ${docCount === 0 ? "hidden" : ""}`}>
            {SUGGESTIONS.map((s) => (
              <button
                key={s}
                type="button"
                onClick={() => {
                  setQuestion(s);
                  void submit(s);
                }}
                className="h-9 rounded-full border border-line bg-surface px-3.5 text-body hover:border-ink"
              >
                {s}
              </button>
            ))}
          </div>
        </form>

        {error && (
          <p role="alert" className="rounded-xl border border-danger/30 bg-surface px-4 py-3 text-danger">
            {error}
          </p>
        )}

        {needsUpload && (
          <p role="status" className="rounded-xl border border-line bg-surface px-4 py-3 text-body">
            {me.role === "viewer"
              ? "No documents have been shared with you yet. Ask an editor to share one."
              : "Upload a document first, then ask your question."}
          </p>
        )}

        {busy && !result && <p className="text-muted">Searching your documents…</p>}
        {result && <AnswerCard key={result.trace_id} question={asked} result={result} />}
      </main>
    </>
  );
}