import type { Metadata } from "next";

import { MuhuratView } from "@/components/muhurat-view";
import { ToolPage } from "@/components/tool-page";

export const metadata: Metadata = {
  title: "Today's Choghadiya, day and night",
  description: "Today's Choghadiya for your city: the eight parts of the day and of the night, Amrit, Shubh, Labh, Char and the ones to avoid, with their times.",
  alternates: { canonical: "/panchang/choghadiya" },
};

const KINDS = [
  ["Amrit", "Excellent, for any good work"],
  ["Shubh", "Good, for ceremonies and auspicious work"],
  ["Labh", "Good, for business and gain"],
  ["Char", "Good for travel and for work that moves"],
  ["Udveg", "Restless: avoided for new beginnings"],
  ["Kaal", "Avoided for new beginnings"],
  ["Rog", "Avoided for new beginnings"],
] as const;

export default function Page() {
  return (
    <ToolPage
      path="/panchang/choghadiya"
      title="Choghadiya"
      lead={<p>Choghadiya divides the daytime, from sunrise to sunset, into eight equal parts, and the night, from sunset to the next sunrise, into eight more. Each part is one of seven kinds, in an order that starts from the weekday. It is the quick way, much used in Gujarat and Rajasthan, to pick a good time to start a journey, a purchase or a piece of work.</p>}
    >
      <MuhuratView />
      <section className="mt-16 grid gap-4">
        <h2 className="font-display text-[1.9rem] leading-tight font-bold">The seven kinds</h2>
        <dl className="grid gap-x-8 gap-y-3 sm:grid-cols-2">
          {KINDS.map(([name, note]) => (
            <div key={name} className="border-b border-border pb-3">
              <dt className="font-semibold">{name}</dt>
              <dd className="text-slate">{note}</dd>
            </div>
          ))}
        </dl>
      </section>
    </ToolPage>
  );
}
