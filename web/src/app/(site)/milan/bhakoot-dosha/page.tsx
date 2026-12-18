import type { Metadata } from "next";

import { MilanForm } from "@/components/milan-form";
import { ToolPage } from "@/components/tool-page";

export const metadata: Metadata = {
  title: "Bhakoot dosha check for marriage, free",
  description: "Check Bhakoot dosha between two birth charts: how far apart the two Moon signs are, whether the dosha is present, and the classical exceptions.",
  alternates: { canonical: "/milan/bhakoot-dosha" },
};

export default function Page() {
  return (
    <ToolPage
      path="/milan/bhakoot-dosha"
      title="Bhakoot dosha"
      lead={
        <>
          <p>Bhakoot (also written Bhakut, or Rashi koota) compares the two Moon signs by how many signs apart they are. It is worth 7 points. When the signs are 2 and 12, 5 and 9, or 6 and 8 signs apart, Bhakoot gives 0: that is Bhakoot dosha. Any other distance (the same sign, 3 and 11, 4 and 10, or 7 and 7) gives the full 7.</p>
          <p className="mt-3">Muhurta Chintamani sets the dosha aside when the two Moon signs have the same lord, or when their lords are friends, as long as there is no Nadi dosha as well; the check below lists the exceptions that apply.</p>
        </>
      }
    >
      <MilanForm focus="bhakoot" />
    </ToolPage>
  );
}
