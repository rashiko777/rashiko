import type { Metadata } from "next";

import { AnalyticsDashboard } from "@/components/analytics-dashboard";

export const metadata: Metadata = { title: "Visitors and usage", robots: { index: false, follow: false } };

export default function AdminAnalyticsPage() {
  return (
    <div className="mx-auto w-full max-w-6xl px-6 pt-8 pb-10">
      <h1 className="font-display text-4xl font-extrabold tracking-tight">Admin</h1>
      <div className="mt-6">
        <AnalyticsDashboard />
      </div>
    </div>
  );
}
