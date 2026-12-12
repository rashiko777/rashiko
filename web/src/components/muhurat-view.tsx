"use client";

import { CircleCheck, CircleMinus, CircleX } from "lucide-react";
import { useEffect, useState } from "react";

import { useHerePlace } from "@/components/here-picker";
import { PlaceSearch } from "@/components/place-search";
import { api, isApiError, type Place } from "@/lib/api/client";
import type { components } from "@/lib/api/schema";
import { cn } from "@/lib/utils";

type Muhurat = components["schemas"]["Muhurat"];
type Slot = components["schemas"]["Slot"];

const QUALITY = {
  good: { icon: CircleCheck, label: "Good", cls: "text-[#2f8f5b] dark:text-[#5fd29a]" },
  neutral: { icon: CircleMinus, label: "Neutral", cls: "text-muted-foreground" },
  bad: { icon: CircleX, label: "Avoid", cls: "text-kumkum" },
} as const;

/** "00:21 on 13 Dec" → "00:21": the night table already runs to the next sunrise. */
const clock = (t: string) => t.replace(/ on .*/, "");

function Slots({ title, items, hora = false }: { title: string; items: Slot[]; hora?: boolean }) {
  return (
    <div className="rounded-xl border border-border bg-card">
      <h3 className="border-b border-border px-5 py-3 text-[15px] font-semibold">{title}</h3>
      <ul>
        {items.map((s) => {
          const q = QUALITY[s.quality];
          const Icon = q.icon;
          return (
            <li key={`${s.start}-${s.name}`} className="grid grid-cols-[7.5rem_1fr] gap-x-4 border-b border-border/60 px-5 py-2.5 last:border-0">
              <span className="text-[14px] tabular-nums text-muted-foreground">{clock(s.start)}–{clock(s.end)}</span>
              <span>
                <span className="font-semibold">{s.name}</span>
                {!hora && (
                  <span className={cn("ml-2 inline-flex items-center gap-1 text-[13px] font-medium", q.cls)}>
                    <Icon aria-hidden className="size-3.5" /> {q.label}
                  </span>
                )}
                <span className="block text-[13px] text-muted-foreground">{s.suits}</span>
              </span>
            </li>
          );
        })}
      </ul>
    </div>
  );
}

/** The day's Choghadiya, horas and key windows for the visitor's town (or any city and date). */
export function MuhuratView() {
  const here = useHerePlace();
  const [place, setPlace] = useState<Place | null>(null);
  const [date, setDate] = useState("");
  const [day, setDay] = useState<Muhurat | null>(null);
  const [error, setError] = useState("");
  const city = place ?? here;

  useEffect(() => {
    let active = true;
    void api
      .GET("/api/muhurat", { params: { query: { geonames_id: city.geonames_id, ...(date ? { date } : {}) } } })
      .then(({ data, error: failure }) => {
        if (!active) return;
        if (data) {
          setDay(data);
          setError("");
        } else setError(isApiError(failure) ? failure.error.message : "The muhurat could not be calculated just now. Please try again.");
      });
    return () => {
      active = false;
    };
  }, [city.geonames_id, date]);

  const windows: [string, string, string, keyof typeof QUALITY][] = day
    ? [
        ["Brahma muhurta", `${day.brahma_muhurta.start} to ${day.brahma_muhurta.end}`, "Before sunrise: the traditional time for prayer, meditation and study.", "good"],
        ["Abhijit muhurta", `${day.abhijit.start} to ${day.abhijit.end}`, "The midday window, good for most work.", "good"],
        ["Rahu Kaal", `${day.rahu_kaal.start} to ${day.rahu_kaal.end}`, "Traditionally avoided for starting new things.", "bad"],
        ["Yamaganda", `${day.yamaganda.start} to ${day.yamaganda.end}`, "Also avoided for new beginnings.", "bad"],
        ["Gulika Kaal", `${day.gulika.start} to ${day.gulika.end}`, "What starts now tends to repeat.", "bad"],
      ]
    : [];

  return (
    <div className="grid gap-10">
      <form onSubmit={(e) => e.preventDefault()} className="grid max-w-3xl gap-4 sm:grid-cols-[1fr_12rem]">
        <div>
          <label htmlFor="muhurat-place" className="label">City</label>
          <PlaceSearch id="muhurat-place" value={place ?? here} onChange={(p) => p && setPlace(p)} />
        </div>
        <div>
          <label htmlFor="muhurat-date" className="label">Date</label>
          <input id="muhurat-date" type="date" className="field" value={date || day?.date || ""} min="1900-01-01" max="2100-12-31"
            onChange={(e) => setDate(e.target.value)} />
        </div>
      </form>
      {error && <p role="alert" className="text-kumkum">{error}</p>}
      {day && (
        <>
          <div>
            <h2 className="font-display text-[2rem] leading-tight font-bold">{day.date_label}</h2>
            <p className="mt-1 text-[16px] text-muted-foreground">
              {day.place}. Sunrise {day.sunrise}, sunset {day.sunset}. Times are local.
            </p>
          </div>
          <ul className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
            {windows.map(([name, time, note, quality]) => {
              const q = QUALITY[quality];
              const Icon = q.icon;
              return (
                <li key={name} className="rounded-xl border border-border bg-card p-4">
                  <p className={cn("inline-flex items-center gap-1.5 text-[13px] font-semibold", q.cls)}>
                    <Icon aria-hidden className="size-4" /> {q.label}
                  </p>
                  <p className="mt-1 font-semibold">{name}</p>
                  <p className="text-[17px] tabular-nums">{time}</p>
                  <p className="mt-1 text-[13px] text-muted-foreground">{note}</p>
                </li>
              );
            })}
          </ul>
          <section aria-labelledby="choghadiya" className="grid gap-4">
            <div>
              <h2 id="choghadiya" className="font-display text-[1.8rem] font-bold">Choghadiya</h2>
              <p className="mt-1 max-w-3xl text-[15px] text-muted-foreground">
                The day and the night are each divided into eight parts. Amrit, Shubh and Labh are good for beginnings;
                Char suits travel; Udveg, Kaal and Rog are avoided.
              </p>
            </div>
            <div className="grid gap-4 lg:grid-cols-2">
              <Slots title="Day (sunrise to sunset)" items={day.choghadiya.filter((s) => !s.night)} />
              <Slots title="Night (sunset to the next sunrise)" items={day.choghadiya.filter((s) => s.night)} />
            </div>
          </section>
          <section aria-labelledby="hora" className="grid gap-4">
            <div>
              <h2 id="hora" className="font-display text-[1.8rem] font-bold">Hora (planetary hours)</h2>
              <p className="mt-1 max-w-3xl text-[15px] text-muted-foreground">
                Each of the twelve parts of the day and of the night is ruled by a planet, starting with the
                weekday&rsquo;s own. Choose the hora whose planet suits the work.
              </p>
            </div>
            <div className="grid gap-4 lg:grid-cols-2">
              <Slots hora title="Day horas" items={day.horas.filter((s) => !s.night)} />
              <Slots hora title="Night horas" items={day.horas.filter((s) => s.night)} />
            </div>
          </section>
        </>
      )}
    </div>
  );
}
