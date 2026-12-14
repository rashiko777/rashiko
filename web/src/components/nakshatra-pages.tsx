import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { Suspense } from "react";

import { Breadcrumbs } from "@/components/breadcrumbs";
import { TONE_BADGE, TONE_DOT, TONE_WORD } from "@/components/horoscope";
import { NextSteps } from "@/components/next-steps";
import reference from "@/lib/reference.json";
import { getNakshatraDay, type NakshatraDay } from "@/lib/server-api";

/* Nakshatra predictions by Tara Bala (docs/specs/nakshatra-predictions.md). */

const STARS = reference.nakshatras;
type Star = (typeof STARS)[number];
const slugOf = (name: string) => name.toLowerCase().replace(/ /g, "-");
export const STAR_SLUGS = STARS.map((s) => slugOf(s.name));
const bySlug = (slug: string) => STARS.find((s) => slugOf(s.name) === slug);

const SIGNS = ["Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo", "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces"];
/** The signs of a nakshatra's four padas (3°20′ each), e.g. "Leo (padas 1-4)". */
function padaSigns(star: Star): string {
  const signs = [0, 1, 2, 3].map((k) => SIGNS[Math.floor((star.from + k * (10 / 3) + 0.001) / 30)]);
  const groups: { sign: string; padas: number[] }[] = [];
  signs.forEach((sign, i) => {
    const last = groups.at(-1);
    if (last?.sign === sign) last.padas.push(i + 1);
    else groups.push({ sign, padas: [i + 1] });
  });
  return groups.map((g) => `${g.sign} (pada${g.padas.length > 1 ? `s ${g.padas[0]}-${g.padas.at(-1)}` : ` ${g.padas[0]}`})`).join(", ");
}

/** 1st, 2nd, 3rd, 4th ... 21st, 22nd, 23rd (1 to 27). */
const nth = (n: number) => `${n}${n % 10 === 1 && n !== 11 ? "st" : n % 10 === 2 && n !== 12 ? "nd" : n % 10 === 3 && n !== 13 ? "rd" : "th"}`;

const ROOT = { label: "Horoscope", href: "/rashiphal" };
const UNAVAILABLE = "The predictions are unavailable at the moment. Please try again shortly.";

function Placeholder() {
  return <p className="mt-6 min-h-[60vh] text-slate" aria-busy="true">Reading today&rsquo;s star</p>;
}

function DayLine({ day }: { day: NakshatraDay }) {
  return (
    <p className="text-[16px] leading-relaxed">
      <span className="font-semibold">{day.date_label}.</span> The Moon is in <span className="font-semibold">{day.nakshatra}</span>
      {day.until ? ` until ${day.until}, then ${day.next_nakshatra}` : " all day"}. {day.reference}.
    </p>
  );
}

function MethodNote() {
  return (
    <section className="max-w-3xl border-l-[3px] border-gold pl-5 text-[15px] leading-relaxed text-slate">
      <h2 className="font-display text-xl font-bold text-ink">How this is worked out</h2>
      <p className="mt-2">
        Tara Bala, the classical first check of a day in muhurta: count from your birth nakshatra (as 1) to the day&rsquo;s
        nakshatra and divide by nine. The remainder is the tara: Janma, Sampat, Vipat, Kshema, Pratyak, Sadhana,
        Naidhana, Mitra or Parama Mitra. The 3rd, 5th and 7th are held difficult, Janma sensitive, the rest good; the
        difficult ones are milder in the second and third rounds of the count.
      </p>
      <p className="mt-2">
        It is traditional guidance and the same for everyone born in that nakshatra; nothing here is written by AI. Your
        birth nakshatra is the Moon&rsquo;s at birth:{" "}
        <Link href="/kundli/nakshatra-finder" className="font-semibold text-turmeric-deep hover:text-ink">find yours</Link>.
      </p>
    </section>
  );
}

async function Overview() {
  const day = await getNakshatraDay();
  if (!day) return <p className="mt-6 text-slate">{UNAVAILABLE}</p>;
  return (
    <div className="mt-6 grid gap-6">
      <DayLine day={day} />
      <ul className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3">
        {day.stars.map((s) => (
          <li key={s.slug}>
            <Link href={`/rashiphal/nakshatra/${s.slug}`} className="flex items-center justify-between gap-3 rounded-xl border border-gold-soft bg-surface/75 px-4 py-3 hover:border-gold">
              <span>
                <span className="text-[13px] text-slate">{s.number}. </span>
                <span className="font-semibold">{s.name}</span>
                <span className="block text-[13px] text-slate">{s.tara.name} tara{s.later ? `, then ${s.later.name}` : ""}</span>
              </span>
              <span className={`shrink-0 rounded-full px-3 py-0.5 text-sm font-semibold ${TONE_BADGE[s.tara.tone]}`}>{TONE_WORD[s.tara.tone]}</span>
            </Link>
          </li>
        ))}
      </ul>
    </div>
  );
}

export function NakshatraOverviewPage() {
  return (
    <div className="mx-auto grid w-full max-w-6xl grid-cols-1 gap-12 px-5 pt-8 pb-16 sm:px-8">
      <div>
        <Breadcrumbs className="mb-4" trail={[ROOT, { label: "Nakshatra Predictions" }]} />
        <h1 className="font-display text-4xl font-bold tracking-tight sm:text-5xl">
          Nakshatra predictions
          <span className="block text-lg font-normal tracking-normal text-slate">Today, for all 27 birth nakshatras</span>
        </h1>
        <Suspense fallback={<Placeholder />}>
          <Overview />
        </Suspense>
      </div>
      <MethodNote />
      <NextSteps from="today" />
    </div>
  );
}

async function StarBody({ slug }: { slug: string }) {
  const day = await getNakshatraDay();
  if (!day) return <p className="mt-6 text-slate">{UNAVAILABLE}</p>;
  const s = day.stars.find((x) => x.slug === slug);
  if (!s) notFound();
  return (
    <div className="mt-6 grid gap-8">
      <DayLine day={day} />
      <section className="grid gap-3 rounded-xl border border-gold-soft bg-surface/75 p-5">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <h2 className="font-display text-2xl font-bold">
            {s.tara.name} tara
            <span className="block text-sm font-normal text-slate">
              {s.tara.count === 1 ? `${s.name} is your own star` : `${day.nakshatra} is the ${nth(s.tara.count)} star from ${s.name}`}
            </span>
          </h2>
          <span className={`rounded-full px-3 py-1 text-sm font-semibold ${TONE_BADGE[s.tara.tone]}`}>{TONE_WORD[s.tara.tone]}</span>
        </div>
        <p className="text-[16px] leading-relaxed">{s.text}</p>
        {s.later && s.later_text && (
          <div className="border-t border-rule pt-3">
            <p className="text-[15px] font-semibold">
              From {day.until}, {day.next_nakshatra}: {s.later.name} tara ({TONE_WORD[s.later.tone].toLowerCase()})
            </p>
            <p className="mt-1 text-[15px] leading-relaxed text-slate">{s.later_text}</p>
          </div>
        )}
      </section>
      <section aria-labelledby="week" className="grid gap-3">
        <h2 id="week" className="font-display text-xl font-bold">The next six days at sunrise</h2>
        <ol className="grid grid-cols-3 gap-2 sm:grid-cols-6">
          {s.week.map((w) => (
            <li key={w.date} className="flex flex-col items-center gap-1 rounded-lg border border-rule px-2 py-2 text-center">
              <span className="text-[13px] font-semibold">{w.label}</span>
              <span className={`h-2.5 w-2.5 rounded-full ${TONE_DOT[w.tone]}`} aria-hidden />
              <span className="text-[12px] text-slate">{w.tara}</span>
            </li>
          ))}
        </ol>
      </section>
    </div>
  );
}

function About({ star }: { star: Star }) {
  const rows: [string, string][] = [
    ["Ruling planet (dasha lord)", star.lord],
    ["Deity", star.deity],
    ["Symbol", star.symbol],
    ["Nature", star.nature],
    ["Gana", star.gana],
    ["Nadi", star.nadi],
    ["Yoni (animal)", star.yoni],
    ["Signs", padaSigns(star)],
  ];
  return (
    <section aria-labelledby="about" className="grid max-w-3xl gap-3">
      <h2 id="about" className="font-display text-[1.9rem] leading-tight font-bold">About {star.name}</h2>
      <dl className="grid grid-cols-[minmax(9rem,auto)_1fr] gap-x-6 gap-y-2 text-[15px]">
        {rows.map(([k, v]) => (
          <div key={k} className="contents">
            <dt className="text-slate">{k}</dt>
            <dd className="first-letter:uppercase">{v}</dd>
          </div>
        ))}
      </dl>
    </section>
  );
}

async function StarPageBody({ slug: slugPromise }: { slug: Promise<string> }) {
  const slug = await slugPromise;
  const star = bySlug(slug);
  if (!star) notFound();
  return (
    <>
      <div>
        <Breadcrumbs className="mb-4" trail={[ROOT, { label: "Nakshatra Predictions", href: "/rashiphal/nakshatra" }, { label: star.name }]} />
        <h1 className="font-display text-4xl font-bold tracking-tight sm:text-5xl">
          {star.name} nakshatra today
          <span className="block text-lg font-normal tracking-normal text-slate">For those born with the Moon in {star.name}</span>
        </h1>
        <StarBody slug={slug} />
      </div>
      <About star={star} />
      <nav aria-label="All nakshatras" className="flex flex-wrap gap-2">
        {STARS.map((x) => (
          <Link
            key={x.name}
            href={`/rashiphal/nakshatra/${slugOf(x.name)}`}
            aria-current={x.name === star.name ? "page" : undefined}
            className={`rounded-full border px-3 py-1.5 text-sm ${x.name === star.name ? "border-ink bg-surface text-ivory" : "border-gold-soft bg-surface/70 text-ink hover:border-gold"}`}
          >
            {x.name}
          </Link>
        ))}
      </nav>
    </>
  );
}

export function NakshatraStarPage({ slug }: { slug: Promise<string> }) {
  return (
    <div className="mx-auto grid w-full max-w-6xl grid-cols-1 gap-12 px-5 pt-8 pb-16 sm:px-8">
      <Suspense fallback={<Placeholder />}>
        <StarPageBody slug={slug} />
      </Suspense>
      <MethodNote />
      <NextSteps from="today" />
    </div>
  );
}

export function starMetadata(slug: string): Metadata {
  const star = bySlug(slug);
  if (!star) notFound();
  return {
    title: `${star.name} nakshatra today: Tara Bala prediction`,
    description: `Today's prediction for those born in ${star.name} nakshatra: the day's tara (Tara Bala), whether it is a good day to begin things, the next six days, and ${star.name}'s lord, deity and symbol.`,
    alternates: { canonical: `/rashiphal/nakshatra/${slug}` },
  };
}
