import type { Metadata } from "next";

import { ChartStyleView } from "@/components/kundli/views";
import { ToolPage } from "@/components/tool-page";

export const metadata: Metadata = {
  title: "South Indian birth chart (kundli), free",
  description: "Your birth chart drawn in the South Indian square style, with every planet's sign, degree and house, from your date, time and place of birth.",
  alternates: { canonical: "/kundli/south-indian-chart" },
};

export default function Page() {
  return (
    <ToolPage
      path="/kundli/south-indian-chart"
      title="South Indian birth chart"
      lead={<p>The chart as it is drawn in South India: twelve boxes round a square where the signs stay in place and the houses move. Pisces is always the top-left box and the signs run clockwise; the box marked Lagna is your 1st house, and the houses are counted clockwise from it.</p>}
    >
      <ChartStyleView style="south" />
    </ToolPage>
  );
}
