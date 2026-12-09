"use client";

import { RuleView, useAdminGuard } from "@/components/studio";

export function RuleDetailPage() {
  const email = useAdminGuard();
  if (!email) return <p className="text-slate">Checking your sign-in</p>;
  return <RuleView />;
}
