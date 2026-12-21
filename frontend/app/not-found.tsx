import Link from "next/link";

export default function NotFound() {
  return (
    <main className="mx-auto flex min-h-screen max-w-[640px] flex-col justify-center gap-5 px-6">
      <span className="font-mono text-[13px] tracking-[0.08em] text-muted uppercase">[ 404 ]</span>
      <h1 className="text-5xl leading-[1.05] font-medium tracking-tight">This page doesn&apos;t exist.</h1>
      <p className="text-body">The link may be old, or the address may have a typo.</p>
      <div className="flex flex-wrap gap-2.5">
        <Link href="/ask" className="flex h-12 items-center bg-ink px-6 font-medium text-paper">Go to Ask</Link>
        <Link href="/" className="flex h-12 items-center rounded-lg bg-card px-6 font-medium">Home</Link>
      </div>
    </main>
  );
}