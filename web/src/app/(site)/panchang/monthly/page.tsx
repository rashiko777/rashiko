import type { Metadata } from "next";

import { MonthView } from "@/components/month-view";
import { ToolPage } from "@/components/tool-page";

export const metadata: Metadata = {
  title: "Monthly panchang: tithi, nakshatra, sunrise and festivals for every day",
  description:
    "The panchang for every day of the month in your city: tithi and nakshatra at sunrise with their end times, yoga, sunrise and sunset, Ekadashi, Purnima, Amavasya, Sankranti and festivals.",
  alternates: { canonical: "/panchang/monthly" },
};

export default function Page() {
  return (
    <ToolPage
      path="/panchang/monthly"
      title="Monthly panchang"
      lead={
        <p>
          Every day of the month for your town (Ujjain until you choose): the tithi and nakshatra at sunrise and when
          each ends, the yoga, sunrise and sunset, and the day&rsquo;s fasts and festivals. Step to any month from 1901
          to 2099.
        </p>
      }
    >
      <MonthView layout="table" />
      <p className="mt-12 max-w-3xl text-sm leading-relaxed text-slate">
        Calculated with the Swiss Ephemeris and the Lahiri ayanamsa; a day runs from sunrise to the next sunrise. Month
        names are purnimanta (full moon to full moon), as in North India. Ekadashi follows the Smarta rule of printed
        panchangs: when it covers two sunrises it is kept on the second; Vaishnava (ISKCON) Ekadashi can fall a day
        later. Published panchangs can differ by a minute or two.
      </p>
    </ToolPage>
  );
}
