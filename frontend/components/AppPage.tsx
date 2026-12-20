"use client";

import type { ReactNode } from "react";
import { Header } from "@/components/Header";
import type { Me } from "@/lib/api";
import { useMe } from "@/lib/useMe";

/** Checks who is logged in, shows the header, then the page. */
export function AppPage({ children }: { children: (me: Me) => ReactNode }) {
  const me = useMe();
  if (!me) return null; // redirecting to /login, or still checking

  return (
    <>
      <Header me={me} />
      <main className="mx-auto flex max-w-[1080px] flex-col gap-8 px-6 pt-14 pb-20 sm:px-8">
        {children(me)}
      </main>
    </>
  );
}