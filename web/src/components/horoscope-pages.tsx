import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { Suspense } from "react";

import { Breadcrumbs } from "@/components/breadcrumbs";
import {
  DateLine,
  DaySwitch,
  Glyph,
  MethodNote,
  SignDetail,
  SignNav,
  SANSKRIT,
  SLUGS,
  SYSTEM,
  SystemSwitch,
  TONE_BADGE,
  horoscopeHref,
  signLabel,
  type HoroscopeDay,
} from "@/components/horoscope";
import { NextSteps } from "@/components/next-steps";
import { PersonalCta } from "@/components/personal-cta";
import { MySign } from "@/components/my-sign";
import { SignDial } from "@/components/sign-dial";
import { getHoroscope, type HoroscopeSystem } from "@/lib/server-api";

/** Holds the page's space while the day streams in, so nothing below it jumps. */
function SkyPlaceholder() {
  return (
    <div className="mt-6 min-h-[110vh]" aria-busy="true">
      <p className="text-slate">Working out today&rsquo;s sky</p>
      <div className="night-sky mt-6 aspect-square w-full max-w-[44rem] animate-pulse rounded-3xl opacity-60" />
    </div>
  );
}

const UNAVAILABLE = "The horoscope is unavailable at the moment. Please try again shortly.";

const TRAIL_ROOT = { vedic: { label: "Horoscope", href: "/rashiphal" }, western: { label: "Western horoscope", href: "/horoscope" } };
const DAY_WORD: Record<HoroscopeDay, string> = { today: "Today", tomorrow: "Tomorrow" };

async function Overview({ system, when }: { system: HoroscopeSystem; when: HoroscopeDay }) {
  const day = await getHoroscope(system, when);
  if (!day) return <p className="mt-6 text-slate">{UNAVAILABLE}</p>;
  return (
    <div className="mt-6 grid grid-cols-1 gap-8">
      <div className="grid grid-cols-1 gap-3">
        <DateLine day={day} />
        <p className="text-[15px] text-slate">The sky {when}: {day.sky.join(". ")}.</p>
      </div>
      <MySign day={day} system={system} when={when} />
      <SignDial day={day} system={system} when={when} />
      <ul className="grid grid-cols-1 gap-5 md:grid-cols-2">
        {day.signs.map((s) => (
          <li key={s.slug} id={s.slug} className="scroll-mt-24 rounded-xl border border-gold-soft bg-surface/75 p-5">
            <div className="flex flex-wrap items-start justify-between gap-3">
              <h2 className="flex items-center gap-3 font-display text-2xl font-bold">
                <Glyph slug={s.slug} className="flex h-11 w-11 shrink-0 items-center justify-center rounded-full bg-surface text-xl text-primary-text" />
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
            <Link href={horoscopeHref(system, when, s.slug)} className="mt-3 inline-block font-semibold text-turmeric-deep hover:text-ink">
              {signLabel(s, system)}: career, finance, relationships and health
            </Link>
          </li>
        ))}
      </ul>
    </div>
  );
}

export function HoroscopeOverviewPage({ system, when = "today" }: { system: HoroscopeSystem; when?: HoroscopeDay }) {
  const root = TRAIL_ROOT[system];
  return (
    <div className="mx-auto grid w-full max-w-6xl grid-cols-1 gap-12 px-5 pt-8 pb-16 sm:px-8">
      <div>
        <Breadcrumbs className="mb-4" trail={when === "today" ? [{ label: root.label }] : [root, { label: DAY_WORD[when] }]} />
        <div className="flex flex-wrap items-end justify-between gap-4">
          <h1 className="font-display text-4xl font-bold tracking-tight sm:text-5xl">
            {SYSTEM[system].title}
            <span className="block text-lg font-normal tracking-normal text-slate">{DAY_WORD[when]}, for all twelve signs</span>
          </h1>
          <div className="flex flex-wrap gap-2">
            <DaySwitch system={system} when={when} />
            <SystemSwitch system={system} when={when} />
          </div>
        </div>
        <Suspense fallback={<SkyPlaceholder />}>
          <Overview system={system} when={when} />
        </Suspense>
      </div>
      <PersonalCta />
      <MethodNote system={system} />
      <NextSteps from="today" />
    </div>
  );
}

async function Sign({ system, slug, when }: { system: HoroscopeSystem; slug: string; when: HoroscopeDay }) {
  const day = await getHoroscope(system, when);
  if (!day) return <p className="mt-6 text-slate">{UNAVAILABLE}</p>;
  const sign = day.signs.find((s) => s.slug === slug);
  if (!sign) notFound();
  return (
    <>
      <div className="flex flex-wrap items-end justify-between gap-4">
        <h1 className="flex min-w-0 items-center gap-4 font-display text-4xl font-bold tracking-tight sm:text-5xl">
          <Glyph slug={slug} className="flex h-14 w-14 shrink-0 items-center justify-center rounded-full bg-surface text-3xl text-primary-text" />
          <span>
            {system === "vedic" ? `${sign.name} rashiphal` : `${sign.sign} horoscope`}
            <span className="block text-lg font-normal tracking-normal text-slate">
              {system === "vedic" ? `${sign.sign} Moon sign, ${when}` : `${sign.dates}, ${when}`}
            </span>
          </span>
        </h1>
        <div className="flex flex-wrap gap-2">
          <DaySwitch system={system} when={when} slug={slug} />
          <SystemSwitch system={system} slug={slug} when={when} />
        </div>
      </div>
      <div className="mt-8">
        <SignDetail day={day} sign={sign} system={system} />
      </div>
      <div className="mt-12 grid grid-cols-1 gap-4">
        <h2 className="font-display text-xl font-bold">Other signs</h2>
        <SignNav day={day} system={system} current={slug} when={when} />
      </div>
    </>
  );
}

/** A sign's page. The address is read inside a Suspense boundary, so navigating here shows the
 * page's frame at once and streams the sign in (no blocking on the URL). */
export function HoroscopeSignPage({ system, slug, when = "today" }: { system: HoroscopeSystem; slug: Promise<string>; when?: HoroscopeDay }) {
  return (
    <div className="mx-auto grid w-full max-w-6xl grid-cols-1 gap-12 px-5 pt-8 pb-16 sm:px-8">
      <Suspense fallback={<SkyPlaceholder />}>
        <SignBody system={system} slug={slug} when={when} />
      </Suspense>
      <MethodNote system={system} />
      <NextSteps from="today" />
    </div>
  );
}

async function SignBody({ system, slug: slugPromise, when }: { system: HoroscopeSystem; slug: Promise<string>; when: HoroscopeDay }) {
  const slug = await slugPromise;
  if (!(SLUGS as readonly string[]).includes(slug)) notFound();
  const root = TRAIL_ROOT[system];
  const name = system === "vedic" ? `${SANSKRIT[slug]} (${NAME(slug)})` : NAME(slug);
  return (
    <>
      <div>
        <Breadcrumbs
          className="mb-4"
          trail={
            when === "today"
              ? [root, { label: name }]
              : [root, { label: DAY_WORD[when], href: horoscopeHref(system, when) }, { label: name }]
          }
        />
        <Sign system={system} slug={slug} when={when} />
      </div>
      <PersonalCta slug={system === "vedic" ? slug : undefined} />
    </>
  );
}

const NAME = (slug: string) => slug.charAt(0).toUpperCase() + slug.slice(1);

export function signMetadata(system: HoroscopeSystem, slug: string, when: HoroscopeDay = "today"): Metadata {
  // Metadata is worked out before the page streams, so an unknown sign is a real 404 here.
  if (!(SLUGS as readonly string[]).includes(slug)) notFound();
  const Day = DAY_WORD[when];
  return {
    ...(system === "vedic"
      ? {
          title: `${SANSKRIT[slug] ?? NAME(slug)} (${NAME(slug)}) rashiphal ${when}`,
          description: `${Day}'s Vedic rashiphal for ${SANSKRIT[slug]} (${NAME(slug)}) Moon sign: general outlook, career, finance, relationships and health, from the day's actual transits.`,
        }
      : {
          title: `${NAME(slug)} horoscope ${when}`,
          description: `${Day}'s Western horoscope for ${NAME(slug)}: general outlook, career, finance, relationships and health, from the tropical zodiac and the day's aspects.`,
        }),
    alternates: { canonical: horoscopeHref(system, when, slug) },
  };
}

/** The all-signs page's title and description, for a day. */
export function overviewMetadata(system: HoroscopeSystem, when: HoroscopeDay): Metadata {
  const what = system === "vedic" ? "rashiphal for all 12 Moon signs (rashis)" : "horoscope for all 12 Sun signs";
  return {
    title: `${DAY_WORD[when]}'s ${system === "vedic" ? "Vedic" : "Western"} ${what}`,
    description: `${DAY_WORD[when]}'s ${system === "vedic" ? "Vedic" : "Western"} ${what}: the outlook for career, finance, relationships and health, from where the planets actually are.`,
    alternates: { canonical: horoscopeHref(system, when) },
  };
}

export const signParams = () => SLUGS.map((sign) => ({ sign }));
