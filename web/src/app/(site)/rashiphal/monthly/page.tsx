import { PeriodOverviewPage, periodMetadata } from "@/components/period-pages";

export const metadata = periodMetadata("monthly");

export default function Page() {
  return <PeriodOverviewPage kind="monthly" />;
}
