import type { Metadata } from "next";

import { ReportsOverview } from "@/components/report-pages";

export const metadata: Metadata = {
  title: "Astrology reports: Kundali, career, marriage, wealth and dasha reports",
  description:
    "Vedic astrology reports as a PDF: the Detailed Horoscope, Brihat Kundali, career, marriage, wealth, dasha and divisional chart reports and the Comprehensive Vedic Horoscope, with their prices.",
  alternates: { canonical: "/reports" },
};

export default function Page() {
  return <ReportsOverview />;
}
