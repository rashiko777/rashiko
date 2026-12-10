import type { Metadata } from "next";

import { HoroscopeOverviewPage } from "@/components/horoscope-pages";

export const metadata: Metadata = {
  title: "Daily horoscope: Western Sun sign",
  description:
    "Today's Western horoscope for all twelve Sun signs, with career, finance, relationships and " +
    "health, from the tropical zodiac, solar houses and the day's aspects.",
};

export default function HoroscopePage() {
  return <HoroscopeOverviewPage system="western" />;
}
