"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { clearToken, type Me } from "@/lib/api";

const TABS = [
  { href: "/ask", label: "Ask" },
  { href: "/documents", label: "Documents" },
  { href: "/memories", label: "Memories" },
];

export function Header({ me }: { me: Me | null }) {
  const pathname = usePathname();
  const router = useRouter();
  const tabs = me?.role === "admin" ? [...TABS, { href: "/admin", label: "Admin" }] : TABS;

  function signOut() {
    clearToken();
    router.replace("/login");
  }

  return (
    <header className="flex flex-wrap items-center gap-x-10 gap-y-3 border-b border-line bg-surface px-6 py-4 sm:px-14">
      <Link href="/" className="flex items-center gap-2.5 text-[19px] font-semibold tracking-tight">
        <span className="grid size-7 place-items-center bg-ink text-paper" aria-hidden="true">
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
            <path d="M4 19.5V5a2 2 0 0 1 2-2h12v16H6a2 2 0 0 0-2 2z" />
            <path d="M8 7h6M8 11h4" />
          </svg>
        </span>
        DocAssist
      </Link>

      <nav aria-label="Main" className="flex flex-wrap gap-7 text-[15px]">
        {tabs.map((tab) => {
          const active = pathname.startsWith(tab.href);
          return (
            <Link
              key={tab.href}
              href={tab.href}
              aria-current={active ? "page" : undefined}
              className={active ? "border-b-2 border-ink py-1.5 font-semibold" : "py-1.5 text-muted hover:text-ink"}
            >
              {tab.label}
            </Link>
          );
        })}
      </nav>

      {me && (
        <div className="ml-auto flex items-center gap-3 text-sm">
          <span className="grid size-9 place-items-center rounded-full bg-card font-bold" aria-hidden="true">
            {me.username.charAt(0).toUpperCase()}
          </span>
          <span className="leading-tight">
            <strong className="font-semibold">{me.username}</strong>
            <br />
            <span className="capitalize text-muted">{me.role}</span>
          </span>
          <button onClick={signOut} className="ml-2 h-9 rounded-lg bg-card px-3 font-medium hover:bg-line">
            Sign out
          </button>
        </div>
      )}
    </header>
  );
}