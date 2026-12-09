import type { Metadata } from "next";
import { Suspense } from "react";

import { RuleEditor } from "@/components/studio-rule-editor";

export const metadata: Metadata = { title: "Edit rule", robots: { index: false, follow: false } };

export default function AdminRuleEditPage() {
  return (
    <div className="mx-auto w-full max-w-6xl px-6 pt-8 pb-10">
      <h1 className="font-display text-4xl font-extrabold tracking-tight">Rule Studio</h1>
      <div className="mt-6">
        <Suspense fallback={<p className="text-slate">Loading the rule</p>}>
          <RuleEditor />
        </Suspense>
      </div>
    </div>
  );
}
