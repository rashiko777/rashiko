import type { Metadata } from "next";

import { VargasInsight } from "@/components/insights/views";
import { InsightsNav } from "@/components/insights/nav";

export const metadata: Metadata = {
  title: "Your divisional charts (D1 to D60), free",
  description: "All your divisional charts (vargas), from the Rasi (D1) and Navamsa (D9) to the Shashtiamsa (D60), in North or South Indian style.",
};

export default function Page() {
  return (
    <div className="mx-auto w-full max-w-6xl px-5 pt-8 pb-16 sm:px-8">
      <InsightsNav current="/insights/divisional-charts" />
      <h1 className="mt-6 font-display text-4xl font-bold tracking-tight sm:text-5xl">Divisional charts</h1>
      <p className="mt-4 mb-10 max-w-2xl text-lg leading-relaxed text-slate">Each area of life has its own chart, made by dividing every sign into parts: the Navamsa (D9) for marriage, the Dasamsa (D10) for career, and more.</p>
      <VargasInsight />
    </div>
  );
}
