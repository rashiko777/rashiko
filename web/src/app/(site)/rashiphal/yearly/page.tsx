import { PeriodOverviewPage, periodMetadata } from "@/components/period-pages";

export const metadata = periodMetadata("yearly");

export default function Page() {
  return <PeriodOverviewPage kind="yearly" />;
}
