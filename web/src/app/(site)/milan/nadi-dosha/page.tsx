import type { Metadata } from "next";

import { MilanForm } from "@/components/milan-form";
import { NadiGroups } from "@/components/milan-reference";
import { ToolPage } from "@/components/tool-page";

export const metadata: Metadata = {
  title: "Nadi dosha check for marriage, free",
  description: "Check Nadi dosha between two birth charts: each one's nadi, whether the dosha is present, and the classical exceptions in which it does not apply.",
  alternates: { canonical: "/milan/nadi-dosha" },
};

export default function Page() {
  return (
    <ToolPage
      path="/milan/nadi-dosha"
      title="Nadi dosha"
      lead={<p>Every nakshatra belongs to one of three nadis: Adi, Madhya or Antya. Nadi is the koota with the most weight, 8 of the 36 points, and it gives 8 when the boy&rsquo;s and girl&rsquo;s birth nakshatras are in different nadis and 0 when they share one. A shared nadi is Nadi dosha; classical texts set it aside in some situations, which the check below lists when they apply.</p>}
    >
      <MilanForm focus="nadi" />
      <section className="mt-16 grid gap-4">
        <h2 className="font-display text-[1.9rem] leading-tight font-bold">The nakshatras of each nadi</h2>
        <NadiGroups />
      </section>
    </ToolPage>
  );
}
