import type { Metadata } from "next";

import { signParams } from "@/components/horoscope-pages";
import { PeriodSignPage, periodSignMetadata } from "@/components/period-pages";

type Props = { params: Promise<{ sign: string }> };

export const generateStaticParams = signParams;

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  return periodSignMetadata("monthly", (await params).sign);
}

export default function Page({ params }: Props) {
  return <PeriodSignPage kind="monthly" slug={params.then((p) => p.sign)} />;
}
