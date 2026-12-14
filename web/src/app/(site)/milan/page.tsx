import type { Metadata } from "next";

import { Breadcrumbs } from "@/components/breadcrumbs";
import { NextSteps } from "@/components/next-steps";
import { MilanForm } from "@/components/milan-form";

export const metadata: Metadata = {
  title: "Free Kundli matching: guna milan score out of 36",
  description:
    "Free Ashtakoota guna milan out of 36 for two birth charts, with every koota's working, " +
    "Nadi, Bhakoot and Mangal dosha.",
};

export default function MilanPage() {
  return (
    <div className="mx-auto w-full max-w-6xl px-5 pt-8 pb-16 sm:px-8">
      <Breadcrumbs className="mb-5" trail={[{ label: "Kundli Milan" }]} />
      <h1 className="font-display text-4xl font-bold tracking-tight sm:text-5xl">Free Kundli matching</h1>
      <p className="mt-4 mb-10 max-w-2xl text-lg leading-relaxed text-slate">
        The classical Ashtakoota match of two birth charts: eight qualities of the Moon in each
        chart, scored out of 36, with Nadi, Bhakoot and Mangal dosha checked.
      </p>
      <MilanForm />
      <NextSteps from="milan" />
    </div>
  );
}
