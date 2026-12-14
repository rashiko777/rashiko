import type { Metadata } from "next";

import { PanchangFocusPage } from "@/components/panchang-focus-page";
import { ToolPage } from "@/components/tool-page";
import reference from "@/lib/reference.json";

export const metadata: Metadata = {
  title: "Today's tithi: the lunar day, with its end time",
  description: "Today's tithi for your city with the time it ends, and all 30 tithis of the lunar month: Shukla and Krishna paksha, Ekadashi, Purnima and Amavasya.",
  alternates: { canonical: "/panchang/tithi" },
};

const GROUP: Record<string, string> = {
  Nanda: "joy",
  Bhadra: "well-being",
  Jaya: "victory",
  Rikta: "empty: avoided for beginnings",
  Purna: "fullness",
};

export default function Page() {
  return (
    <ToolPage
      path="/panchang/tithi"
      title="Tithi"
      lead={<p>A tithi is a lunar day: the time the Moon takes to move 12° further from the Sun. Thirty tithis make a lunar month, fifteen in the bright half (Shukla paksha, ending at Purnima, the full moon) and fifteen in the dark half (Krishna paksha, ending at Amavasya, the new moon). The tithi current at sunrise names the day, and most festivals and fasts are fixed by it.</p>}
    >
      <PanchangFocusPage focus="tithi" />
      <section className="mt-16 grid gap-4">
        <h2 className="font-display text-[1.9rem] leading-tight font-bold">The thirty tithis</h2>
        <p className="max-w-3xl leading-relaxed text-slate">
          A tithi can last from about 20 to 27 hours, because the Moon&rsquo;s speed varies, so a tithi can be skipped
          (kshaya) or span two sunrises (vriddhi). The muhurta texts group the tithis in fives: Nanda, Bhadra, Jaya, Rikta
          and Purna, in turn.
        </p>
        <div className="overflow-x-auto rounded-xl border border-border bg-card">
          <table className="w-full min-w-[30rem] text-left text-[14px]">
            <thead className="border-b border-border text-[13px] text-slate">
              <tr>
                <th scope="col" className="px-3 py-2.5 font-medium">#</th>
                <th scope="col" className="px-3 py-2.5 font-medium">Tithi</th>
                <th scope="col" className="px-3 py-2.5 font-medium">Paksha</th>
                <th scope="col" className="px-3 py-2.5 font-medium">Group</th>
              </tr>
            </thead>
            <tbody>
              {reference.tithis.map((t) => (
                <tr key={t.number} className="border-b border-border/60 last:border-0">
                  <td className="px-3 py-2 tabular-nums text-slate">{t.number}</td>
                  <th scope="row" className="px-3 py-2 font-semibold">{t.name}</th>
                  <td className="px-3 py-2">{t.paksha}</td>
                  <td className="px-3 py-2">{t.group} <span className="text-slate">({GROUP[t.group]})</span></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </ToolPage>
  );
}
