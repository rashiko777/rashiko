"use client";

import Link from "next/link";
import { useEffect, useRef, useState } from "react";

import { PlaceSearch } from "@/components/place-search";
import { api, isApiError, type Place } from "@/lib/api/client";
import type { components } from "@/lib/api/schema";
import { placeName, useMyChart } from "@/lib/me";

export type InsightKind = "dasha" | "yogas" | "transits" | "divisional-charts" | "manglik" | "chart" | "sade-sati";
export type Subject = components["schemas"]["Subject"];
export type Insight = {
  dasha: components["schemas"]["DashaInsight"];
  yogas: components["schemas"]["YogasInsight"];
  transits: components["schemas"]["TransitsInsight"];
  "divisional-charts": components["schemas"]["VargasInsight"];
  manglik: components["schemas"]["ManglikInsight"];
  chart: components["schemas"]["ChartInsight"];
  "sade-sati": components["schemas"]["SadeSatiInsight"];
};

interface Details {
  birthDate: string;
  birthTime: string;
  place: Place | null;
}

/**
 * Birth details in, one insight out. Details remembered on this device (from the free Janma
 * Kundli) are used straight away; anyone can change them.
 */
const VISIT_KEY = "rashiko.insights.birth";

/** Details entered on one insight page, kept for the rest of the visit (this tab only). */
function visitDetails(): Details | null {
  try {
    const raw = sessionStorage.getItem(VISIT_KEY);
    return raw ? (JSON.parse(raw) as Details) : null;
  } catch {
    return null;
  }
}

export function BirthGate<K extends InsightKind>({
  kind,
  action,
  children,
}: {
  kind: K;
  /** The button, e.g. "Show my dasha periods". */
  action: string;
  children: (insight: Insight[K]) => React.ReactNode;
}) {
  const me = useMyChart();
  const [details, setDetails] = useState<Details>({ birthDate: "", birthTime: "", place: null });
  const [editing, setEditing] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [result, setResult] = useState<Insight[K] | null>(null);
  const started = useRef(false);

  async function load(d: Details) {
    if (!d.birthDate || !d.birthTime || !d.place) {
      setError("Enter the date, time and place of birth.");
      return;
    }
    setBusy(true);
    setError("");
    const { data, error: failure } = await api.POST("/api/insights/{kind}", {
      params: { path: { kind } },
      body: { birth_date: d.birthDate, birth_time: d.birthTime, geonames_id: d.place.geonames_id, chart_style: "north" },
    });
    setBusy(false);
    if (data) {
      try {
        sessionStorage.setItem(VISIT_KEY, JSON.stringify(d));
      } catch {
        // private mode: the details are simply not carried to the next page
      }
      setResult(data as Insight[K]);
      setEditing(false);
      return;
    }
    setError(
      isApiError(failure)
        ? failure.error.code === "ambiguous_local_time"
          ? "That time happened twice on that day (clocks moved back). Use the free Janma Kundli page to choose which."
          : failure.error.message
        : "We could not reach Rashiko. Check your connection and try again.",
    );
  }

  // Details entered earlier in this visit, or remembered on the device: show the insight at once.
  useEffect(() => {
    if (started.current) return;
    const visit = visitDetails();
    if (!visit && !me) return;
    started.current = true;
    const saved = visit ?? { birthDate: me!.birthDate, birthTime: me!.birthTime, place: me!.place };
    void Promise.resolve().then(() => {
      setDetails(saved);
      void load(saved);
    });
    // load is stable enough here: it runs once, for the remembered chart
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [me]);

  const showForm = editing || (!result && !busy && !me) || (!result && !!error);

  return (
    <div className="grid gap-10">
      {result && !editing && (
        <div className="flex flex-wrap items-center gap-x-5 gap-y-2 rounded-xl border border-border bg-card px-5 py-4 text-[15px]">
          <span>
            For <strong>{result.subject.birth}</strong>, {result.subject.place}: Lagna {result.subject.lagna}, Moon in{" "}
            {result.subject.moon_sign}, {result.subject.moon_nakshatra}.
          </span>
          <button type="button" onClick={() => setEditing(true)} className="font-semibold text-primary-text underline underline-offset-4">
            Use other birth details
          </button>
        </div>
      )}

      {showForm && (
        <form
          noValidate
          onSubmit={(e) => {
            e.preventDefault();
            void load(details);
          }}
          className="grid max-w-xl gap-5 rounded-2xl border border-border bg-card p-6"
        >
          <div className="grid gap-5 sm:grid-cols-2">
            <div>
              <label htmlFor="insight-date" className="label">Date of birth</label>
              <input id="insight-date" type="date" className="field" min="1800-01-01" value={details.birthDate}
                onChange={(e) => setDetails({ ...details, birthDate: e.target.value })} />
            </div>
            <div>
              <label htmlFor="insight-time" className="label">Time of birth</label>
              <input id="insight-time" type="time" step={1} className="field" value={details.birthTime}
                onChange={(e) => setDetails({ ...details, birthTime: e.target.value })} />
            </div>
          </div>
          <div>
            <label htmlFor="insight-place" className="label">Place of birth</label>
            <PlaceSearch id="insight-place" value={details.place} onChange={(place) => setDetails({ ...details, place })} />
          </div>
          {error && <p role="alert" className="text-kumkum">{error}</p>}
          <div className="flex flex-wrap items-center gap-x-5 gap-y-2">
            <button type="submit" disabled={busy}
              className="rounded-[10px] bg-gold px-6 py-3 font-semibold text-void hover:bg-[#ffb627] disabled:opacity-60">
              {busy ? "Calculating" : action}
            </button>
            <span className="text-sm text-slate">Calculated on request and not stored.</span>
          </div>
          {me && (
            <p className="text-sm text-slate">
              Remembered on this device: born {me.birthDate} in {placeName(me.place)}.{" "}
              <button type="button" className="underline underline-offset-4"
                onClick={() => setDetails({ birthDate: me.birthDate, birthTime: me.birthTime, place: me.place })}>
                Use these
              </button>
            </p>
          )}
          {!me && (
            <p className="text-sm text-slate">
              Tip: save your details from your <Link href="/preview" className="underline underline-offset-4">free Janma Kundli</Link> and
              every insight opens straight away.
            </p>
          )}
        </form>
      )}

      {busy && !result && <p className="text-slate" role="status">Calculating your chart</p>}
      {result && !editing && children(result)}
    </div>
  );
}

/** A small "card" heading used across the insight pages. */
export function Section({ title, lead, children }: { title: string; lead?: string; children: React.ReactNode }) {
  return (
    <section className="grid gap-4">
      <div>
        <h2 className="font-display text-[1.9rem] leading-tight font-bold">{title}</h2>
        {lead && <p className="mt-2 max-w-3xl text-[16px] leading-relaxed text-slate">{lead}</p>}
      </div>
      {children}
    </section>
  );
}
