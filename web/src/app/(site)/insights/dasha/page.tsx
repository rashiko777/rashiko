import type { Metadata } from "next";

import { DashaInsight } from "@/components/insights/views";
import { InsightsNav } from "@/components/insights/nav";

export const metadata: Metadata = {
  title: "Your Vimshottari dasha periods, free",
  description: "The planetary periods of your life, worked out from the Moon’s nakshatra at birth: the one running now and every main period and sub-period, read for your chart.",
};

export default function Page() {
  return (
    <div className="mx-auto w-full max-w-6xl px-5 pt-8 pb-16 sm:px-8">
      <InsightsNav current="/insights/dasha" />
      <h1 className="mt-6 font-display text-4xl font-bold tracking-tight sm:text-5xl">Your dasha periods</h1>
      <p className="mt-4 mb-10 max-w-2xl text-lg leading-relaxed text-slate">Which planet&rsquo;s period you are in, when it changes, and what each period brings forward in your chart.</p>
      <DashaInsight />
    </div>
  );
}
