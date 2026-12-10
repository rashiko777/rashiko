import type { Metadata } from "next";

import { HoroscopeOverviewPage } from "@/components/horoscope-pages";

export const metadata: Metadata = {
  title: "Daily rashiphal: Vedic Moon sign horoscope",
  description:
    "Today's rashiphal for all twelve Moon signs, with career, finance, relationships and health, " +
    "read by Chandra gochara from where the planets actually are.",
};

export default function RashiphalPage() {
  return <HoroscopeOverviewPage system="vedic" />;
}
