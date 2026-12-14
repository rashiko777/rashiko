import type { Metadata } from "next";

import { MilanForm } from "@/components/milan-form";
import { KootaTable } from "@/components/milan-reference";
import { ToolPage } from "@/components/tool-page";

export const metadata: Metadata = {
  title: "Ashtakoota milan: the eight kootas of Kundli matching",
  description: "Free Ashtakoota matching of two birth charts: Varna, Vashya, Tara, Yoni, Graha Maitri, Gana, Bhakoot and Nadi, each with its points and working.",
  alternates: { canonical: "/milan/ashtakoota" },
};

export default function Page() {
  return (
    <ToolPage
      path="/milan/ashtakoota"
      title="Ashtakoota milan"
      lead={<p>Ashtakoota means &ldquo;eight kootas&rdquo;: eight comparisons of the Moon in the boy&rsquo;s and the girl&rsquo;s charts, each worth a fixed number of points, 36 in all. It is the matching used across North India, following the Muhurta texts.</p>}
    >
      <section className="mb-12 grid gap-4">
        <h2 className="font-display text-[1.9rem] leading-tight font-bold">The eight kootas</h2>
        <KootaTable />
      </section>
      <MilanForm />
    </ToolPage>
  );
}
