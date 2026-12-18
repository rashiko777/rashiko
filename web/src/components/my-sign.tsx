"use client";

import Link from "next/link";

import { GLYPH, SANSKRIT, horoscopeHref, type HoroscopeDay } from "@/components/horoscope";
import { ToneBar } from "@/components/tone-bar";
import { signSlug, sunSign, useMyChart, type MyChart } from "@/lib/me";
import type { Horoscope, HoroscopeSystem } from "@/lib/server-api";

/** The visitor's own sign in a system: Moon sign (Vedic) or Western Sun sign. */
export function mySlug(me: MyChart, system: HoroscopeSystem): string {
  return signSlug(system === "vedic" ? me.moonSign : sunSign(me));
}

/** "Dhanu (Sagittarius)": the Vedic name first, as the rashiphal uses it. */
export function vedicName(sign: string): string {
  const slug = signSlug(sign);
  return SANSKRIT[slug] ? `${SANSKRIT[slug]} (${sign})` : sign;
}

/** One line, in plain words: which of your signs this reading is for, and why there are two. */
export function WhichSign({ me, system, className = "" }: { me: MyChart; system: HoroscopeSystem; className?: string }) {
  return (
    <span className={`block text-[14px] leading-relaxed text-slate ${className}`}>
      {system === "vedic" ? (
        <>
          Read for <strong className="font-semibold text-ink">{vedicName(me.moonSign)}</strong>, your Moon sign: the sign the
          Moon was in when you were born. Vedic astrology reads your day from it.{" "}
        </>
      ) : (
        <>
          Read for <strong className="font-semibold text-ink">{sunSign(me)}</strong>, your Sun sign: the sign of your birthday,
          as in newspaper horoscopes.{" "}
        </>
      )}
      <span className="text-slate/80">
        {system === "vedic"
          ? `Your Western Sun sign is ${sunSign(me)}; the two systems count differently, so they usually differ.`
          : `Your Vedic Moon sign is ${vedicName(me.moonSign)}; the two systems count differently, so they usually differ.`}
      </span>
    </span>
  );
}

/** "Your day", first on the page, for a visitor who saved their chart. */
export function MySign({ day, system, when = "today" }: { day: Horoscope; system: HoroscopeSystem; when?: HoroscopeDay }) {
  const me = useMyChart();
  if (!me) return null;
  const sign = day.signs.find((s) => s.slug === mySlug(me, system));
  if (!sign) return null;
  const overall = sign.areas[0]?.text;
  return (
    <div className="plasma-edge grid items-start gap-5 rounded-2xl bg-paper-deep p-5 sm:grid-cols-[auto_1fr_minmax(12rem,16rem)] sm:p-6">
      <span aria-hidden className="zodiac-glyph flex h-14 w-14 items-center justify-center rounded-full bg-gold/15 text-3xl text-primary-text">{GLYPH[sign.slug]}︎</span>
      <div className="grid gap-2">
        <span className="text-[13px] font-medium text-turmeric-deep">Your day {when}</span>
        <span className="font-display text-[1.7rem] leading-tight font-bold text-ink">{sign.headline}</span>
        {overall && <p className="max-w-2xl text-[15px] leading-relaxed text-ink/85">{overall}</p>}
        <WhichSign me={me} system={system} />
        <Link href={horoscopeHref(system, when, sign.slug)} className="mt-1 w-fit font-semibold text-turmeric-deep underline-offset-4 hover:underline">
          Read my day in full
        </Link>
      </div>
      <span className="grid gap-1.5 sm:pt-7">
        {sign.areas.slice(1).map((a) => <ToneBar key={a.key} score={a.score} tone={a.tone} label={a.title} compact />)}
      </span>
    </div>
  );
}
