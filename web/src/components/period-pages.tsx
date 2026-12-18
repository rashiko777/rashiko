import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { Suspense } from "react";

import { Breadcrumbs } from "@/components/breadcrumbs";
import {
  DaySwitch,
  Glyph,
  SANSKRIT,
  SLUGS,
  SystemSwitch,
  TONE_BADGE,
  TONE_DOT,
  TONE_WORD,
  horoscopeHref,
} from "@/components/horoscope";
import { NextSteps } from "@/components/next-steps";
import { PersonalCta } from "@/components/personal-cta";
import { getPeriodHoroscope, type PeriodHoroscope, type PeriodKind, type PeriodSign } from "@/lib/server-api";

/* Weekly, monthly and yearly Vedic horoscopes (docs/specs/periodic-horoscope.md). */

const NOUN: Record<PeriodKind, string> = { weekly: "week", monthly: "month", yearly: "year" };
const TITLE: Record<PeriodKind, string> = { weekly: "Weekly", monthly: "Monthly", yearly: "Yearly" };
const ROOT = { label: "Horoscope", href: "/rashiphal" };
const UNAVAILABLE = "The horoscope is unavailable at the moment. Please try again shortly.";
const NAME = (slug: string) => slug.charAt(0).toUpperCase() + slug.slice(1);

function Placeholder() {
  return (
    <div className="mt-6 min-h-[80vh]" aria-busy="true">
      <p className="text-slate">Reading every day of the period</p>
    </div>
  );
}

function Badge({ tone, children }: { tone: string; children: React.ReactNode }) {
  return <span className={`rounded-full px-3 py-1 text-sm font-semibold ${TONE_BADGE[tone]}`}>{children}</span>;
}

function AreaTones({ sign }: { sign: PeriodSign }) {
  return (
    <ul className="mt-3 flex flex-wrap gap-x-4 gap-y-1 text-[13px] text-slate">
      {sign.areas.slice(1).map((a) => (
        <li key={a.key}>
          {a.title}: <span className="font-semibold text-ink">{a.tone === "careful" ? "go gently" : a.tone}</span>
        </li>
      ))}
    </ul>
  );
}

function Legend() {
  return (
    <ul className="flex flex-wrap gap-x-4 gap-y-1 text-[13px] text-slate">
      {(["favourable", "mixed", "careful"] as const).map((t) => (
        <li key={t} className="inline-flex items-center gap-1.5">
          <span className={`h-2.5 w-2.5 rounded-full ${TONE_DOT[t]}`} aria-hidden />
          {TONE_WORD[t]}
        </li>
      ))}
      <li className="inline-flex items-center gap-1.5">
        <span className="h-2.5 w-2.5 rounded-full border-2 border-[#f0507a]" aria-hidden />
        Chandrashtama
      </li>
    </ul>
  );
}

/** The days of a week or month, each with its tone, as on the daily page. */
function DayStrip({ sign, kind }: { sign: PeriodSign; kind: PeriodKind }) {
  const first = sign.days[0] ? new Date(`${sign.days[0].date}T00:00:00`).getDay() : 1;
  const lead = kind === "monthly" ? (first + 6) % 7 : 0; // the month's grid starts on a Monday
  return (
    <section aria-labelledby="days" className="rounded-xl border border-gold-soft bg-surface/75 p-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h2 id="days" className="font-display text-xl font-bold">Day by day</h2>
        <Legend />
      </div>
      <ol className="mt-4 grid grid-cols-7 gap-1.5 text-center sm:gap-2">
        {kind === "monthly" &&
          ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"].map((d) => (
            <li key={d} aria-hidden className="text-[12px] text-slate">{d}</li>
          ))}
        {Array.from({ length: lead }, (_, i) => <li key={`lead-${i}`} aria-hidden />)}
        {sign.days.map((d) => (
          <li
            key={d.date}
            title={`${d.label}: ${TONE_WORD[d.tone]}${d.chandrashtama ? ", Chandrashtama" : ""}`}
            className={`flex flex-col items-center gap-1 rounded-lg py-2 ${d.chandrashtama ? "ring-2 ring-[#f0507a]/70" : ""}`}
          >
            <span className="text-[13px] font-semibold">{kind === "monthly" ? d.label.split(" ")[1] : d.label}</span>
            <span className={`h-2.5 w-2.5 rounded-full ${TONE_DOT[d.tone]}`} aria-hidden />
            <span className="sr-only">{TONE_WORD[d.tone]}{d.chandrashtama ? ", Chandrashtama" : ""}</span>
          </li>
        ))}
      </ol>
    </section>
  );
}

function MonthStrip({ sign }: { sign: PeriodSign }) {
  return (
    <section aria-labelledby="months" className="rounded-xl border border-gold-soft bg-surface/75 p-5">
      <h2 id="months" className="font-display text-xl font-bold">Month by month</h2>
      <ol className="mt-4 grid grid-cols-3 gap-2 sm:grid-cols-6">
        {sign.months.map((m) => (
          <li key={m.month} className="flex items-center justify-between gap-2 rounded-lg border border-rule px-3 py-2 text-sm">
            {m.label.slice(0, 3)}
            <span className={`h-2.5 w-2.5 rounded-full ${TONE_DOT[m.tone]}`} aria-hidden />
            <span className="sr-only">{TONE_WORD[m.tone]}</span>
          </li>
        ))}
      </ol>
    </section>
  );
}

function Movements({ sign, kind }: { sign: PeriodSign; kind: PeriodKind }) {
  if (sign.movements.length === 0) return null;
  return (
    <section aria-labelledby="movements">
      <h2 id="movements" className="font-display text-xl font-bold">
        {kind === "yearly" ? "Jupiter, Saturn, Rahu and Ketu change signs" : "The planets this " + NOUN[kind]}
      </h2>
      <ol className="mt-3 grid grid-cols-1 gap-2">
        {sign.movements.map((m) => (
          <li key={`${m.date}-${m.text}`} className="grid grid-cols-[7.5rem_1fr] gap-3 border-b border-rule pb-2 text-[15px] leading-snug">
            <span className="font-semibold text-turmeric-deep">{m.label}</span>
            <span>{m.text}</span>
          </li>
        ))}
      </ol>
    </section>
  );
}

function SlowPlanets({ sign }: { sign: PeriodSign }) {
  return (
    <section aria-labelledby="slow" className="grid grid-cols-1 gap-4">
      <h2 id="slow" className="font-display text-xl font-bold">The slow planets this year</h2>
      <ul className="grid grid-cols-1 gap-3 md:grid-cols-2">
        {sign.slow.map((s) => (
          <li key={`${s.planet}-${s.start}`} className="rounded-xl border border-gold-soft bg-surface/75 p-5">
            <h3 className="font-display text-lg font-bold">
              {s.planet} in your {ordinal(s.house)} ({s.sign})
            </h3>
            <p className="text-[13px] text-slate">{s.start === "1 January" && s.end === "31 December" ? "All year" : `${s.start} to ${s.end}`}</p>
            <p className="mt-2 text-[15px] leading-relaxed">{s.text}</p>
          </li>
        ))}
      </ul>
      <div className="rounded-xl border-l-[3px] border-gold pl-5 text-[15px]">
        <h3 className="font-display text-lg font-bold">Sade Sati and dhaiya</h3>
        <ul className="mt-1 space-y-1">
          {sign.saturn.map((line) => (
            <li key={line}>{line}</li>
          ))}
        </ul>
        <Link href="/kundli/sade-sati" className="mt-2 inline-block font-semibold text-turmeric-deep hover:text-ink">
          Your own Sade Sati dates, from your birth details
        </Link>
      </div>
    </section>
  );
}

const ordinal = (n: number) => (n === 1 ? "1st" : n === 2 ? "2nd" : n === 3 ? "3rd" : `${n}th`);

function MethodNote({ kind, period }: { kind: PeriodKind; period?: PeriodHoroscope }) {
  return (
    <section className="max-w-3xl border-l-[3px] border-gold pl-5 text-[15px] leading-relaxed text-slate">
      <h2 className="font-display text-xl font-bold text-ink">How this is worked out</h2>
      <p className="mt-2">
        Every day of the {NOUN[kind]} is read as the daily rashiphal reads it: the planets&rsquo; houses counted from your
        Moon sign (Chandra gochara), with obstructions (vedha) and Chandrashtama. The {NOUN[kind]}&rsquo;s tone compares the
        average of those days with the usual {NOUN[kind]} for a sign, so &ldquo;favourable&rdquo; means better than usual.
        {kind === "yearly" ? " A year is explained by Jupiter and Saturn, which stay in a sign for many months." : ""}
      </p>
      <p className="mt-2">
        {period?.reference ? `${period.reference} ` : ""}It is traditional guidance and the same for everyone with that
        Moon sign; your own chart and dashas say more. Nothing here is written by AI.
      </p>
    </section>
  );
}

async function Overview({ kind }: { kind: PeriodKind }) {
  const period = await getPeriodHoroscope(kind);
  if (!period) return <p className="mt-6 text-slate">{UNAVAILABLE}</p>;
  return (
    <div className="mt-6 grid grid-cols-1 gap-6">
      <p className="font-display text-2xl font-bold text-turmeric-deep">{period.label}</p>
      <ul className="grid grid-cols-1 gap-5 md:grid-cols-2">
        {period.signs.map((s) => (
          <li key={s.slug} id={s.slug} className="scroll-mt-24 rounded-xl border border-gold-soft bg-surface/75 p-5">
            <div className="flex flex-wrap items-start justify-between gap-3">
              <h2 className="flex items-center gap-3 font-display text-2xl font-bold">
                <Glyph slug={s.slug} className="flex h-11 w-11 shrink-0 items-center justify-center rounded-full bg-surface text-xl text-primary-text" />
                <span>
                  {s.name}
                  <span className="block text-sm font-normal text-slate">{s.sign}</span>
                </span>
              </h2>
              <Badge tone={s.tone}>{s.headline}</Badge>
            </div>
            {s.areas[0].why[0] && <p className="mt-3 leading-relaxed">{s.areas[0].why[0]}</p>}
            {s.intro.find((l) => l.startsWith("Chandrashtama")) && (
              <p className="mt-2 text-[14px] text-slate">{s.intro.find((l) => l.startsWith("Chandrashtama"))}</p>
            )}
            <AreaTones sign={s} />
            <Link href={horoscopeHref("vedic", kind, s.slug)} className="mt-3 inline-block font-semibold text-turmeric-deep hover:text-ink">
              {s.name} ({s.sign}): the whole {NOUN[kind]}
            </Link>
          </li>
        ))}
      </ul>
      <MethodNote kind={kind} period={period} />
    </div>
  );
}

export function PeriodOverviewPage({ kind }: { kind: PeriodKind }) {
  return (
    <div className="mx-auto grid w-full max-w-6xl grid-cols-1 gap-12 px-5 pt-8 pb-16 sm:px-8">
      <div>
        <Breadcrumbs className="mb-4" trail={[ROOT, { label: TITLE[kind] }]} />
        <div className="flex flex-wrap items-end justify-between gap-4">
          <h1 className="font-display text-4xl font-bold tracking-tight sm:text-5xl">
            {TITLE[kind]} rashiphal
            <span className="block text-lg font-normal tracking-normal text-slate">This {NOUN[kind]}, for all twelve Moon signs</span>
          </h1>
          <div className="flex flex-wrap gap-2">
            <DaySwitch system="vedic" when={kind} />
            <SystemSwitch system="vedic" when={kind} />
          </div>
        </div>
        <Suspense fallback={<Placeholder />}>
          <Overview kind={kind} />
        </Suspense>
      </div>
      <PersonalCta />
      <NextSteps from="today" />
    </div>
  );
}

async function Sign({ kind, slug }: { kind: PeriodKind; slug: string }) {
  const period = await getPeriodHoroscope(kind);
  if (!period) return <p className="mt-6 text-slate">{UNAVAILABLE}</p>;
  const sign = period.signs.find((s) => s.slug === slug);
  if (!sign) notFound();
  return (
    <div className="grid grid-cols-1 gap-8">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <h1 className="flex min-w-0 items-center gap-4 font-display text-4xl font-bold tracking-tight sm:text-5xl">
          <Glyph slug={slug} className="flex h-14 w-14 shrink-0 items-center justify-center rounded-full bg-surface text-3xl text-primary-text" />
          <span>
            {sign.name} {NOUN[kind]}ly rashiphal
            <span className="block text-lg font-normal tracking-normal text-slate">
              {sign.sign} Moon sign, {period.label}
            </span>
          </span>
        </h1>
        <div className="flex flex-wrap gap-2">
          <DaySwitch system="vedic" when={kind} slug={slug} />
        </div>
      </div>
      <div className="grid grid-cols-1 gap-3">
        <div>
          <Badge tone={sign.tone}>{sign.headline}</Badge>
        </div>
        {sign.intro.map((line) => (
          <p key={line} className="max-w-3xl text-[16px] leading-relaxed">{line}</p>
        ))}
      </div>
      <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
        {sign.areas.map((a) => (
          <section key={a.key} aria-labelledby={`area-${a.key}`} className="rounded-xl border border-gold-soft bg-surface/75 p-5">
            <div className="flex items-center justify-between gap-3">
              <h2 id={`area-${a.key}`} className="font-display text-xl font-bold">{a.title}</h2>
              <Badge tone={a.tone}>{TONE_WORD[a.tone]}</Badge>
            </div>
            {a.why.length > 0 ? (
              <ul className="mt-3 space-y-1.5 text-[15px] leading-snug">
                {a.why.map((line) => (
                  <li key={line}>{line}</li>
                ))}
              </ul>
            ) : (
              <p className="mt-3 text-[15px] text-slate">The Moon&rsquo;s daily round sets the tone here; see the days below.</p>
            )}
          </section>
        ))}
      </div>
      {kind === "yearly" ? <MonthStrip sign={sign} /> : <DayStrip sign={sign} kind={kind} />}
      {kind === "yearly" && <SlowPlanets sign={sign} />}
      <Movements sign={sign} kind={kind} />
      <div className="grid grid-cols-1 gap-4">
        <h2 className="font-display text-xl font-bold">Other signs</h2>
        <nav aria-label="All signs" className="flex flex-wrap gap-2">
          {period.signs.map((s) => (
            <Link
              key={s.slug}
              href={horoscopeHref("vedic", kind, s.slug)}
              aria-current={s.slug === slug ? "page" : undefined}
              className={`inline-flex items-center gap-1.5 rounded-full border px-3 py-1.5 text-sm ${s.slug === slug ? "border-ink bg-surface text-ivory" : "border-gold-soft bg-surface/70 text-ink hover:border-gold"}`}
            >
              <Glyph slug={s.slug} />
              {s.name}
            </Link>
          ))}
        </nav>
      </div>
      <MethodNote kind={kind} period={period} />
    </div>
  );
}

async function SignBody({ kind, slug: slugPromise }: { kind: PeriodKind; slug: Promise<string> }) {
  const slug = await slugPromise;
  if (!(SLUGS as readonly string[]).includes(slug)) notFound();
  return (
    <>
      <div>
        <Breadcrumbs
          className="mb-4"
          trail={[ROOT, { label: TITLE[kind], href: horoscopeHref("vedic", kind) }, { label: `${SANSKRIT[slug]} (${NAME(slug)})` }]}
        />
        <Sign kind={kind} slug={slug} />
      </div>
      <PersonalCta slug={slug} />
    </>
  );
}

export function PeriodSignPage({ kind, slug }: { kind: PeriodKind; slug: Promise<string> }) {
  return (
    <div className="mx-auto grid w-full max-w-6xl grid-cols-1 gap-12 px-5 pt-8 pb-16 sm:px-8">
      <Suspense fallback={<Placeholder />}>
        <SignBody kind={kind} slug={slug} />
      </Suspense>
      <NextSteps from="today" />
    </div>
  );
}

export function periodMetadata(kind: PeriodKind): Metadata {
  return {
    title: `${TITLE[kind]} Vedic rashiphal for all 12 Moon signs`,
    description: `This ${NOUN[kind]}'s Vedic horoscope for all 12 rashis: general outlook, career, finance, relationships and health, ${kind === "yearly" ? "Jupiter and Saturn's transits, Sade Sati and month-by-month tones" : "Chandrashtama days, the best days and the planets' sign changes"}.`,
    alternates: { canonical: horoscopeHref("vedic", kind) },
  };
}

export function periodSignMetadata(kind: PeriodKind, slug: string): Metadata {
  if (!(SLUGS as readonly string[]).includes(slug)) notFound();
  const name = `${SANSKRIT[slug]} (${NAME(slug)})`;
  return {
    title: `${name} ${TITLE[kind].toLowerCase()} rashiphal`,
    description: `This ${NOUN[kind]}'s Vedic rashiphal for ${name} Moon sign: career, finance, relationships and health, ${kind === "yearly" ? "with Jupiter, Saturn, Rahu and Ketu's transits and Sade Sati" : "with Chandrashtama, the best days and the planets' movements"}.`,
    alternates: { canonical: horoscopeHref("vedic", kind, slug) },
  };
}
