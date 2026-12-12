import type { Metadata } from "next";

import { NextSteps } from "@/components/next-steps";
import { PreviewForm } from "@/components/preview-form";

export const metadata: Metadata = {
  title: "Your Janma Kundali, free",
  description: "Your Moon sign, nakshatra, name letters, Lagna, Sun sign, Manglik, Sade Sati, Rasi chart and current dasha, free and instantly.",
};

export default function PreviewPage() {
  return (
    <div className="mx-auto w-full max-w-6xl px-6 pt-8 pb-16">
      <h1 className="font-display text-4xl font-extrabold tracking-tight sm:text-5xl">Your Janma Kundali</h1>
      <p className="mt-3 font-display text-xl text-turmeric-deep">
        Discover your planetary blueprint through the wisdom of Vedic astrology.
      </p>
      <p className="mt-4 mb-10 max-w-xl text-lg leading-relaxed text-slate">
        Enter the date, time and place of birth for your birth chart, your Lagna, Moon sign and nakshatra,
        and the dasha you are in now: calculated the same way as our full reports, free.
      </p>
      <PreviewForm />
      <NextSteps from="chart" />
    </div>
  );
}
