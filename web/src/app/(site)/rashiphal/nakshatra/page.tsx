import type { Metadata } from "next";

import { NakshatraOverviewPage } from "@/components/nakshatra-pages";

export const metadata: Metadata = {
  title: "Nakshatra predictions today for all 27 birth stars",
  description:
    "Today's Tara Bala for each of the 27 nakshatras: whether the day's star is good (Sampat, Kshema, Sadhana, Mitra) or difficult (Vipat, Pratyak, Naidhana) for your birth nakshatra.",
  alternates: { canonical: "/rashiphal/nakshatra" },
};

export default function Page() {
  return <NakshatraOverviewPage />;
}
