import type { Metadata } from "next";

import { PreviewForm } from "@/components/preview-form";

export const metadata: Metadata = {
  title: "Free chart preview",
  description: "Your Rasi chart, Lagna, Moon sign, nakshatra and current dasha, free and instantly.",
};

export default function PreviewPage() {
  return (
    <div className="mx-auto w-full max-w-6xl px-6 pt-8 pb-16">
      <h1 className="font-display text-4xl font-extrabold tracking-tight">Your chart, free</h1>
      <p className="mt-4 mb-10 max-w-xl text-lg leading-relaxed text-slate">
        Enter the date, time and place of birth to see your Rasi chart and the essentials of your
        Kundli, calculated the same way as our full report.
      </p>
      <PreviewForm />
    </div>
  );
}
