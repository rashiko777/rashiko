import type { Metadata } from "next";

import { MilanForm } from "@/components/milan-form";
import { BandList } from "@/components/milan-reference";
import { ToolPage } from "@/components/tool-page";

export const metadata: Metadata = {
  title: "Guna milan: the 36 guna score, free",
  description: "Free guna milan of two birth charts: the score out of 36, what it means, and the working for every koota, with Nadi, Bhakoot and Mangal dosha.",
  alternates: { canonical: "/milan/guna-milan" },
};

export default function Page() {
  return (
    <ToolPage
      path="/milan/guna-milan"
      title="Guna milan"
      lead={<p>The guna milan score is the total of the eight kootas, out of 36 gunas (points). Tradition looks for at least 18. The score is a starting point: Nadi and Bhakoot dosha, their classical exceptions and Mangal dosha matter as much as the number.</p>}
    >
      <MilanForm />
      <section className="mt-16 grid gap-4">
        <h2 className="font-display text-[1.9rem] leading-tight font-bold">How the score is read</h2>
        <BandList />
      </section>
    </ToolPage>
  );
}
