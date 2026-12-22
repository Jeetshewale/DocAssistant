"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { type FormEvent, useState } from "react";
import AuthAside from "@/components/AuthAside";
import { ApiError, login } from "@/lib/api";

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
      <AuthAside />

      <main className="flex flex-[1_1_460px] items-center justify-center px-8 py-14">
        <form onSubmit={onSubmit} className="flex w-full max-w-[420px] flex-col gap-5">
          <div>
            <h1 className="text-4xl font-medium tracking-tight">Sign in</h1>
            <p className="mt-1 text-muted">Welcome back. Sign in to your documents.</p>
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

          {error && (
            <p role="alert" className="text-sm text-danger">
              {error}
            </p>
          )}

          <button type="submit" disabled={busy} className="h-[54px] bg-ink font-semibold text-paper disabled:opacity-60">
            {busy ? "Signing in…" : "Sign in"}
          </button>

          
          <p className="text-center text-sm text-muted">
            New here?{" "}
            <Link href="/register" className="font-semibold text-ink underline">
              Create an account
            </Link>
          </p>

          <p className="rounded-xl bg-soft px-4 py-3.5 text-sm text-body">
            For your security you are signed out after 30 minutes. Your documents are private to your account.
          </p>
        </form>
      </main>
    </div>
  );
}