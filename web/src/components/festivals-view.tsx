"use client";

import { useEffect, useState, useSyncExternalStore } from "react";

import { useHerePlace } from "@/components/here-picker";
import { PlaceSearch } from "@/components/place-search";
import { api, isApiError, type Place } from "@/lib/api/client";
import type { components } from "@/lib/api/schema";
import { cn } from "@/lib/utils";

type Festivals = components["schemas"]["Festivals"];

const MONTH = new Intl.DateTimeFormat("en-IN", { month: "long" });

const noChange = () => () => {};
/** Today in the browser ("YYYY-MM-DD"); empty while the page is drawn on the server. */
function useToday(): string {
  return useSyncExternalStore(noChange, () => new Date().toLocaleDateString("en-CA"), () => "");
}

/** The year's festivals for the visitor's town (Ujjain until they choose), any city and year. */
export function FestivalsView() {
  const here = useHerePlace();
  const [place, setPlace] = useState<Place | null>(null);
  const [chosenYear, setYear] = useState<number | null>(null);
  const [data, setData] = useState<Festivals | null>(null);
  const [error, setError] = useState("");
  const city = place ?? here;
  const today = useToday();
  const year = chosenYear ?? data?.year ?? null; // this year at the place, as the server reckons it

  useEffect(() => {
    let active = true;
    void api.GET("/api/festivals", { params: { query: { geonames_id: city.geonames_id, ...(chosenYear ? { year: chosenYear } : {}) } } }).then(({ data: d, error: failure }) => {
      if (!active) return;
      if (d) {
        setData(d);
        setError("");
      } else setError(isApiError(failure) ? failure.error.message : "The festivals could not be calculated just now. Please try again.");
    });
    return () => {
      active = false;
    };
  }, [city.geonames_id, chosenYear]);

  const next = today ? data?.festivals.find((f) => f.date >= today) : undefined;
  const months = new Map<string, Festivals["festivals"]>();
  for (const f of data?.festivals ?? []) {
    const m = MONTH.format(new Date(`${f.date}T12:00:00`));
    months.set(m, [...(months.get(m) ?? []), f]);
  }

  return (
    <div className="grid gap-10">
      <form onSubmit={(e) => e.preventDefault()} className="grid max-w-3xl gap-4 sm:grid-cols-[1fr_auto]">
        <div>
          <label htmlFor="festival-place" className="label">City</label>
          <PlaceSearch id="festival-place" value={city} onChange={(p) => p && setPlace(p)} />
        </div>
        <div>
          <span className="label" id="festival-year">Year</span>
          <div role="group" aria-labelledby="festival-year" className="flex items-center gap-2">
            <button type="button" className="rounded-md border border-border px-3 py-2.5 hover:border-primary" aria-label="Previous year" onClick={() => year && setYear(year - 1)} disabled={!year || year <= 1901}>‹</button>
            <span className="w-16 text-center text-[17px] font-semibold tabular-nums">{year ?? ""}</span>
            <button type="button" className="rounded-md border border-border px-3 py-2.5 hover:border-primary" aria-label="Next year" onClick={() => year && setYear(year + 1)} disabled={!year || year >= 2099}>›</button>
          </div>
        </div>
      </form>
      {error && <p role="alert" className="text-kumkum">{error}</p>}
      {data && (
        <>
          {next && year === Number(today.slice(0, 4)) && (
            <div className="on-dark night-sky rounded-2xl p-6 text-ivory">
              <p className="text-[14px] text-ivory/65">Next festival</p>
              <p className="mt-1 font-display text-[2rem] leading-tight font-bold text-ivory">{next.name}</p>
              <p className="mt-1 text-[16px] text-ivory/80">{next.date_label}, {next.tithi}</p>
            </div>
          )}
          {data.adhika.length > 0 && (
            <p className="max-w-3xl text-[15px] text-muted-foreground">
              This year has an extra lunar month, {data.adhika.join(" and ")}, added every two or three years to keep the
              lunar months in step with the seasons. Festivals are not held in it.
            </p>
          )}
          <div className="grid gap-8 md:grid-cols-2">
            {[...months].map(([month, list]) => (
              <section key={month} aria-label={month}>
                <h2 className="font-display text-[1.6rem] font-bold">{month}</h2>
                <ul className="mt-3 grid gap-2">
                  {list.map((f) => (
                    <li key={f.name} className={cn("rounded-xl border bg-card px-4 py-3", f === next ? "border-primary ring-1 ring-primary" : "border-border", today && f.date < today && "opacity-70")}>
                      <div className="flex flex-wrap items-baseline justify-between gap-x-3">
                        <span className="text-[16px] font-semibold">{f.name}</span>
                        <span className="text-[14px] tabular-nums text-muted-foreground">{f.date_label}</span>
                      </div>
                      <p className="text-[13px] text-primary-text">{f.tithi}</p>
                      <p className="mt-0.5 text-[14px] text-muted-foreground">{f.about}</p>
                    </li>
                  ))}
                </ul>
              </section>
            ))}
          </div>
        </>
      )}
    </div>
  );
}
