"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

import { DayArc } from "@/components/day-arc";
import { HerePicker, useHerePlace } from "@/components/here-picker";
import { MoonGlobe } from "@/components/moon-globe";
import { api } from "@/lib/api/client";
import type { components } from "@/lib/api/schema";

type Panchang = components["schemas"]["DailyPanchang"];

/** Today's panchang for the visitor's town (Ujjain until they choose), drawn as the day. */
export function LocalDay({ initial, initialId, sun, moon }: { initial: Panchang | null; initialId: number; sun?: number; moon?: number }) {
  const here = useHerePlace();
  const [loaded, setLoaded] = useState<{ id: number; day: Panchang } | null>(null);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    if (here.geonames_id === initialId) return;
    let stop = false;
    void api.GET("/api/panchang", { params: { query: { geonames_id: here.geonames_id } } }).then(({ data }) => {
      if (stop) return;
      if (data) setLoaded({ id: here.geonames_id, day: data });
      setFailed(!data);
    });
    return () => {
      stop = true;
    };
  }, [here.geonames_id, initialId]);

  const day = here.geonames_id === initialId ? initial : loaded?.id === here.geonames_id ? loaded.day : null;
  const rows: [string, string][] = day
    ? [
        ["Nakshatra", `${day.nakshatra[0].name}, until ${day.nakshatra[0].until}`],
        ["Yoga", `${day.yoga[0].name}, until ${day.yoga[0].until}`],
        ["Rahu Kaal", `${day.rahu_kaal.start} to ${day.rahu_kaal.end}`],
        ["Abhijit muhurta", `${day.abhijit.start} to ${day.abhijit.end}`],
      ]
    : [];

  return (
    <div>
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h3 className="flex flex-wrap items-center gap-3 font-display text-[1.9rem] font-bold">
          The day over <HerePicker />
        </h3>
        <Link href="/panchang" className="font-semibold text-turmeric-deep hover:text-ink">The full panchang</Link>
      </div>
      {day ? (
        <div className="mt-6 grid items-center gap-8 lg:grid-cols-[1.35fr_auto_1fr]">
          <DayArc day={day} />
          {sun !== undefined && moon !== undefined && <MoonGlobe sun={sun} moon={moon} tithi={day.tithi[0].name} />}
          <dl className="space-y-3">
            {rows.map(([term, value]) => (
              <div key={term} className="grid grid-cols-1 gap-0.5 border-b border-rule pb-2 min-[420px]:grid-cols-[auto_1fr] min-[420px]:gap-x-4">
                <dt className="text-sm text-slate">{term}</dt>
                <dd className="font-semibold text-ink min-[420px]:text-right">{value}</dd>
              </div>
            ))}
          </dl>
        </div>
      ) : (
        <p className="mt-6 text-slate" aria-live="polite">
          {failed ? "The panchang for this town is unavailable at the moment. Please try again shortly." : "Working out the day"}
        </p>
      )}
    </div>
  );
}
