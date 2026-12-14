import type { Metadata } from "next";

import { REPORT_IDS, ReportPage, reportMetadata } from "@/components/report-pages";

type Props = { params: Promise<{ id: string }> };

export const generateStaticParams = () => REPORT_IDS.map((id) => ({ id }));

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  return reportMetadata((await params).id);
}

export default function Page({ params }: Props) {
  return <ReportPage id={params.then((p) => p.id)} />;
}
