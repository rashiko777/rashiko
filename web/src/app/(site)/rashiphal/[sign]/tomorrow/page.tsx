import type { Metadata } from "next";

import { HoroscopeSignPage, signMetadata, signParams } from "@/components/horoscope-pages";

type Props = { params: Promise<{ sign: string }> };

export const generateStaticParams = signParams;

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  return signMetadata("vedic", (await params).sign, "tomorrow");
}

export default function TomorrowSignPage({ params }: Props) {
  return <HoroscopeSignPage system="vedic" slug={params.then((p) => p.sign)} when="tomorrow" />;
}
