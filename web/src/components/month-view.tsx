"use client";

import { useEffect, useState, useSyncExternalStore } from "react";

import { useHerePlace } from "@/components/here-picker";
import { PlaceSearch } from "@/components/place-search";
import { api, isApiError, type Place } from "@/lib/api/client";
import type { components } from "@/lib/api/schema";
import { cn } from "@/lib/utils";

type MonthCalendar = components["schemas"]["MonthCalendar"];
type CalendarDay = MonthCalendar["days"][number];

const noChange = () => () => {};
/** Today in the browser ("YYYY-MM-DD"); empty while the page is drawn on the server. */
function useToday(): string {
  return useSyncExternalStore(noChange, () => new Date().toLocaleDateString("en-CA"), () => "");
}

const WEEK = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];

/** "Krishna Dashami" → "K10"; Purnima and Amavasya as "Full" and "New" (narrow phone cells). */
function shortTithi(day: CalendarDay): string {
  if (day.tithi_number === 15) return "Full";
  if (day.tithi_number === 30) return "New";
  return `${day.tithi_number < 15 ? "S" : "K"}${((day.tithi_number - 1) % 15) + 1}`;
}

function Marks({ day, className }: { day: CalendarDay; className?: string }) {
  const items = [...day.festivals, ...day.marks];
  if (items.length === 0) return null;
  return (
    <ul className={cn("grid gap-0.5", className)}>
      {day.festivals.map((f) => (
        <li key={f} className="font-semibold text-primary-text">{f}</li>
      ))}
      {day.marks.map((m) => (
        <li key={m} className="text-muted-foreground">{m}</li>
      ))}
    </ul>
  );
}

function Table({ data, today }: { data: MonthCalendar; today: string }) {
  return (
    <div className="overflow-x-auto rounded-xl border border-border">
      <table className="w-full min-w-[44rem] border-collapse text-left text-[14px]">
        <thead className="bg-muted/60 text-[13px] text-muted-foreground">
          <tr>
            <th scope="col" className="px-3 py-2 font-semibold">Date</th>
            <th scope="col" className="px-3 py-2 font-semibold">Tithi at sunrise</th>
            <th scope="col" className="px-3 py-2 font-semibold">Nakshatra</th>
            <th scope="col" className="px-3 py-2 font-semibold">Yoga</th>
            <th scope="col" className="px-3 py-2 font-semibold">Sunrise, sunset</th>
            <th scope="col" className="px-3 py-2 font-semibold">Festivals and observances</th>
          </tr>
        </thead>
        <tbody>
          {data.days.map((d) => (
            <tr key={d.date} className={cn("border-t border-border align-top", d.date === today && "bg-primary/10")}>
              <th scope="row" className="px-3 py-2 font-semibold whitespace-nowrap">
                {d.weekday} {Number(d.date.slice(8))}
                <span className="block text-[12px] font-normal text-muted-foreground">
                  {d.month}
                  {d.month_amanta !== d.month && <span className="block">amanta {d.month_amanta}</span>}
                </span>
              </th>
              <td className="px-3 py-2">
                {d.tithi}
                <span className="block text-[12px] text-muted-foreground">until {d.tithi_until}</span>
              </td>
              <td className="px-3 py-2">
                {d.nakshatra}
                <span className="block text-[12px] text-muted-foreground">until {d.nakshatra_until}</span>
              </td>
              <td className="px-3 py-2">{d.yoga}</td>
              <td className="px-3 py-2 tabular-nums whitespace-nowrap">{d.sunrise}, {d.sunset}</td>
              <td className="px-3 py-2"><Marks day={d} className="text-[13px]" /></td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function Grid({ data, today }: { data: MonthCalendar; today: string }) {
  const first = new Date(`${data.days[0].date}T12:00:00`).getDay();
  const lead = (first + 6) % 7;
  return (
    <div>
      <ol className="grid grid-cols-7 gap-1 sm:gap-2" aria-label={`${data.label}, day by day`}>
        {WEEK.map((w) => (
          <li key={w} aria-hidden className="pb-1 text-center text-[12px] text-muted-foreground">{w}</li>
        ))}
        {Array.from({ length: lead }, (_, i) => <li key={`lead-${i}`} aria-hidden />)}
        {data.days.map((d) => {
          const special = d.festivals.length > 0 || d.marks.some((m) => m !== "Amavasya" && !m.startsWith("Sankranti"));
          return (
            <li
              key={d.date}
              className={cn(
                "flex min-h-[4.5rem] flex-col gap-0.5 rounded-lg border p-1.5 sm:min-h-[7.5rem] sm:p-2",
                d.date === today ? "border-primary ring-1 ring-primary" : "border-border",
                special ? "bg-primary/8" : "bg-card",
              )}
            >
              <span className="flex items-baseline justify-between gap-1">
                <span className="text-[15px] font-bold sm:text-[17px]">{Number(d.date.slice(8))}</span>
                {/* from the marks: a Purnima can fall between two sunrises, in a Chaturdashi day */}
                {d.marks.includes("Purnima") && <span aria-hidden className="h-2.5 w-2.5 rounded-full bg-gold" />}
                {d.marks.includes("Amavasya") && <span aria-hidden className="h-2.5 w-2.5 rounded-full border border-foreground/60" />}
              </span>
              <span className="text-[11px] leading-tight text-muted-foreground sm:hidden">{shortTithi(d)}</span>
              <span className="hidden text-[12px] leading-tight sm:block">{d.tithi}</span>
              <span className="hidden text-[11px] leading-tight text-muted-foreground sm:block">{d.nakshatra}</span>
              <Marks day={d} className="mt-auto hidden text-[11px] leading-tight sm:grid" />
              {special && <span className="mt-auto h-1.5 w-1.5 self-center rounded-full bg-primary sm:hidden" aria-hidden />}
              <span className="sr-only">{[d.tithi, d.nakshatra, ...d.festivals, ...d.marks].join(", ")}</span>
            </li>
          );
        })}
      </ol>
      {/* On a phone the cells are narrow: the month's festivals and observances listed below. */}
      <ul className="mt-6 grid gap-2 text-[14px] sm:hidden">
        {data.days
          .filter((d) => d.festivals.length > 0 || d.marks.length > 0)
          .map((d) => (
            <li key={d.date} className="grid grid-cols-[4.5rem_1fr] gap-2 border-b border-border pb-2">
              <span className="font-semibold">{d.weekday} {Number(d.date.slice(8))}</span>
              <Marks day={d} />
            </li>
          ))}
      </ul>
      <p className="mt-4 text-[13px] text-muted-foreground sm:hidden">
        S and K: the tithi of the bright (Shukla) and dark (Krishna) half at sunrise, counted 1 to 15; Full and New:
        Purnima and Amavasya.
      </p>
    </div>
  );
}

/** A month of the Hindu calendar for the visitor's town (Ujjain until they choose). */
export function MonthView({ layout }: { layout: "table" | "calendar" }) {
  const here = useHerePlace();
  const [place, setPlace] = useState<Place | null>(null);
  const [chosen, setChosen] = useState<{ year: number; month: number } | null>(null);
  const [data, setData] = useState<MonthCalendar | null>(null);
  const [error, setError] = useState("");
  const city = place ?? here;
  const today = useToday();
  const at = chosen ?? (data ? { year: data.year, month: data.month } : null);

  useEffect(() => {
    let active = true;
    void api
      .GET("/api/panchang/month", { params: { query: { geonames_id: city.geonames_id, ...(chosen ?? {}) } } })
      .then(({ data: d, error: failure }) => {
        if (!active) return;
        if (d) {
          setData(d);
          setError("");
        } else setError(isApiError(failure) ? failure.error.message : "The month could not be calculated just now. Please try again.");
      });
    return () => {
      active = false;
    };
  }, [city.geonames_id, chosen]);

  const step = (by: number) => {
    if (!at) return;
    const index = at.year * 12 + at.month - 1 + by;
    setChosen({ year: Math.floor(index / 12), month: (index % 12) + 1 });
  };
  const loading = data && at && (data.year !== at.year || data.month !== at.month);

  return (
    <div className="grid gap-8">
      <form onSubmit={(e) => e.preventDefault()} className="grid max-w-3xl gap-4 sm:grid-cols-[1fr_auto]">
        <div>
          <label htmlFor="month-place" className="label">City</label>
          <PlaceSearch id="month-place" value={city} onChange={(p) => p && setPlace(p)} />
        </div>
        <div>
          <span className="label" id="month-step">Month</span>
          <div role="group" aria-labelledby="month-step" className="flex items-center gap-2">
            <button type="button" className="rounded-md border border-border px-3 py-2.5 hover:border-primary" aria-label="Previous month" onClick={() => step(-1)} disabled={!at || (at.year <= 1901 && at.month <= 1)}>‹</button>
            <span className="w-40 text-center text-[17px] font-semibold">{data?.label ?? ""}</span>
            <button type="button" className="rounded-md border border-border px-3 py-2.5 hover:border-primary" aria-label="Next month" onClick={() => step(1)} disabled={!at || (at.year >= 2099 && at.month >= 12)}>›</button>
          </div>
        </div>
      </form>
      {error && <p role="alert" className="text-kumkum">{error}</p>}
      {data && (
        <div className={cn("grid gap-6", loading && "opacity-60")} aria-busy={loading ? true : undefined}>
          <div className="grid gap-1">
            <p className="font-display text-2xl font-bold">
              {data.label}: {data.lunar_months}
            </p>
            <p className="text-[15px] text-muted-foreground">
              {data.samvat}. For {data.place}.
            </p>
            {data.adhika.length > 0 && (
              <p className="max-w-3xl text-[15px] text-muted-foreground">
                An extra lunar month, {data.adhika.join(" and ")}, keeps the lunar months in step with the seasons; festivals
                are not held in it.
              </p>
            )}
          </div>
          {layout === "table" ? <Table data={data} today={today} /> : <Grid data={data} today={today} />}
        </div>
      )}
    </div>
  );
}
