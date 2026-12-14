import type { Metadata } from "next";

import { NakshatraTable } from "@/components/kundli/views";
import { PanchangFocusPage } from "@/components/panchang-focus-page";
import { ToolPage } from "@/components/tool-page";

export const metadata: Metadata = {
  title: "Today's nakshatra, with its end time",
  description: "The nakshatra the Moon is in today for your city, with the time it changes, and all 27 nakshatras with their lords, deities, gana and nadi.",
  alternates: { canonical: "/panchang/nakshatra" },
};

export default function Page() {
  return (
    <ToolPage
      path="/panchang/nakshatra"
      title="Today's nakshatra"
      lead={<p>The nakshatra of the day is the lunar mansion the Moon is passing through. The Moon moves through one nakshatra in about a day, so the day&rsquo;s nakshatra usually changes once, at the time shown. It is one of the five limbs of the panchang, and it guides the choice of muhurta.</p>}
    >
      <PanchangFocusPage focus="nakshatra" />
      <section className="mt-16 grid gap-4">
        <h2 className="font-display text-[1.9rem] leading-tight font-bold">The 27 nakshatras</h2>
        <NakshatraTable />
      </section>
    </ToolPage>
  );
}
