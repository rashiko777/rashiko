import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { Suspense } from "react";

import {
  DateLine,
  Glyph,
  MethodNote,
  SignDetail,
  SignGrid,
  SignNav,
  SLUGS,
  SYSTEM,
  SystemSwitch,
  TONE_BADGE,
  signLabel,
} from "@/components/horoscope";
import { NextSteps } from "@/components/next-steps";
import { PersonalCta } from "@/components/personal-cta";
import { getHoroscope, type HoroscopeSystem } from "@/lib/server-api";

const UNAVAILABLE = "Today’s horoscope is unavailable at the moment. Please try again shortly.";

async function Overview({ system }: { system: HoroscopeSystem }) {
  const day = await getHoroscope(system);
  if (!day) return <p className="mt-6 text-slate">{UNAVAILABLE}</p>;
  return (
    <div className="mt-6 grid grid-cols-1 gap-8">
      <div className="grid grid-cols-1 gap-3">
        <DateLine day={day} />
        <p className="text-[15px] text-slate">{day.sky.join(". ")}.</p>
      </div>
      <SignGrid day={day} system={system} />
      <ul className="grid grid-cols-1 gap-5 md:grid-cols-2">
        {day.signs.map((s) => (
          <li key={s.slug} id={s.slug} className="scroll-mt-24 rounded-xl border border-gold-soft bg-white/75 p-5">
            <div className="flex flex-wrap items-start justify-between gap-3">
              <h2 className="flex items-center gap-3 font-display text-2xl font-bold">
                <Glyph slug={s.slug} className="flex h-11 w-11 shrink-0 items-center justify-center rounded-full bg-ink text-xl text-gold" />
                <span>
                  {system === "vedic" ? s.name : s.sign}
                  <span className="block text-sm font-normal text-slate">{system === "vedic" ? s.sign : s.dates}</span>
                </span>
              </h2>
              <span className={`rounded-full px-3 py-1 text-sm font-semibold ${TONE_BADGE[s.tone]}`}>{s.headline}</span>
            </div>
            <p className="mt-3 leading-relaxed">{s.areas[0].text}</p>
            <ul className="mt-3 flex flex-wrap gap-x-4 gap-y-1 text-[13px] text-slate">
              {s.areas.slice(1).map((a) => (
                <li key={a.key}>{a.title}: <span className="font-semibold text-ink">{a.tone === "careful" ? "go gently" : a.tone}</span></li>
              ))}
            </ul>
            <Link href={`${SYSTEM[system].path}/${s.slug}`} className="mt-3 inline-block font-semibold text-turmeric-deep hover:text-ink">
              {signLabel(s, system)}: career, finance, relationships and health
            </Link>
          </li>
        ))}
      </ul>
    </div>
  );
}

export function HoroscopeOverviewPage({ system }: { system: HoroscopeSystem }) {
  return (
    <div className="mx-auto grid w-full max-w-6xl grid-cols-1 gap-12 px-5 pt-8 pb-16 sm:px-8">
      <div>
        <div className="flex flex-wrap items-end justify-between gap-4">
          <h1 className="font-display text-4xl font-bold tracking-tight sm:text-5xl">{SYSTEM[system].title}</h1>
          <SystemSwitch system={system} />
        </div>
        <Suspense fallback={<p className="mt-6 text-slate">Working out today&rsquo;s sky</p>}>
          <Overview system={system} />
        </Suspense>
      </div>
      <PersonalCta />
      <MethodNote system={system} />
      <NextSteps from="today" />
    </div>
  );
}

async function Sign({ system, slug }: { system: HoroscopeSystem; slug: string }) {
  const day = await getHoroscope(system);
  if (!day) return <p className="mt-6 text-slate">{UNAVAILABLE}</p>;
  const sign = day.signs.find((s) => s.slug === slug);
  if (!sign) notFound();
  return (
    <>
      <div className="flex flex-wrap items-end justify-between gap-4">
        <h1 className="flex min-w-0 items-center gap-4 font-display text-4xl font-bold tracking-tight sm:text-5xl">
          <Glyph slug={slug} className="flex h-14 w-14 shrink-0 items-center justify-center rounded-full bg-ink text-3xl text-gold" />
          <span>
            {system === "vedic" ? `${sign.name} rashiphal` : `${sign.sign} horoscope`}
            <span className="block text-lg font-normal tracking-normal text-slate">
              {system === "vedic" ? `${sign.sign} Moon sign, today` : `${sign.dates}, today`}
            </span>
          </span>
        </h1>
        <SystemSwitch system={system} slug={slug} />
      </div>
      <div className="mt-8">
        <SignDetail day={day} sign={sign} system={system} />
      </div>
      <div className="mt-12 grid grid-cols-1 gap-4">
        <h2 className="font-display text-xl font-bold">Other signs</h2>
        <SignNav day={day} system={system} current={slug} />
      </div>
    </>
  );
}

export function HoroscopeSignPage({ system, slug }: { system: HoroscopeSystem; slug: string }) {
  if (!(SLUGS as readonly string[]).includes(slug)) notFound();
  return (
    <div className="mx-auto grid w-full max-w-6xl grid-cols-1 gap-12 px-5 pt-8 pb-16 sm:px-8">
      <div>
        <p className="mb-4 text-sm text-slate">
          <Link href={SYSTEM[system].path} className="hover:text-ink hover:underline">{SYSTEM[system].title}</Link>
        </p>
        <Suspense fallback={<p className="text-slate">Working out today&rsquo;s sky</p>}>
          <Sign system={system} slug={slug} />
        </Suspense>
      </div>
      <PersonalCta slug={system === "vedic" ? slug : undefined} />
      <MethodNote system={system} />
      <NextSteps from="today" />
    </div>
  );
}

const NAME = (slug: string) => slug.charAt(0).toUpperCase() + slug.slice(1);
const SANSKRIT: Record<string, string> = {
  aries: "Mesha", taurus: "Vrishabha", gemini: "Mithuna", cancer: "Karka", leo: "Simha", virgo: "Kanya",
  libra: "Tula", scorpio: "Vrischika", sagittarius: "Dhanu", capricorn: "Makara", aquarius: "Kumbha", pisces: "Meena",
};

export function signMetadata(system: HoroscopeSystem, slug: string): Metadata {
  return system === "vedic"
    ? {
        title: `${SANSKRIT[slug] ?? NAME(slug)} (${NAME(slug)}) rashiphal today`,
        description: `Today's Vedic rashiphal for ${SANSKRIT[slug]} (${NAME(slug)}) Moon sign: general outlook, career, finance, relationships and health, from the day's actual transits.`,
      }
    : {
        title: `${NAME(slug)} horoscope today`,
        description: `Today's Western horoscope for ${NAME(slug)}: general outlook, career, finance, relationships and health, from the tropical zodiac and the day's aspects.`,
      };
}

export const signParams = () => SLUGS.map((sign) => ({ sign }));
