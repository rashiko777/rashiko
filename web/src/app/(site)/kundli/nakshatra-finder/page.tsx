import type { Metadata } from "next";

import { NakshatraFinderView, NakshatraTable } from "@/components/kundli/views";
import { ToolPage } from "@/components/tool-page";

export const metadata: Metadata = {
  title: "Nakshatra finder: your birth star, pada and name letters",
  description: "Find your janma nakshatra and pada from your birth details: its ruling planet, deity, symbol, gana, nadi and yoni, and the name letters for your pada.",
  alternates: { canonical: "/kundli/nakshatra-finder" },
};

export default function Page() {
  return (
    <ToolPage
      path="/kundli/nakshatra-finder"
      title="Nakshatra finder"
      lead={<p>Your birth nakshatra (janma nakshatra) is the one of the 27 lunar mansions the Moon was in when you were born. It sets your Vimshottari dasha, your name letters and the Gana, Nadi and Yoni used in marriage matching.</p>}
    >
      <NakshatraFinderView />
      <section className="mt-16 grid gap-4">
        <h2 className="font-display text-[1.9rem] leading-tight font-bold">The 27 nakshatras</h2>
        <p className="max-w-3xl leading-relaxed text-slate">Each nakshatra spans 13°20′ of the sidereal zodiac, starting from 0° Aries, and is divided into four padas of 3°20′. The lords repeat in the order of the Vimshottari dasha: Ketu, Venus, Sun, Moon, Mars, Rahu, Jupiter, Saturn, Mercury.</p>
        <NakshatraTable />
      </section>
    </ToolPage>
  );
}
