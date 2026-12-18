"use client";

import Link from "next/link";
import { useState } from "react";

import { GLYPH, horoscopeHref, type HoroscopeDay } from "@/components/horoscope";
import { TONE_COLOUR, ToneBar } from "@/components/tone-bar";
import { signSlug, sunSign, useMyChart } from "@/lib/me";
import type { Horoscope, HoroscopeSystem, SignHoroscope } from "@/lib/server-api";


const C = 300;
const R_OUT = 292;
const R_IN = 196;
const rad = (deg: number) => ((deg - 90) * Math.PI) / 180;
const round = (v: number) => Math.round(v * 100) / 100;
const at = (deg: number, r: number) => [round(C + r * Math.cos(rad(deg))), round(C + r * Math.sin(rad(deg)))] as const;

function segment(i: number, gap = 1.2): string {
  const a = i * 30 + gap / 2;
  const b = i * 30 + 30 - gap / 2;
  const [x1, y1] = at(a, R_OUT);
  const [x2, y2] = at(b, R_OUT);
  const [x3, y3] = at(b, R_IN);
  const [x4, y4] = at(a, R_IN);
  return `M${x1} ${y1} A${R_OUT} ${R_OUT} 0 0 1 ${x2} ${y2} L${x3} ${y3} A${R_IN} ${R_IN} 0 0 0 ${x4} ${y4}Z`;
}

/**
 * The twelve signs' day as a wheel, coloured by tone. Choosing a sign shows its day in the middle,
 * with a link to read it in full. Starts on the visitor's own Moon sign if they saved their chart.
 */
export function SignDial({ day, system, when = "today" }: { day: Horoscope; system: HoroscopeSystem; when?: HoroscopeDay }) {
  const me = useMyChart();
  const mine = me ? signSlug(system === "vedic" ? me.moonSign : sunSign(me)) : null;
  const [picked, setPicked] = useState<string | null>(null);
  const slug = picked ?? mine ?? day.signs[0].slug;
  const sign = day.signs.find((s) => s.slug === slug) as SignHoroscope;
  const name = (s: SignHoroscope) => (system === "vedic" ? s.name : s.sign);

  return (
    <div className="on-dark night-sky relative overflow-hidden rounded-3xl px-4 py-8 text-ivory sm:px-8">
      <div className="relative mx-auto aspect-square w-full max-w-[36rem]">
        <svg viewBox="0 0 600 600" className="absolute inset-0 h-full w-full" role="group" aria-label={`${when === "today" ? "Today" : "Tomorrow"} for the twelve ${system === "vedic" ? "Moon" : "Sun"} signs`}>
          <circle cx={C} cy={C} r={R_OUT + 4} fill="none" stroke="#ee9237" strokeOpacity="0.5" />
          <circle cx={C} cy={C} r={R_IN - 8} fill="#0f0f11" fillOpacity="0.6" stroke="#ee9237" strokeOpacity="0.3" />
          {day.signs.map((s, i) => {
            const on = s.slug === slug;
            const general = s.areas[0];
            const [mx, my] = at(i * 30 + 15, (R_OUT + R_IN) / 2);
            const [gx, gy] = [mx, my - 14];
            const [nx, ny] = [mx, my + 26];
            return (
              <g
                key={s.slug}
                role="button"
                tabIndex={0}
                aria-pressed={on}
                aria-label={`${name(s)}: ${s.headline}`}
                onMouseEnter={() => setPicked(s.slug)}
                onFocus={() => setPicked(s.slug)}
                onClick={() => setPicked(s.slug)}
                onKeyDown={(e) => {
                  if (e.key === "Enter" || e.key === " ") {
                    e.preventDefault();
                    setPicked(s.slug);
                  }
                }}
                className="cursor-pointer outline-none"
              >
                <path
                  d={segment(i)}
                  fill={TONE_COLOUR[s.tone]}
                  fillOpacity={on ? 0.75 : 0.18 + Math.abs(general.score) * 0.32}
                  stroke={on ? "#ffcc99" : "#ee9237"}
                  strokeOpacity={on ? 1 : 0.4}
                  strokeWidth={on ? 3 : 1}
                  className="transition-[fill-opacity] duration-300"
                />
                <text x={gx} y={gy} textAnchor="middle" dominantBaseline="middle" fontSize="34" className="zodiac-glyph" fill={on ? "#f5ede1" : "#ffcc99"}>
                  {GLYPH[s.slug]}︎
                </text>
                <text x={nx} y={ny} textAnchor="middle" dominantBaseline="middle" fontSize="15" fill="#f5ede1" fillOpacity={on ? 1 : 0.7}>
                  {name(s)}
                </text>
                {s.slug === mine && <circle cx={at(i * 30 + 15, R_OUT - 10)[0]} cy={at(i * 30 + 15, R_OUT - 10)[1]} r="5" fill="#f5ede1" />}
              </g>
            );
          })}
        </svg>
        <div aria-live="polite" className="absolute inset-[22%] flex flex-col items-center justify-center text-center">
          <p className="text-[12px] text-gold sm:text-[13px]">{slug === mine ? (system === "vedic" ? "Your Moon sign" : "Your Sun sign") : system === "vedic" ? `${sign.sign} Moon sign` : sign.dates}</p>
          <p className="font-display text-[1.6rem] leading-tight font-bold sm:text-[2.2rem]">{name(sign)}</p>
          <p className="mt-1 text-[13px] text-ivory/80 sm:text-[15px]">{sign.headline}</p>
          <div className="mt-3 hidden w-full max-w-[17rem] gap-1.5 sm:grid">
            {sign.areas.slice(1).map((a) => (
              <ToneBar key={a.key} score={a.score} tone={a.tone} label={a.title} dark compact />
            ))}
          </div>
          <Link href={horoscopeHref(system, when, sign.slug)} className="mt-3 rounded-[10px] bg-gold px-4 py-1.5 text-[13px] font-semibold text-void hover:bg-[#ffb627] sm:text-[14px]">
            Read {name(sign)} in full
          </Link>
        </div>
      </div>
      <p className="mt-4 text-center text-[13px] text-ivory/55">
        <span className="mr-4 inline-flex items-center gap-1.5"><span className="h-2 w-2 rounded-full bg-[#5fc985]" />Favourable</span>
        <span className="mr-4 inline-flex items-center gap-1.5"><span className="h-2 w-2 rounded-full bg-gold" />Mixed</span>
        <span className="inline-flex items-center gap-1.5"><span className="h-2 w-2 rounded-full bg-[#f0507a]" />Go gently</span>
      </p>
    </div>
  );
}
