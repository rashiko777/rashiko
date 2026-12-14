import type { Metadata } from "next";

import { LagnaRashiView } from "@/components/kundli/views";
import { ToolPage } from "@/components/tool-page";

export const metadata: Metadata = {
  title: "Lagna and Rashi: your ascendant and Moon sign, free",
  description: "Find your Lagna (ascendant), Rashi (Moon sign) and Vedic Sun sign from your birth details, with what each says about you.",
  alternates: { canonical: "/kundli/lagna-and-rashi" },
};

export default function Page() {
  return (
    <ToolPage
      path="/kundli/lagna-and-rashi"
      title="Lagna and Rashi"
      lead={<p>The two signs a Vedic chart is read from: the Lagna, the sign rising in the east when you were born, and the Rashi, the sign the Moon was in. Your Rashi is the sign to read in a daily rashiphal.</p>}
    >
      <LagnaRashiView />
    </ToolPage>
  );
}
