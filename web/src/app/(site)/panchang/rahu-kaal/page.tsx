import type { Metadata } from "next";

import { PanchangFocusPage } from "@/components/panchang-focus-page";
import { ToolPage } from "@/components/tool-page";
import reference from "@/lib/reference.json";

export const metadata: Metadata = {
  title: "Rahu Kaal today, with Yamaganda and Gulika",
  description: "Today's Rahu Kaal for your city, with Yamaganda and Gulika Kaal, and how each is worked out from sunrise, sunset and the weekday.",
  alternates: { canonical: "/panchang/rahu-kaal" },
};

/** The clock time of an eighth on a day from 6:00 to 18:00, as an illustration. */
const sample = (eighth: number) => {
  const at = (m: number) => `${String(Math.floor(m / 60)).padStart(2, "0")}:${String(m % 60).padStart(2, "0")}`;
  const start = 360 + (eighth - 1) * 90;
  return `${at(start)} to ${at(start + 90)}`;
};

export default function Page() {
  return (
    <ToolPage
      path="/panchang/rahu-kaal"
      title="Rahu Kaal"
      lead={<p>Rahu Kaal (Rahu Kalam) is one eighth of the daytime, about an hour and a half, which tradition avoids for starting anything new: a journey, a purchase, a business or a ceremony. Work already under way carries on as usual. Which eighth it is depends on the weekday, and its clock time on your town&rsquo;s sunrise and sunset, so it changes every day and from city to city.</p>}
    >
      <PanchangFocusPage focus="rahu-kaal" />
      <section className="mt-16 grid gap-4">
        <h2 className="font-display text-[1.9rem] leading-tight font-bold">Which part of the day, by weekday</h2>
        <p className="max-w-3xl leading-relaxed text-slate">
          The time from sunrise to sunset is split into eight equal parts. The times in brackets are for a day from 6:00 to
          18:00; the real times move with the seasons.
        </p>
        <div className="overflow-x-auto rounded-xl border border-border bg-card">
          <table className="w-full min-w-[34rem] text-left text-[14px]">
            <thead className="border-b border-border text-[13px] text-slate">
              <tr>
                {["Weekday", "Rahu Kaal", "Yamaganda", "Gulika"].map((h) => (
                  <th key={h} scope="col" className="px-3 py-2.5 font-medium">{h}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {reference.daytime_eighths.map((d) => (
                <tr key={d.weekday} className="border-b border-border/60 last:border-0">
                  <th scope="row" className="px-3 py-2 font-semibold">{d.weekday}</th>
                  {[d.rahu_kaal, d.yamaganda, d.gulika].map((n, i) => (
                    <td key={i} className="px-3 py-2">part {n} <span className="text-slate">({sample(n)})</span></td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </ToolPage>
  );
}
