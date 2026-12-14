import { PeriodOverviewPage, periodMetadata } from "@/components/period-pages";

export const metadata = periodMetadata("weekly");

export default function Page() {
  return <PeriodOverviewPage kind="weekly" />;
}
