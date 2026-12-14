import { HoroscopeOverviewPage, overviewMetadata } from "@/components/horoscope-pages";

export const metadata = overviewMetadata("vedic", "tomorrow");

export default function TomorrowRashiphalPage() {
  return <HoroscopeOverviewPage system="vedic" when="tomorrow" />;
}
