import type { Metadata } from "next";
import { Suspense } from "react";

import { RuleEditor } from "@/components/studio-rule-editor";

export const metadata: Metadata = { title: "Edit rule" };

export default function AdminRuleEditPage() {
  return (
    <div className="grid gap-6">
      <h1 className="text-2xl font-semibold tracking-tight">Rule studio</h1>
      <div>
        <Suspense fallback={<p className="text-slate">Loading the rule</p>}>
          <RuleEditor />
        </Suspense>
      </div>
    </div>
  );
}
