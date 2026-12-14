import type { Metadata } from "next";

import { MonthView } from "@/components/month-view";
import { ToolPage } from "@/components/tool-page";

export const metadata: Metadata = {
  title: "Hindu calendar: this month's tithis, Samvat and festivals",
  description:
    "The Hindu calendar month by month for your city: each day's tithi and nakshatra, the lunar month (purnimanta and amanta), Vikram and Shaka Samvat, Ekadashi, Purnima, Amavasya and festivals.",
  alternates: { canonical: "/panchang/hindu-calendar" },
};

export default function Page() {
  return (
    <ToolPage
      path="/panchang/hindu-calendar"
      title="Hindu calendar"
      lead={
        <p>
          The month as a calendar, with each day&rsquo;s tithi, the lunar months it spans and the Samvat year. A gold dot
          marks Purnima (full moon) and a ring Amavasya (new moon).
        </p>
      }
    >
      <MonthView layout="calendar" />
      <section className="mt-16 grid max-w-3xl gap-3 text-[16px] leading-relaxed">
        <h2 className="font-display text-[1.9rem] leading-tight font-bold">How the Hindu calendar counts</h2>
        <p>
          A lunar month is the time between two new moons, about 29½ days, and is named by the sign the Sun is in when it
          begins: Chaitra, Vaishakha, Jyeshtha, Ashadha, Shravana, Bhadrapada, Ashwin, Kartika, Margashirsha, Pausha,
          Magha and Phalguna. Twelve of them fall about 11 days short of the solar year, so every two or three years a
          month in which the Sun changes sign not at all is counted twice, as an extra (adhika) month.
        </p>
        <p>
          North India counts each month from full moon to full moon (purnimanta); South and West India from new moon to
          new moon (amanta). The bright half (Shukla paksha) has the same name in both; the dark half (Krishna paksha)
          belongs to the next month in the purnimanta count. The month names on this page are purnimanta; the monthly
          panchang gives both.
        </p>
        <p>
          The year begins on Chaitra Shukla Pratipada (Ugadi and Gudi Padwa): Vikram Samvat is the year plus 57 from then,
          Shaka Samvat the year minus 78. In Gujarat the Vikram year begins in Kartika instead, after Diwali.
        </p>
      </section>
    </ToolPage>
  );
}
