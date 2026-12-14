import type { Metadata } from "next";

import { ChartStyleView } from "@/components/kundli/views";
import { ToolPage } from "@/components/tool-page";

export const metadata: Metadata = {
  title: "North Indian birth chart (kundli), free",
  description: "Your birth chart drawn in the North Indian diamond style, with every planet's sign, degree and house, from your date, time and place of birth.",
  alternates: { canonical: "/kundli/north-indian-chart" },
};

export default function Page() {
  return (
    <ToolPage
      path="/kundli/north-indian-chart"
      title="North Indian birth chart"
      lead={<p>The chart as it is drawn in North India: a square of diamonds where the houses stay in place and the signs move. The top diamond is always the 1st house, the Lagna; the numbers in the chart are the signs (1 is Aries, 12 is Pisces), and houses run anticlockwise from the top.</p>}
    >
      <ChartStyleView style="north" />
    </ToolPage>
  );
}
