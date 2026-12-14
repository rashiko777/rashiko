import type { Metadata } from "next";

import { PositionsView } from "@/components/kundli/views";
import { ToolPage } from "@/components/tool-page";

export const metadata: Metadata = {
  title: "Planetary positions at birth: degrees, signs and nakshatras",
  description: "Where each graha was at your birth: its sign and exact degree, nakshatra and pada, the nakshatra's lord, its house and whether it was retrograde.",
  alternates: { canonical: "/kundli/planetary-positions" },
};

export default function Page() {
  return (
    <ToolPage
      path="/kundli/planetary-positions"
      title="Planetary positions"
      lead={<p>The nine grahas and the Lagna at the moment of birth: each one&rsquo;s sign and degree, its nakshatra and pada, and the house it falls in. Calculated with the Swiss Ephemeris, checked against Jagannatha Hora.</p>}
    >
      <PositionsView />
    </ToolPage>
  );
}
