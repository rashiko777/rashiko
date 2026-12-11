import type { Metadata } from "next";
import { Suspense } from "react";

import { NextSteps } from "@/components/next-steps";
import { PanchangView } from "@/components/panchang-view";
import { getPanchang } from "@/lib/server-api";

export const metadata: Metadata = {
  title: "Today's panchang and Rahu Kaal",
  description:
    "Tithi, nakshatra, yoga and karana with their end times, sunrise and sunset, Rahu Kaal, " +
    "Yamaganda, Gulika and Abhijit muhurta for any city and date.",
};

async function Today() {
  return <PanchangView initial={await getPanchang()} />;
}

export default function PanchangPage() {
  return (
    <div className="mx-auto w-full max-w-6xl px-5 pt-8 pb-16 sm:px-8">
      <h1 className="font-display text-4xl font-bold tracking-tight sm:text-5xl">Panchang and Rahu Kaal</h1>
      <p className="mt-4 mb-8 max-w-2xl text-lg leading-relaxed text-slate">
        The five limbs of the day with the times each one ends, and the day&rsquo;s timings. Shown for
        your town once you choose it (Ujjain until then); any city and any date.
      </p>
      <Suspense fallback={<p className="text-slate">Calculating today&rsquo;s panchang</p>}>
        <Today />
      </Suspense>
      <p className="mt-12 max-w-3xl text-sm leading-relaxed text-slate">
        Calculated with the Swiss Ephemeris and the Lahiri (Chitrapaksha) ayanamsa. The Vedic day
        runs from sunrise to the next sunrise; sunrise is when the top of the Sun appears, as
        printed panchangs give it. Rahu Kaal, Yamaganda and Gulika are each one eighth of the
        daytime, by weekday; Abhijit is the eighth of the day&rsquo;s fifteen muhurtas. Published
        panchangs can differ from these times by a minute or two.
      </p>
      <NextSteps from="panchang" />
    </div>
  );
}
