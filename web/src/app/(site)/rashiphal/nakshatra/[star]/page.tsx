import type { Metadata } from "next";

import { NakshatraStarPage, STAR_SLUGS, starMetadata } from "@/components/nakshatra-pages";

type Props = { params: Promise<{ star: string }> };

export const generateStaticParams = () => STAR_SLUGS.map((star) => ({ star }));

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  return starMetadata((await params).star);
}

export default function Page({ params }: Props) {
  return <NakshatraStarPage slug={params.then((p) => p.star)} />;
}
