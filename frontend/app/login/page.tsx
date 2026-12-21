"use client";

import { useRouter } from "next/navigation";
import { type FormEvent, useState } from "react";
import { ApiError, login } from "@/lib/api";
const DEMO_USERNAME = process.env.NEXT_PUBLIC_DEMO_USERNAME;
const DEMO_PASSWORD = process.env.NEXT_PUBLIC_DEMO_PASSWORD;

export default function LoginPage() {
  const router = useRouter();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);
    setBusy(true);
    try {
      await login(username, password);
      router.replace("/ask");
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) setError("Wrong username or password.");
      else if (err instanceof ApiError) setError(err.message);
      else setError("Something went wrong. Please try again.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="flex min-h-screen flex-wrap">
      <section aria-label="About DocAssist" className="flex flex-[1_1_420px] flex-col gap-10 bg-card px-8 py-14 sm:px-16">
        <span className="flex items-center gap-2.5 text-xl font-semibold">
          <span className="grid size-8 place-items-center bg-ink text-paper" aria-hidden="true">D</span>
          DocAssist
        </span>
        <div className="mt-auto flex max-w-lg flex-col gap-5">
          <h2 className="text-5xl leading-[1.05] font-medium tracking-tight">
            Ask your documents. <span className="text-muted">Get answers you can check.</span>
          </h2>
          <p className="text-body">
            Upload your policies and handbooks, ask in plain language, and every answer points to the exact page it came from.
          </p>
        </div>
        <ul className="mb-auto flex max-w-lg flex-col gap-3 text-body">
          <li>✓ Every fact cites its source page</li>
          <li>✓ You only see documents you are allowed to see</li>
          <li>✓ Protected against hidden instructions in files</li>
        </ul>
      </section>

      <main className="flex flex-[1_1_460px] items-center justify-center px-8 py-14">
        <form onSubmit={onSubmit} className="flex w-full max-w-[420px] flex-col gap-5">
          <div>
            <h1 className="text-4xl font-medium tracking-tight">Sign in</h1>
            <p className="mt-1 text-muted">Use the account your admin created for you.</p>
          </div>

          <label className="flex flex-col gap-1.5 text-[15px] font-semibold">
            Username
            <input
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              autoComplete="username"
              required
              className="h-13 rounded-xl border border-line bg-surface px-4 font-normal outline-none focus:border-ink"
            />
          </label>

          <label className="flex flex-col gap-1.5 text-[15px] font-semibold">
            Password
            <span className="flex h-13 items-center rounded-xl border border-line bg-surface pr-1.5 pl-4 focus-within:border-ink">
              <input
                type={showPassword ? "text" : "password"}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                autoComplete="current-password"
                required
                className="min-w-0 flex-1 bg-transparent font-normal outline-none"
              />
              <button
                type="button"
                onClick={() => setShowPassword((v) => !v)}
                className="h-10 rounded-lg px-3 text-sm font-medium text-muted hover:bg-card"
              >
                {showPassword ? "Hide" : "Show"}
              </button>
            </span>
          </label>

          {DEMO_USERNAME && DEMO_PASSWORD && (
            <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-line bg-surface px-4 py-3 text-sm">
              <span className="text-body">
                Try it with the demo account: <strong className="font-mono text-ink">{DEMO_USERNAME}</strong>
              </span>
              <button
                type="button"
                onClick={() => {
                  setUsername(DEMO_USERNAME);
                  setPassword(DEMO_PASSWORD);
                }}
                className="h-9 rounded-lg bg-card px-3 font-medium hover:bg-line"
              >
                Fill in demo details
              </button>
            </div>
          )}

          {error && (
            <p role="alert" className="text-sm text-danger">
              {error}
            </p>
          )}

          <button type="submit" disabled={busy} className="h-[54px] bg-ink font-semibold text-paper disabled:opacity-60">
            {busy ? "Signing in…" : "Sign in"}
          </button>

          <p className="rounded-xl bg-soft px-4 py-3.5 text-sm text-body">
            For your security you are signed out after 30 minutes. Everyone shares the demo account, so other visitors can see files uploaded there. Please do not upload private documents.
          </p>
        </form>
      </main>
    </div>
  );
}