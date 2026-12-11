import type { Metadata } from "next";
import { Suspense } from "react";

import { QuickReading } from "@/components/studio-quick";

export const metadata: Metadata = { title: "Add a reading" };

export default function AdminQuickReadingPage() {
  return (
    <div className="grid gap-6">
      <h1 className="text-2xl font-semibold tracking-tight">Rule studio</h1>
      <div>
        <Suspense fallback={<p className="text-slate">Loading</p>}>
          <QuickReading />
        </Suspense>
      </div>
    </div>
  );
}
