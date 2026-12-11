"use client";

import Link from "next/link";

import { GLYPH, SYSTEM } from "@/components/horoscope";
import { ToneBar } from "@/components/tone-bar";
import { signSlug, sunSign, useMyChart, type MyChart } from "@/lib/me";
import type { Horoscope, HoroscopeSystem } from "@/lib/server-api";

/** The visitor's own sign in a system: Moon sign (Vedic) or Western Sun sign. */
export function mySlug(me: MyChart, system: HoroscopeSystem): string {
  return signSlug(system === "vedic" ? me.moonSign : sunSign(me));
}

/** "Today for your sign", first on the page, for a visitor who saved their chart. */
export function MySign({ day, system }: { day: Horoscope; system: HoroscopeSystem }) {
  const me = useMyChart();
  if (!me) return null;
  const sign = day.signs.find((s) => s.slug === mySlug(me, system));
  if (!sign) return null;
  const name = system === "vedic" ? sign.name : sign.sign;
  return (
    <Link
      href={`${SYSTEM[system].path}/${sign.slug}`}
      className="plasma-edge group grid items-center gap-5 rounded-2xl bg-paper-deep p-5 sm:grid-cols-[auto_1fr_minmax(12rem,16rem)] sm:p-6"
    >
      <span aria-hidden className="zodiac-glyph flex h-14 w-14 items-center justify-center rounded-full bg-gold/15 text-3xl text-gold">{GLYPH[sign.slug]}︎</span>
      <span>
        <span className="block text-[13px] text-gold">
          {system === "vedic" ? `Your Moon sign, from your chart` : `Your Sun sign, from your birth date`}
        </span>
        <span className="block font-display text-[1.7rem] leading-tight font-bold text-ink">{name}: {sign.headline}</span>
        <span className="mt-1 block text-[14px] text-slate group-hover:text-ink">Read your day in full</span>
      </span>
      <span className="grid gap-1.5">
        {sign.areas.slice(1).map((a) => <ToneBar key={a.key} score={a.score} tone={a.tone} label={a.title} compact />)}
      </span>
    </Link>
  );
}
