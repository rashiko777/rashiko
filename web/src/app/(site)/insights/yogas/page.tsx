import type { Metadata } from "next";

import { YogasInsight } from "@/components/insights/views";
import { InsightsNav } from "@/components/insights/nav";

export const metadata: Metadata = {
  title: "Yogas and doshas in your chart, free",
  description: "The classical planetary combinations (yogas) and challenges (doshas) that hold in your chart, each explained with its source, and the Manglik check.",
};

export default function Page() {
  return (
    <div className="mx-auto w-full max-w-6xl px-5 pt-8 pb-16 sm:px-8">
      <InsightsNav current="/insights/yogas" />
      <h1 className="mt-6 font-display text-4xl font-bold tracking-tight sm:text-5xl">Yogas and doshas</h1>
      <p className="mt-4 mb-10 max-w-2xl text-lg leading-relaxed text-slate">The planetary combinations in your chart that classical texts single out, each with its reading and source.</p>
      <YogasInsight />
    </div>
  );
}
