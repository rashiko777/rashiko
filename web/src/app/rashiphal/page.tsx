import type { Metadata } from "next";
import Link from "next/link";
import { Suspense } from "react";

import { getRashiphal, type Rashiphal } from "@/lib/server-api";

export const metadata: Metadata = {
  title: "Daily rashiphal",
  description:
    "Today's rashiphal for every Moon sign, read from where the Moon, Saturn, Jupiter, Rahu and " +
    "Ketu actually are, with Chandrashtama marked.",
};

const GLYPH: Record<string, string> = {
  aries: "♈", taurus: "♉", gemini: "♊", cancer: "♋", leo: "♌", virgo: "♍",
  libra: "♎", scorpio: "♏", sagittarius: "♐", capricorn: "♑", aquarius: "♒", pisces: "♓",
};

const TONE: Record<string, string> = {
  favourable: "bg-[#e7f0dc] text-[#3d5a1e]",
  mixed: "bg-gold-soft/60 text-turmeric-deep",
  careful: "bg-[#f3dfd8] text-[#8a2f1d]",
};

const ORDINAL = (n: number) => (n === 1 ? "1st" : n === 2 ? "2nd" : n === 3 ? "3rd" : `${n}th`);

function Day({ day }: { day: Rashiphal }) {
  return (
    <>
      <p className="mt-4 text-lg text-slate">
        {day.date_label}. The Moon is in {day.moon_sign}, in {day.nakshatra} nakshatra, on{" "}
        {day.tithi}.
      </p>

      <nav aria-label="Moon signs" className="mt-8 grid grid-cols-3 gap-2 sm:grid-cols-4 lg:grid-cols-6">
        {day.signs.map((s) => (
          <a key={s.slug} href={`#${s.slug}`}
            className="flex items-center gap-2 rounded-lg border border-gold-soft bg-white/70 px-3 py-2.5 hover:border-gold">
            <span aria-hidden className="zodiac-glyph text-xl text-turmeric-deep">{GLYPH[s.slug] + "︎"}</span>
            <span className="leading-tight">
              <span className="block font-semibold text-ink">{s.sanskrit}</span>
              <span className="block text-xs text-slate">{s.sign}</span>
            </span>
          </a>
        ))}
      </nav>

      <div className="mt-12 grid gap-6 lg:grid-cols-2">
        {day.signs.map((s) => (
          <article key={s.slug} id={s.slug} aria-labelledby={`${s.slug}-title`}
            className="scroll-mt-24 rounded-xl border border-gold-soft bg-white/70 p-6">
            <div className="flex items-start justify-between gap-4">
              <div className="flex items-center gap-3">
                <span aria-hidden className="zodiac-glyph flex h-12 w-12 items-center justify-center rounded-full bg-ink text-2xl text-gold">
                  {GLYPH[s.slug] + "︎"}
                </span>
                <div>
                  <h2 id={`${s.slug}-title`} className="font-display text-2xl leading-tight font-bold">
                    {s.sanskrit} <span className="text-lg font-semibold text-slate">({s.sign})</span>
                  </h2>
                  <p className="text-sm text-slate">Moon in your {ORDINAL(s.moon_house)} sign</p>
                </div>
              </div>
              <span className={`shrink-0 rounded-full px-3 py-1 text-sm font-semibold ${TONE[s.tone]}`}>{s.headline}</span>
            </div>
            <p className="mt-4 text-[16px] leading-relaxed">{s.reading}</p>
            {s.moon_moves && <p className="mt-3 text-sm text-slate italic">{s.moon_moves}</p>}
            <details className="group mt-4 border-t border-rule pt-3">
              <summary className="cursor-pointer text-sm font-semibold text-turmeric-deep">
                The longer background: Saturn, Jupiter, Rahu and Ketu
              </summary>
              <dl className="mt-3 space-y-3">
                {s.background.map((b) => (
                  <div key={b.planet}>
                    <dt className="text-sm font-semibold text-ink">
                      {b.planet} in {b.sign}, your {ORDINAL(b.house)} sign
                    </dt>
                    <dd className="mt-0.5 text-[15px] leading-relaxed text-slate">{b.text}</dd>
                  </div>
                ))}
              </dl>
            </details>
          </article>
        ))}
      </div>
    </>
  );
}

async function Today() {
  const day = await getRashiphal();
  if (!day) {
    return <p className="mt-6 text-slate">Today&rsquo;s rashiphal is unavailable at the moment. Please try again shortly.</p>;
  }
  return <Day day={day} />;
}

export default function RashiphalPage() {
  return (
    <div className="mx-auto w-full max-w-6xl px-5 pt-8 pb-16 sm:px-8">
      <h1 className="font-display text-4xl font-bold tracking-tight sm:text-5xl">Daily rashiphal</h1>
      <Suspense fallback={<p className="mt-4 text-lg text-slate">Working out today&rsquo;s sky</p>}>
        <Today />
      </Suspense>

      <section className="mt-14 max-w-3xl border-l-[3px] border-gold pl-5 text-[15px] leading-relaxed text-slate">
        <h2 className="font-display text-2xl font-bold">How this is worked out</h2>
        <p className="mt-2">
          Each reading is gochara, the way an astrologer reads transits: where the Moon is today,
          counted from your Moon sign, from its position at sunrise over Ujjain. Tradition counts the
          Moon in the 1st, 3rd, 6th, 7th, 10th and 11th signs from yours as favourable, and the 8th
          (Chandrashtama) as the days to go gently. Saturn, Jupiter, Rahu and Ketu move slowly, so
          they set the background for months at a time.
        </p>
        <p className="mt-2">
          It is read for your Moon sign (rashi), not your Sun sign, and it is the same for everyone
          with that sign; your own chart and dashas say more.{" "}
          <Link href="/preview" className="text-ink underline underline-offset-4">Find your Moon sign free</Link>.
        </p>
      </section>
    </div>
  );
}
