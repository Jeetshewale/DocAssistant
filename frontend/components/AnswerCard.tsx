import type { AskResult } from "@/lib/api";

// Matches citations like [sample.pdf p.2]
const CITATION = /(\[[^\]\n]+?\.(?:pdf|docx) p\.\d+\])/;
const NOT_FOUND = "couldn't find";

export function AnswerCard({ question, result }: { question: string; result: AskResult }) {
  const parts = result.answer.split(CITATION);
  const sources = new Set(parts.filter((part) => CITATION.test(part)));
  const notFound = result.answer.replace("\u2019", "'").toLowerCase().includes(NOT_FOUND);
  const searches = result.tool_calls.filter((call) => call.name === "search_documents").length;

  return (
    <article className="flex flex-col gap-5 rounded-[20px] border border-line bg-surface p-7 shadow-sm sm:p-9">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <span className="font-mono text-[13px] tracking-[0.12em] text-muted uppercase">Answer</span>
        {sources.size > 0 && (
          <span className="rounded-full bg-card px-3 py-1 text-[13px] font-medium">
            ✓ Cites {sources.size} {sources.size === 1 ? "source" : "sources"}
          </span>
        )}
      </div>
      <p className="text-sm text-muted">{question}</p>

      {/* Shown as plain text with React, never as HTML: answers can contain document text. */}
      <p className={notFound ? "text-xl text-muted" : "text-2xl leading-snug font-medium tracking-tight"}>
        {parts.map((part, i) =>
          CITATION.test(part) ? (
            <span key={i} className="mx-1 inline-block rounded-md bg-card px-2 py-0.5 align-middle font-mono text-xs font-normal text-body">
              {part.slice(1, -1)}
            </span>
          ) : (
            <span key={i}>{part}</span>
          ),
        )}
      </p>

      <div className="flex flex-wrap items-center gap-2 border-t border-line pt-4 font-mono text-xs text-muted">
        <span>{searches} {searches === 1 ? "search" : "searches"}</span>
        <span aria-hidden="true">·</span>
        <span>trace {result.trace_id.slice(0, 8)}</span>
      </div>
    </article>
  );
}