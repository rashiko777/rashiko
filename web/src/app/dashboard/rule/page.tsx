import type { Metadata } from "next";
import { Suspense } from "react";

import { RuleDetailPage } from "@/components/studio-rule-page";

export const metadata: Metadata = { title: "Rule" };

export default function AdminRulePage() {
  return (
    <div className="grid gap-6">
      <h1 className="text-2xl font-semibold tracking-tight">Rule studio</h1>
      <div>
        <Suspense fallback={<p className="text-slate">Loading the rule</p>}>
          <RuleDetailPage />
        </Suspense>
      </div>
    </div>
  );
}
