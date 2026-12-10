"use client";

import Link from "next/link";
import { useState } from "react";

import { PlaceSearch } from "@/components/place-search";
import { api, isApiError, type Place } from "@/lib/api/client";
import type { components } from "@/lib/api/schema";

type Score = components["schemas"]["MilanScore"];

interface Birth {
  date: string;
  time: string;
  place: Place | null;
}

const EMPTY: Birth = { date: "", time: "", place: null };

function Person({ role, value, onChange }: { role: "groom" | "bride"; value: Birth; onChange: (b: Birth) => void }) {
  const title = role === "groom" ? "Boy's birth details" : "Girl's birth details";
  return (
    <fieldset className="grid gap-4 rounded-xl border border-gold-soft bg-white/70 p-5">
      <legend className="px-1 font-display text-xl font-bold text-ink">{title}</legend>
      <div className="grid gap-4 sm:grid-cols-2">
        <div>
          <label htmlFor={`${role}-date`} className="label">Date of birth</label>
          <input id={`${role}-date`} type="date" className="field" min="1800-01-01" value={value.date}
            onChange={(e) => onChange({ ...value, date: e.target.value })} />
        </div>
        <div>
          <label htmlFor={`${role}-time`} className="label">Time of birth</label>
          <input id={`${role}-time`} type="time" step={1} className="field" value={value.time}
            onChange={(e) => onChange({ ...value, time: e.target.value })} />
        </div>
      </div>
      <div>
        <label htmlFor={`${role}-place`} className="label">Place of birth</label>
        <PlaceSearch id={`${role}-place`} value={value.place} onChange={(place) => onChange({ ...value, place })} />
      </div>
    </fieldset>
  );
}

const points = (n: number) => (Number.isInteger(n) ? String(n) : n.toFixed(1));

/** The free guna milan: two births in, the Ashtakoota score with its working out. Not stored. */
export function MilanForm() {
  const [groom, setGroom] = useState<Birth>(EMPTY);
  const [bride, setBride] = useState<Birth>(EMPTY);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [score, setScore] = useState<Score | null>(null);

  async function submit(event: React.FormEvent) {
    event.preventDefault();
    const missing = [groom, bride].some((b) => !b.date || !b.time || !b.place);
    if (missing) {
      setError("Enter the date, time and place of birth for both.");
      return;
    }
    setBusy(true);
    setError("");
    const person = (b: Birth) => ({ birth_date: b.date, birth_time: b.time, geonames_id: b.place?.geonames_id ?? 0 });
    const { data, error: failure } = await api.POST("/api/tools/milan", {
      body: { groom: person(groom), bride: person(bride) },
    });
    setBusy(false);
    if (data) {
      setScore(data);
      return;
    }
    if (isApiError(failure)) {
      setError(failure.error.code === "invalid_request" ? "Check the dates and times of birth." : failure.error.message);
    } else {
      setError("We could not reach Rashiko. Check your connection and try again.");
    }
  }

  return (
    <div className="grid gap-12">
      <form onSubmit={submit} noValidate className="grid gap-6">
        <div className="grid gap-6 lg:grid-cols-2">
          <Person role="groom" value={groom} onChange={setGroom} />
          <Person role="bride" value={bride} onChange={setBride} />
        </div>
        {error && <p role="alert" className="text-kumkum">{error}</p>}
        <div>
          <button type="submit" disabled={busy}
            className="rounded-md bg-ink px-7 py-3 text-lg font-semibold text-paper hover:bg-deep disabled:opacity-60">
            {busy ? "Matching" : "Match the charts"}
          </button>
          <p className="mt-3 text-sm text-slate">Calculated on request and not stored. No names or email needed.</p>
        </div>
      </form>

      {score && (
        <section aria-labelledby="score-heading" aria-live="polite" className="grid gap-8">
          <div className="on-dark grid items-center gap-6 rounded-2xl bg-ink p-6 text-paper sm:grid-cols-[auto_1fr] sm:p-8">
            <p className="text-center">
              <span id="score-heading" className="block font-display text-6xl font-bold text-gold">
                {points(score.total)}
                <span className="text-3xl text-paper/70"> / {score.maximum}</span>
              </span>
              <span className="text-sm text-paper/70">gunas</span>
            </p>
            <div>
              <p className="font-display text-2xl font-bold text-paper">{score.band_label}</p>
              <p className="mt-1 text-paper/80">{score.band_text}</p>
              <p className="mt-3 text-sm text-paper/60">
                Boy: Moon in {score.groom.moon_sign}, {score.groom.nakshatra}. Girl: Moon in{" "}
                {score.bride.moon_sign}, {score.bride.nakshatra}.
              </p>
            </div>
          </div>

          <div className="overflow-x-auto rounded-xl border border-gold-soft bg-white/70">
            <table className="w-full min-w-[40rem] text-left text-[15px]">
              <caption className="sr-only">The eight kootas</caption>
              <thead className="border-b border-rule text-sm text-slate">
                <tr>
                  <th scope="col" className="px-4 py-3 font-semibold">Koota</th>
                  <th scope="col" className="px-4 py-3 font-semibold">What it looks at</th>
                  <th scope="col" className="px-4 py-3 font-semibold">Boy</th>
                  <th scope="col" className="px-4 py-3 font-semibold">Girl</th>
                  <th scope="col" className="px-4 py-3 text-right font-semibold">Points</th>
                </tr>
              </thead>
              <tbody>
                {score.kootas.map((k) => (
                  <tr key={k.name} className={`border-b border-rule last:border-0 ${k.points === 0 ? "bg-[#f3dfd8]/50" : ""}`}>
                    <th scope="row" className="px-4 py-3 font-semibold text-ink">{k.name}</th>
                    <td className="px-4 py-3 text-slate">{k.about}</td>
                    <td className="px-4 py-3">{k.groom}</td>
                    <td className="px-4 py-3">{k.bride}</td>
                    <td className="px-4 py-3 text-right font-semibold whitespace-nowrap">{points(k.points)} of {k.maximum}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <div className="grid max-w-3xl gap-4 leading-relaxed">
            {score.doshas.map((d) => <p key={d}>{d}</p>)}
            {score.exceptions.length > 0 && (
              <div>
                <p>{score.exceptions_intro}</p>
                <ul className="mt-2 list-disc space-y-1 pl-5">
                  {score.exceptions.map((e) => <li key={e}>{e}</li>)}
                </ul>
              </div>
            )}
            <p><strong className="text-ink">Mangal dosha.</strong> {score.mangal}</p>
            <p className="text-sm text-slate">
              Matching is a traditional starting point for a conversation, not a verdict; family,
              character and choice matter more than any score. The full Kundli Milan report, with
              both charts and the working in a PDF, is <Link href="/#reports" className="text-ink underline underline-offset-4">coming soon</Link>.
            </p>
          </div>
        </section>
      )}
    </div>
  );
}
