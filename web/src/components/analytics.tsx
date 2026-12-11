"use client";

import { usePathname } from "next/navigation";
import { useEffect } from "react";

import { pageView } from "@/lib/analytics";

/** Counts each page view (our own analytics, ADR-0016); admin pages are not counted. */
export function Analytics() {
  const path = usePathname();
  useEffect(() => {
    if (path && !path.startsWith("/admin") && !path.startsWith("/dashboard")) pageView(path);
  }, [path]);
  return null;
}
