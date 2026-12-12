import type { Metadata } from "next";

import { TransitsInsight } from "@/components/insights/views";
import { InsightsNav } from "@/components/insights/nav";

export const metadata: Metadata = {
  title: "Your transits today (gochara), free",
  description: "Where the planets are today, counted from your Moon sign and Lagna, which are in good houses for you, Sade Sati, and Saturn, Jupiter, Rahu and Ketu over the year ahead.",
};

export default function Page() {
  return (
    <div className="mx-auto w-full max-w-6xl px-5 pt-8 pb-16 sm:px-8">
      <InsightsNav current="/insights/transits" />
      <h1 className="mt-6 font-display text-4xl font-bold tracking-tight sm:text-5xl">Your transits</h1>
      <p className="mt-4 mb-10 max-w-2xl text-lg leading-relaxed text-slate">Where the planets are today counted from your own Moon sign and Lagna, and what the slow planets bring over the year ahead.</p>
      <TransitsInsight />
    </div>
  );
}
