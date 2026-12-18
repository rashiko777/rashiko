"use client";

import { useEffect, useRef, useState } from "react";

import { DayArc } from "@/components/day-arc";

import { PlaceSearch } from "@/components/place-search";
import { api, isApiError, type Place } from "@/lib/api/client";
import type { components } from "@/lib/api/schema";
import { DEFAULT_PLACE, setHere, useHere } from "@/lib/here";
import { placeName, useMyChart } from "@/lib/me";

type Panchang = components["schemas"]["DailyPanchang"];
type Limb = components["schemas"]["Limb"];

function Limbs({ items }: { items: Limb[] }) {
  return (
    <ul className="space-y-1">
      {items.map((l, i) => (
        <li key={`${l.name}-${i}`}>
          <span className="font-semibold text-ink">{l.name}</span>{" "}
          <span className="text-slate">until {l.until}</span>
        </li>
      ))}
    </ul>
  );
}

export type PanchangFocus = "tithi" | "nakshatra" | "rahu-kaal" | "sunrise-sunset";

const span = (a: string, b: string) => {
  const m = (t: string) => Number(t.slice(0, 2)) * 60 + Number(t.slice(3, 5));
  const d = (m(b) - m(a) + 1440) % 1440;
  return `${Math.floor(d / 60)} h ${d % 60} min`;
};

/** One part of the day, large, above the full panchang (the Tithi, Nakshatra, Rahu Kaal and
 * Sunrise pages). */
function Focus({ day, focus }: { day: Panchang; focus: PanchangFocus }) {
  const big = "font-display text-[2rem] leading-tight font-bold text-primary-text sm:text-[2.4rem]";
  const rows: [string, string, string?][] =
    focus === "tithi"
      ? day.tithi.map((l, i) => [i === 0 ? "Tithi at sunrise" : "Then", l.name, `until ${l.until}`])
      : focus === "nakshatra"
        ? day.nakshatra.map((l, i) => [i === 0 ? "Nakshatra at sunrise" : "Then", l.name, `until ${l.until}`])
        : focus === "rahu-kaal"
          ? [
              ["Rahu Kaal", `${day.rahu_kaal.start} to ${day.rahu_kaal.end}`, `${day.vara}: the time to avoid starting new things`],
              ["Yamaganda", `${day.yamaganda.start} to ${day.yamaganda.end}`],
              ["Gulika Kaal", `${day.gulika.start} to ${day.gulika.end}`],
            ]
          : [
              ["Sunrise", day.sunrise],
              ["Sunset", day.sunset],
              ["Length of the day", span(day.sunrise, day.sunset), "from sunrise to sunset"],
            ];
  return (
    <dl className="on-dark night-sky mt-6 grid gap-6 rounded-2xl p-6 text-ivory sm:grid-cols-3">
      {rows.map(([term, value, note], i) => (
        <div key={`${term}-${i}`} className="border-l border-gold/40 pl-4">
          <dt className="text-[13px] text-ivory/60">{term}</dt>
          <dd className={i === 0 ? big : "font-display text-2xl font-bold text-ivory"}>{value}</dd>
          {note && <dd className="text-[14px] text-ivory/70">{note}</dd>}
        </div>
      ))}
    </dl>
  );
}

/** The day's panchang: for the visitor's town (Ujjain until they choose); any city and date on
 * request. With ``focus``, one part of it first, large. */
export function PanchangView({ initial, focus }: { initial: Panchang | null; focus?: PanchangFocus }) {
  const me = useMyChart();
  const here = useHere();
  const loadedHere = useRef(false);
  const [day, setDay] = useState<Panchang | null>(initial);
  const [place, setPlace] = useState<Place | null>(null);
  const [date, setDate] = useState(initial?.date ?? "");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function show(event: React.FormEvent) {
    event.preventDefault();
    if (!place) {
      setError("Choose a city from the list.");
      return;
    }
    await load(place);
  }

  async function load(city: Place) {
    setBusy(true);
    setError("");
    const { data, error: failure } = await api.GET("/api/panchang", {
      params: { query: { geonames_id: city.geonames_id, ...(date ? { date } : {}) } },
    });
    setBusy(false);
    if (data) setDay(data);
    else setError(isApiError(failure) ? failure.error.message : "The panchang could not be calculated just now. Please try again.");
  }

  // The visitor's own town, once known (the page itself is drawn for Ujjain).
  useEffect(() => {
    if (!here || loadedHere.current || here.place.geonames_id === DEFAULT_PLACE.geonames_id) return;
    loadedHere.current = true;
    void Promise.resolve().then(() => {
      setPlace(here.place);
      void load(here.place);
    });
    // eslint-disable-next-line react-hooks/exhaustive-deps -- once, when the town is first known
  }, [here]);

  const timings: [string, string, string][] = day
    ? [
        ["Rahu Kaal", `${day.rahu_kaal.start} to ${day.rahu_kaal.end}`, "Traditionally avoided for starting new things."],
        ["Yamaganda", `${day.yamaganda.start} to ${day.yamaganda.end}`, "Also avoided for new beginnings."],
        ["Gulika Kaal", `${day.gulika.start} to ${day.gulika.end}`, "What starts now tends to repeat."],
        ["Abhijit muhurta", `${day.abhijit.start} to ${day.abhijit.end}`, "The midday window, good for most work."],
      ]
    : [];

  return (
    <div>
      <form onSubmit={show} className="grid items-end gap-4 rounded-xl border border-gold-soft bg-surface/70 p-5 sm:grid-cols-[1fr_12rem_auto]">
        <div>
          <label htmlFor="panchang-place" className="label">City</label>
          <PlaceSearch id="panchang-place" value={place} onChange={setPlace} />
        </div>
        <div>
          <label htmlFor="panchang-date" className="label">Date</label>
          <input id="panchang-date" type="date" className="field" min="1900-01-01" max="2100-12-31"
            value={date} onChange={(e) => setDate(e.target.value)} />
        </div>
        <button type="submit" disabled={busy}
          className="rounded-[10px] bg-gold px-6 py-3 font-semibold text-void hover:bg-[#ffb627] disabled:opacity-60">
          {busy ? "Calculating" : "Show panchang"}
        </button>
      </form>
      {place && day?.place === place.label && here?.place.geonames_id !== place.geonames_id && (
        <button type="button" onClick={() => setHere({ place, from: "chosen" })}
          className="mt-3 mr-6 font-semibold text-turmeric-deep underline underline-offset-4 hover:text-ink">
          Make {placeName(place)} my town on this site
        </button>
      )}
      {me && day?.place !== me.place.label && (
        <button type="button" disabled={busy} onClick={() => { setPlace(me.place); void load(me.place); }}
          className="mt-3 font-semibold text-turmeric-deep underline underline-offset-4 hover:text-ink disabled:opacity-60">
          Show it for {placeName(me.place)}, from my chart
        </button>
      )}
      {error && <p role="alert" className="mt-3 text-kumkum">{error}</p>}

      {day ? (
        <section aria-live="polite" className="mt-10">
          <h2 className="font-display text-3xl font-bold">{day.date_label}</h2>
          <p className="mt-1 text-slate">{day.place}. Times are local ({day.timezone}).</p>
          {focus && <Focus day={day} focus={focus} />}

          <div className="mt-8 rounded-xl border border-gold-soft bg-surface/70 px-4 pt-6 pb-4 sm:px-10">
            <DayArc day={day} today={day.date === initial?.date} />
          </div>

          <div className="mt-6 grid gap-6 lg:grid-cols-[1.3fr_1fr]">
            <dl className="grid gap-x-8 gap-y-5 rounded-xl border border-gold-soft bg-surface/70 p-6 sm:grid-cols-2">
              {([
                ["Vara (weekday)", <span key="v" className="font-semibold text-ink">{day.vara}</span>],
                ["Sunrise and sunset", <span key="s" className="font-semibold text-ink">{day.sunrise} and {day.sunset}</span>],
                ["Tithi", <Limbs key="t" items={day.tithi} />],
                ["Nakshatra", <Limbs key="n" items={day.nakshatra} />],
                ["Yoga", <Limbs key="y" items={day.yoga} />],
                ["Karana", <Limbs key="k" items={day.karana} />],
                ["Moon sign", <Limbs key="m" items={day.moon_sign} />],
                ["Sun sign", <span key="sun" className="font-semibold text-ink">{day.sun_sign}</span>],
              ] as const).map(([term, value]) => (
                <div key={term}>
                  <dt className="text-sm text-slate">{term}</dt>
                  <dd className="mt-1">{value}</dd>
                </div>
              ))}
            </dl>
            <div className="on-dark rounded-xl bg-surface p-6 text-ivory">
              <h3 className="font-display text-2xl font-bold text-ivory">Timings</h3>
              <dl className="mt-4 space-y-4">
                {timings.map(([name, when, note]) => (
                  <div key={name} className="border-l border-gold/40 pl-4">
                    <dt className="text-sm text-ivory/70">{name}</dt>
                    <dd className="font-display text-2xl font-bold text-primary-text">{when}</dd>
                    <dd className="text-sm text-ivory/60">{note}</dd>
                  </div>
                ))}
              </dl>
            </div>
          </div>
        </section>
      ) : (
        !error && <p className="mt-8 text-slate">Choose a city to see its panchang.</p>
      )}
    </div>
  );
}
