"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { type FormEvent, useState } from "react";
import AuthAside from "@/components/AuthAside";
import { ApiError, login, registerUser } from "@/lib/api";

const USERNAME_RULE = /^[A-Za-z0-9_]{3,30}$/;
const MIN_PASSWORD = 12;

export default function RegisterPage() {
  const router = useRouter();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [confirm, setConfirm] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  function validate(): string | null {
    if (!USERNAME_RULE.test(username)) return "Username must be 3–30 letters, numbers or _.";
    if (password.length < MIN_PASSWORD) return `Password must be at least ${MIN_PASSWORD} characters.`;
    if (password !== confirm) return "The two passwords do not match.";
    return null;
  }

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const problem = validate();
    if (problem) {
      setError(problem);
      return;
    }
    setError(null);
    setBusy(true);
    try {
      await registerUser(username, password);
      try {
        await login(username, password);
      } catch {
        router.replace("/login"); // account exists; let them sign in normally
        return;
      }
      router.replace("/ask");
    } catch (err) {
      if (err instanceof ApiError && err.status === 409) setError("That username is taken. Try another one.");
      else if (err instanceof ApiError && err.status === 429) setError("Too many sign-ups right now. Please try again later.");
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
            <h1 className="text-4xl font-medium tracking-tight">Create an account</h1>
            <p className="mt-1 text-muted">Your documents stay private to you.</p>
          </div>

          <label className="flex flex-col gap-1.5 text-[15px] font-semibold">
            Username
            <input
              value={username}
              onChange={(e) => setUsername(e.target.value.trim())}
              autoComplete="username"
              maxLength={30}
              required
              className="h-13 rounded-xl border border-line bg-surface px-4 font-normal outline-none focus:border-ink"
            />
            <span className="text-sm font-normal text-muted">3–30 letters, numbers or _</span>
          </label>

          <label className="flex flex-col gap-1.5 text-[15px] font-semibold">
            Password
            <span className="flex h-13 items-center rounded-xl border border-line bg-surface pr-1.5 pl-4 focus-within:border-ink">
              <input
                type={showPassword ? "text" : "password"}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                autoComplete="new-password"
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
            <span className="text-sm font-normal text-muted">At least {MIN_PASSWORD} characters</span>
          </label>

          <label className="flex flex-col gap-1.5 text-[15px] font-semibold">
            Confirm password
            <input
              type={showPassword ? "text" : "password"}
              value={confirm}
              onChange={(e) => setConfirm(e.target.value)}
              autoComplete="new-password"
              required
              className="h-13 rounded-xl border border-line bg-surface px-4 font-normal outline-none focus:border-ink"
            />
          </label>

          {error && (
            <p role="alert" className="text-sm text-danger">
              {error}
            </p>
          )}

          <button type="submit" disabled={busy} className="h-[54px] bg-ink font-semibold text-paper disabled:opacity-60">
            {busy ? "Creating account…" : "Create account"}
          </button>

          <p className="text-center text-sm text-muted">
            Already have an account?{" "}
            <Link href="/login" className="font-semibold text-ink underline">
              Sign in
            </Link>
          </p>
        </form>
      </main>
    </div>
  );
}