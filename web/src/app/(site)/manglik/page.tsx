import type { Metadata } from "next";

import { ManglikInsight } from "@/components/insights/views";

export const metadata: Metadata = {
  title: "Manglik check (Mangal dosha), free",
  description:
    "Is your chart Manglik? Mars counted from the Lagna, the Moon and Venus, with the classical cancellations, explained calmly.",
};

export default function ManglikPage() {
  return (
    <div className="mx-auto w-full max-w-6xl px-5 pt-8 pb-16 sm:px-8">
      <h1 className="font-display text-4xl font-bold tracking-tight sm:text-5xl">Manglik check</h1>
      <p className="mt-4 mb-10 max-w-2xl text-lg leading-relaxed text-slate">
        Whether Mars is placed for Mangal dosha in your chart, counted from the Lagna and the Moon, with the classical
        cancellations and the working shown.
      </p>
      <ManglikInsight />
    </div>
  );
}
