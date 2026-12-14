import type { Metadata } from "next";
import Link from "next/link";

import { MilanForm } from "@/components/milan-form";
import { ToolPage } from "@/components/tool-page";

export const metadata: Metadata = {
  title: "Manglik compatibility: Mangal dosha in both charts",
  description: "Check Mangal dosha in the boy's and the girl's charts together, and whether the two balance each other, with the full guna milan.",
  alternates: { canonical: "/milan/manglik" },
};

export default function Page() {
  return (
    <ToolPage
      path="/milan/manglik"
      title="Manglik compatibility"
      lead={
        <>
          <p>Mangal dosha (being Manglik) is Mars in the 1st, 2nd, 4th, 7th, 8th or 12th house of a chart. In marriage matching both charts are always compared: by classical practice, Mangal dosha in both charts balances itself out, so two Manglik charts are matched to each other.</p>
          <p className="mt-3">For one chart on its own, with the working, use the <Link href="/manglik" className="text-ink underline underline-offset-4">Manglik dosha check</Link>.</p>
        </>
      }
    >
      <MilanForm focus="manglik" />
    </ToolPage>
  );
}
