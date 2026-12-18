"use client";

import Link from "next/link";
import { useState } from "react";

import { GunaWheel, points } from "@/components/guna-wheel";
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
    <fieldset className="grid gap-4 rounded-xl border border-gold-soft bg-surface/70 p-5">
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


/** The free guna milan: two births in, the Ashtakoota score with its working out. Not stored. */
export type MilanFocus = "nadi" | "bhakoot" | "manglik";

/** One part of the match, large, at the top of the result (the Nadi, Bhakoot and Manglik pages). */
function Focus({ score, focus }: { score: Score; focus: MilanFocus }) {
  if (focus === "manglik") {
    const side = (who: string, manglik: boolean) => (
      <div className="border-l border-gold/40 pl-4">
        <dt className="text-[13px] text-ivory/60">{who}</dt>
        <dd className="font-display text-[1.8rem] leading-tight font-bold">{manglik ? "Manglik" : "Not Manglik"}</dd>
      </div>
    );
    return (
      <div className="on-dark night-sky grid gap-5 rounded-2xl p-6 text-ivory">
        <dl className="grid gap-6 sm:grid-cols-2">
          {side("Boy", score.groom.manglik)}
          {side("Girl", score.bride.manglik)}
        </dl>
        <p className="max-w-3xl text-ivory/80">{score.mangal}</p>
      </div>
    );
  }
  const name = focus === "nadi" ? "Nadi" : "Bhakoot";
  const k = score.kootas.find((x) => x.name === name);
  if (!k) return null;
  const dosha = k.points === 0;
  const note = score.doshas.find((d) => d.toLowerCase().includes(name.toLowerCase()));
  return (
    <div className="on-dark night-sky grid gap-4 rounded-2xl p-6 text-ivory">
      <p className="text-[13px] text-ivory/60">{name} dosha</p>
      <p className={`font-display text-[2rem] leading-tight font-bold ${dosha ? "text-[#f29bb1]" : "text-gold"}`}>
        {dosha ? `Present: ${name} gives 0 of ${k.maximum}` : `Not present: ${points(k.points)} of ${k.maximum}`}
      </p>
      <p className="text-ivory/75">Boy: {k.groom}. Girl: {k.bride}.</p>
      {note && <p className="max-w-3xl text-ivory/80">{note}</p>}
      {dosha && score.exceptions.length > 0 && (
        <div className="max-w-3xl text-ivory/80">
          <p>{score.exceptions_intro}</p>
          <ul className="mt-2 list-disc space-y-1 pl-5">
            {score.exceptions.map((e) => <li key={e}>{e}</li>)}
          </ul>
        </div>
      )}
    </div>
  );
}

export function MilanForm({ focus }: { focus?: MilanFocus } = {}) {
  const [groom, setGroom] = useState<Birth>(EMPTY);
  const [bride, setBride] = useState<Birth>(EMPTY);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [score, setScore] = useState<Score | null>(null);
  const [koota, setKoota] = useState<string | null>(null);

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
            className="rounded-[10px] bg-gold px-7 py-3 text-lg font-semibold text-void hover:bg-[#ffb627] disabled:opacity-60">
            {busy ? "Matching" : "Match the charts"}
          </button>
          <p className="mt-3 text-sm text-slate">Calculated on request and not stored. No names or email needed.</p>
        </div>
      </form>

      {score && (
        <section aria-labelledby="score-heading" aria-live="polite" className="grid gap-8">
          {focus && <Focus score={score} focus={focus} />}
          <div className="on-dark night-sky relative grid items-center gap-8 overflow-hidden rounded-3xl p-6 text-ivory sm:p-10 md:grid-cols-[minmax(0,22rem)_1fr]">
            <div className="scanline" aria-hidden />
            <div className="mx-auto w-full">
              <GunaWheel kootas={score.kootas} total={score.total} maximum={score.maximum} selected={koota} onSelect={setKoota} />
            </div>
            <div>
              <h2 id="score-heading" className="font-display text-[2.2rem] leading-tight font-bold text-ivory">{score.band_label}</h2>
              <p className="mt-2 text-[17px] text-ivory/80">{score.band_text}</p>
              <p className="mt-3 text-sm text-ivory/60">
                Boy: Moon in {score.groom.moon_sign}, {score.groom.nakshatra}. Girl: Moon in{" "}
                {score.bride.moon_sign}, {score.bride.nakshatra}.
              </p>
              {(() => {
                const k = score.kootas.find((x) => x.name === koota);
                return (
                  <div aria-live="polite" className="mt-6 min-h-[8.5rem] rounded-2xl border border-gold/30 bg-surface/[0.04] p-5">
                    {k ? (
                      <>
                        <p className="flex items-baseline justify-between gap-3">
                          <span className="font-display text-[1.6rem] font-bold">{k.name}</span>
                          <span className={`font-semibold ${k.points === 0 ? "text-[#f29bb1]" : "text-gold"}`}>{points(k.points)} of {k.maximum}</span>
                        </p>
                        <p className="mt-1 text-[15px] text-ivory/75">{k.about}</p>
                        <p className="mt-2 text-[14px] text-ivory/60">Boy: {k.groom}. Girl: {k.bride}.</p>
                      </>
                    ) : (
                      <p className="text-[15px] text-ivory/60">Touch a part of the wheel to see what that koota looks at and how the points were given.</p>
                    )}
                  </div>
                );
              })()}
            </div>
          </div>

          <div className="overflow-x-auto rounded-xl border border-gold-soft bg-surface/70">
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
                  <tr key={k.name} onMouseEnter={() => setKoota(k.name)}
                    className={`border-b border-rule transition-colors last:border-0 ${koota === k.name ? "bg-gold/10" : k.points === 0 ? "bg-kumkum/10" : ""}`}>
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
              character and choice matter more than any score. The <Link href="/reports/kundli-milan" className="text-ink underline underline-offset-4">detailed
              Kundli Milan report</Link> reads each koota for the two of you, shows what cancels a
              dosha, and adds both charts and the classical remedies in a PDF.
            </p>
          </div>
        </section>
      )}
    </div>
  );
}
