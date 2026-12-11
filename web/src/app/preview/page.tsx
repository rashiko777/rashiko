import type { Metadata } from "next";

import { NextSteps } from "@/components/next-steps";
import { PreviewForm } from "@/components/preview-form";

export const metadata: Metadata = {
  title: "Your signs and chart, free",
  description: "Your Moon sign, nakshatra, name letters, Lagna, Sun sign, Manglik, Sade Sati, Rasi chart and current dasha, free and instantly.",
};

export default function PreviewPage() {
  return (
    <div className="mx-auto w-full max-w-6xl px-6 pt-8 pb-16">
      <h1 className="font-display text-4xl font-extrabold tracking-tight">Your free chart</h1>
      <p className="mt-2 font-display text-xl text-turmeric-deep">Moon sign, nakshatra, name letters, Manglik and Sade Sati</p>
      <p className="mt-4 mb-10 max-w-xl text-lg leading-relaxed text-slate">
        Enter the date, time and place of birth to see your Rasi chart, your signs and the
        essentials of your Kundli, calculated the same way as our full report.
      </p>
      <PreviewForm />
      <NextSteps from="chart" />
    </div>
  );
}
