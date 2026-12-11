import type { Metadata } from "next";

import { HoroscopeSignPage, signMetadata, signParams } from "@/components/horoscope-pages";

type Props = { params: Promise<{ sign: string }> };

export const generateStaticParams = signParams;

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  return signMetadata("western", (await params).sign);
}

export default function SignPage({ params }: Props) {
  return <HoroscopeSignPage system="western" slug={params.then((p) => p.sign)} />;
}
