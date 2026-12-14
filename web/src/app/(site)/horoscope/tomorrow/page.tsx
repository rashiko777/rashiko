import { HoroscopeOverviewPage, overviewMetadata } from "@/components/horoscope-pages";

export const metadata = overviewMetadata("western", "tomorrow");

export default function TomorrowHoroscopePage() {
  return <HoroscopeOverviewPage system="western" when="tomorrow" />;
}
