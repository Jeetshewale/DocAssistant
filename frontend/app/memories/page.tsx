"use client";

import { type FormEvent, useCallback, useEffect, useState } from "react";
import { AppPage } from "@/components/AppPage";
import { addMemory, ApiError, deleteMemory, listMemories, type Memory } from "@/lib/api";

const MAX_CHARS = 300;
const MAX_MEMORIES = 20;

function memoryError(err: unknown): string {
  if (!(err instanceof ApiError)) return "Can't reach the server. Is the API running?";
  if (err.status === 400 && err.message.startsWith("injection")) {
    return 'This looks like an instruction to the assistant, so it can\'t be saved. Try a preference, like "Keep answers short".';
  }
  return err.message;
}

export default function MemoriesPage() {
  return <AppPage>{() => <Memories />}</AppPage>;
}

function Memories() {
  const [items, setItems] = useState<Memory[] | null>(null);
  const [text, setText] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const refresh = useCallback(() => {
    listMemories()
      .then(setItems)
      .catch(() => setItems([]));
  }, []);

  useEffect(() => {
    refresh();
  }, [refresh]);

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const value = text.trim();
    if (!value || busy) return;
    setBusy(true);
    setError(null);
    try {
      await addMemory(value);
      setText("");
      refresh();
    } catch (err) {
      setError(memoryError(err));
    } finally {
      setBusy(false);
    }
  }

  async function remove(id: number) {
    setError(null);
    try {
      await deleteMemory(id);
      setItems((current) => current?.filter((m) => m.id !== id) ?? null);
    } catch {
      setError("Couldn't delete that memory. Please try again.");
    }
  }

  return (
    <div className="flex flex-wrap gap-8">
      <div className="flex min-w-0 flex-[999_1_520px] flex-col gap-7">
        <div>
          <h1 className="text-[44px] leading-[1.1] font-medium tracking-tight">
            What DocAssist <span className="text-muted">remembers</span>
          </h1>
          <p className="mt-1.5 text-muted">Short preferences that shape your answers, like your office or how long answers should be.</p>
        </div>

        <form onSubmit={onSubmit} className="flex flex-col gap-2">
          <label htmlFor="memory" className="text-[15px] font-semibold">
            Add a memory
          </label>
          <div className="flex flex-wrap gap-2.5">
            <input
              id="memory"
              value={text}
              onChange={(e) => setText(e.target.value)}
              maxLength={MAX_CHARS}
              placeholder="e.g. Keep answers to one short sentence"
              aria-invalid={error ? true : undefined}
              aria-describedby={error ? "memory-error" : "memory-hint"}
              className={`h-[52px] min-w-0 flex-[1_1_320px] rounded-xl border bg-surface px-4 outline-none placeholder:text-muted focus:border-ink ${
                error ? "border-danger" : "border-line"
              }`}
            />
            <button type="submit" disabled={busy || !text.trim()} className="h-[52px] bg-ink px-6 font-semibold text-paper disabled:opacity-50">
              {busy ? "Saving…" : "Save memory"}
            </button>
          </div>
          {error && (
            <p id="memory-error" role="alert" className="text-sm text-danger">
              {error}
            </p>
          )}
          <p id="memory-hint" className="text-sm text-muted">
            {items?.length ?? 0} of {MAX_MEMORIES} memories · {text.length}/{MAX_CHARS} characters
          </p>
        </form>

        <section aria-label="Saved memories" className="flex flex-col gap-3">
          <h2 className="text-[22px] font-medium">Saved</h2>
          {items === null && <p className="text-muted">Loading…</p>}
          {items?.length === 0 && <p className="text-muted">Nothing saved yet. Your preferences will appear here.</p>}
          {items?.map((memory) => (
            <div key={memory.id} className="flex items-center gap-4 rounded-2xl border border-line bg-surface px-5 py-4">
              <div className="min-w-0 flex-1">
                <p className="font-semibold">{memory.text}</p>
                <p className="text-sm text-muted">Added {new Date(memory.created_at).toLocaleDateString()}</p>
              </div>
              <button
                type="button"
                onClick={() => void remove(memory.id)}
                aria-label={`Delete memory: ${memory.text}`}
                className="h-11 rounded-xl border border-line px-4 text-sm font-medium text-body hover:border-danger hover:text-danger"
              >
                Delete
              </button>
            </div>
          ))}
        </section>
      </div>

      <aside aria-label="How memories work" className="flex flex-[1_1_300px] flex-col gap-3 self-start rounded-[18px] border border-line bg-surface p-6">
        <h2 className="text-[22px] font-medium">How memories work</h2>
        <ol className="flex flex-col gap-3 text-[15px] text-body">
          <li><strong className="font-semibold text-ink">1.</strong> Only you can add them, here. Documents and the assistant never can.</li>
          <li><strong className="font-semibold text-ink">2.</strong> They are preferences. They never override how DocAssist cites sources or keeps you safe.</li>
          <li><strong className="font-semibold text-ink">3.</strong> Emails and card numbers are hidden before saving.</li>
          <li><strong className="font-semibold text-ink">4.</strong> Delete one any time, and it is gone from your next question.</li>
        </ol>
      </aside>
    </div>
  );
}