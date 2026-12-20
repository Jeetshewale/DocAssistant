"use client";

import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { clearToken, getMe, getToken, type Me } from "@/lib/api";

/** The logged-in user, or a redirect to /login if there isn't one. */
export function useMe(): Me | null {
  const router = useRouter();
  const [me, setMe] = useState<Me | null>(null);

  useEffect(() => {
    if (!getToken()) {
      router.replace("/login");
      return;
    }
    getMe()
      .then(setMe)
      .catch(() => {
        clearToken();
        router.replace("/login");
      });
  }, [router]);

  return me;
}