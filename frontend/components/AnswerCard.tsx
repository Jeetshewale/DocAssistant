"use client";

import { useState } from "react";
import { type AskResult, sendFeedback } from "@/lib/api";

// Matches citations like [sample.pdf p.2]
const CITATION = /(\[[^\]\n]+?\.(?:pdf|docx) p\.\d+\])/;
const NOT_FOUND = "couldn't find";

type Source = { file: string; page: string };

/** "[sample.pdf p.2]" → { file: "sample.pdf", page: "2" } */
function parseCitation(citation: string): Source {
  const match = citation.match(/^\[(.+) p\.(\d+)\]$/);
  return match ? { file: match[1], page: match[2] } : { file: citation.slice(1, -1), page: "?" };
}

function Thumb({ down = false }: { down?: boolean }) {
  return (
    <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true" style={down ? { transform: "rotate(180deg)" } : undefined}>
      <path d="M7 10v11H3V10zM7 10l4-8a3 3 0 0 1 3 3v4h6a2 2 0 0 1 2 2.3l-1.4 8A2 2 0 0 1 18.6 21H7" />
    </svg>
  );
}

export function AnswerCard({ question, result }: { question: string; result: AskResult }) {
  const [vote, setVote] = useState<1 | -1 | null>(null);
  const [feedbackError, setFeedbackError] = useState(false);

  const parts = result.answer.split(CITATION);
  const sources = [...new Set(parts.filter((part) => CITATION.test(part)))].map(parseCitation);
  const notFound = result.answer.replace("\u2019", "'").toLowerCase().includes(NOT_FOUND);
  const searches = result.tool_calls.filter((call) => call.name === "search_documents").length;

  async function rate(rating: 1 | -1) {
    setFeedbackError(false);
    try {
      await sendFeedback(result.trace_id, rating);
      setVote(rating);
    } catch {
      setFeedbackError(true);
    }
  }

  const voteButton = (rating: 1 | -1, label: string) => (
    <button
      type="button"
      onClick={() => void rate(rating)}
      aria-label={label}
      aria-pressed={vote === rating}
      className={`grid size-11 place-items-center rounded-xl border ${
        vote === rating ? "border-ink bg-ink text-paper" : "border-line bg-surface text-body hover:border-ink"
      }`}
    >
      <Thumb down={rating === -1} />
    </button>
  );

  return (
    <article className="flex flex-col gap-5 rounded-[20px] border border-line bg-surface p-7 shadow-sm sm:p-9">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <span className="font-mono text-[13px] tracking-[0.12em] text-muted uppercase">Answer</span>
        {sources.length > 0 && (
          <span className="rounded-full bg-card px-3 py-1 text-[13px] font-medium">
            ✓ Cites {sources.length} {sources.length === 1 ? "source" : "sources"}
          </span>
        )}
      </div>
      <p className="text-sm text-muted">{question}</p>

      {/* Shown as plain text with React, never as HTML: answers can contain document text. */}
      <p className={notFound ? "text-xl text-muted" : "text-2xl leading-snug font-medium tracking-tight"}>
        {parts.map((part, i) =>
          CITATION.test(part) ? (
            <span key={i} className="mx-1 inline-block rounded-md bg-card px-2 py-0.5 align-middle font-mono text-xs font-normal text-body">
              {parseCitation(part).file} · page {parseCitation(part).page}
            </span>
          ) : (
            <span key={i}>{part}</span>
          ),
        )}
      </p>

      <div className="flex flex-wrap items-center gap-2.5 border-t border-line pt-4 text-[15px]">
        <span className="text-body">{vote ? "Thanks for your feedback." : "Was this helpful?"}</span>
        {voteButton(1, "Yes, helpful")}
        {voteButton(-1, "No, not helpful")}
        {feedbackError && (
          <span role="alert" className="text-sm text-danger">
            Couldn&apos;t save your feedback.
          </span>
        )}
        <span className="ml-auto font-mono text-xs text-muted">
          {searches} {searches === 1 ? "search" : "searches"} · trace {result.trace_id.slice(0, 8)}
        </span>
      </div>
    </article>
  );
}