import type { Metadata } from "next";
import { Suspense } from "react";

import { Overview } from "@/components/dashboard/overview";
import { Skeleton } from "@/components/ui/skeleton";

export const metadata: Metadata = { title: "Overview" };

/** Range and filters are read from the address in the browser, so the page shell is static. */
export default function DashboardPage() {
  return (
    <Suspense fallback={<Skeleton className="h-96" />}>
      <Overview />
    </Suspense>
  );
}
