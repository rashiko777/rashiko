import Link from "next/link";

import type { Horoscope, HoroscopeSystem, SignHoroscope } from "@/lib/server-api";

export const SLUGS = [
  "aries", "taurus", "gemini", "cancer", "leo", "virgo",
  "libra", "scorpio", "sagittarius", "capricorn", "aquarius", "pisces",
] as const;

export const GLYPH: Record<string, string> = {
  aries: "♈", taurus: "♉", gemini: "♊", cancer: "♋", leo: "♌", virgo: "♍",
  libra: "♎", scorpio: "♏", sagittarius: "♐", capricorn: "♑", aquarius: "♒", pisces: "♓",
};

/** The two horoscopes: separate methods, separate pages. */
export const SYSTEM: Record<HoroscopeSystem, { path: string; title: string; short: string; method: string }> = {
  vedic: {
    path: "/rashiphal",
    title: "Vedic Moon sign rashiphal",
    short: "Vedic Moon sign",
    method:
      "Read by Chandra gochara: where each planet is today in the sidereal zodiac, counted from your " +
      "Moon sign (janma rashi), with the classical good and bad houses of each planet, vedha " +
      "(obstruction) and Chandrashtama.",
  },
  western: {
    path: "/horoscope",
    title: "Western Sun sign horoscope",
    short: "Western Sun sign",
    method:
      "Read the Western way: the tropical zodiac, solar houses counted from your Sun sign, the " +
      "planets' aspects to your sign, the Moon's aspects through the day, retrogrades and the " +
      "Moon's phase.",
  },
};

export const TONE_BADGE: Record<string, string> = {
  favourable: "bg-[#e3eed6] text-[#35521a]",
  mixed: "bg-gold-soft/70 text-turmeric-deep",
  careful: "bg-[#f3dfd8] text-[#8a2f1d]",
};

export const TONE_DOT: Record<string, string> = {
  favourable: "bg-[#6b8f3a]",
  mixed: "bg-gold",
  careful: "bg-[#b5533a]",
};

const TONE_WORD: Record<string, string> = { favourable: "Favourable", mixed: "Mixed", careful: "Go gently" };

export const ordinal = (n: number) => (n === 1 ? "1st" : n === 2 ? "2nd" : n === 3 ? "3rd" : `${n}th`);

export function Glyph({ slug, className = "" }: { slug: string; className?: string }) {
  return (
    <span aria-hidden className={`zodiac-glyph ${className}`}>
      {GLYPH[slug] + "︎"}
    </span>
  );
}

export function signLabel(sign: SignHoroscope, system: HoroscopeSystem): string {
  return system === "vedic" ? `${sign.name} (${sign.sign})` : sign.sign;
}

/** The twelve signs as tiles, each linking to its own page. */
export function SignGrid({ day, system }: { day: Horoscope; system: HoroscopeSystem }) {
  return (
    <ul className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-4">
      {day.signs.map((s) => (
        <li key={s.slug}>
          <Link
            href={`${SYSTEM[system].path}/${s.slug}`}
            className="group flex h-full flex-col items-start gap-2 rounded-lg border border-gold-soft bg-white/75 p-3 transition-colors hover:border-gold hover:bg-white min-[400px]:flex-row min-[400px]:gap-3 min-[400px]:p-3.5"
          >
            <Glyph slug={s.slug} className="flex h-10 w-10 shrink-0 items-center justify-center rounded-full bg-ink text-xl text-gold" />
            <span className="min-w-0 leading-tight break-words">
              <span className="block font-semibold text-ink group-hover:underline group-hover:underline-offset-4">
                {system === "vedic" ? s.name : s.sign}
              </span>
              <span className="block text-[13px] text-slate">{system === "vedic" ? s.sign : s.dates}</span>
              <span className="mt-1.5 flex items-center gap-1.5 text-[13px] text-ink/80">
                <span aria-hidden className={`h-2 w-2 shrink-0 rounded-full ${TONE_DOT[s.tone]}`} />
                {s.headline}
              </span>
            </span>
          </Link>
        </li>
      ))}
    </ul>
  );
}

export function DateLine({ day }: { day: Horoscope }) {
  return (
    <p className="flex flex-wrap items-center gap-x-3 gap-y-1 text-[15px] text-slate">
      <time dateTime={day.date} className="rounded-full bg-ink px-3 py-1 text-sm font-semibold text-gold">
        {day.date_label}
      </time>
      <span>Updated every day at midnight, India time</span>
    </p>
  );
}

/** Switch between the two systems' pages (they are different methods, not two labels). */
export function SystemSwitch({ system, slug }: { system: HoroscopeSystem; slug?: string }) {
  return (
    <nav aria-label="Horoscope system" className="inline-flex rounded-lg border border-gold-soft bg-white/70 p-1">
      {(["vedic", "western"] as const).map((s) => (
        <Link
          key={s}
          href={slug ? `${SYSTEM[s].path}/${slug}` : SYSTEM[s].path}
          aria-current={s === system ? "page" : undefined}
          className={`rounded-md px-4 py-2 text-sm font-semibold ${s === system ? "bg-ink text-paper" : "text-ink hover:bg-paper-deep"}`}
        >
          {SYSTEM[s].short}
        </Link>
      ))}
    </nav>
  );
}

export function PersonalCta() {
  return (
    <div className="on-dark flex flex-col items-start gap-4 rounded-2xl bg-ink p-6 text-paper sm:flex-row sm:items-center sm:justify-between sm:p-8">
      <div>
        <p className="font-display text-2xl font-bold text-paper">Your own chart says more</p>
        <p className="mt-1 max-w-xl text-paper/75">
          A sign horoscope is the same for everyone with that sign. Find your own Moon sign,
          nakshatra and the dasha you are running now, free, from your birth details.
        </p>
      </div>
      <Link href="/preview" className="shrink-0 rounded-md bg-gold px-6 py-3 font-semibold text-ink hover:bg-gold-soft">
        Discover Your Personal Horoscope
      </Link>
    </div>
  );
}

function AreaCard({ area }: { area: SignHoroscope["areas"][number] }) {
  return (
    <section aria-labelledby={`area-${area.key}`} className="rounded-xl border border-gold-soft bg-white/75 p-5">
      <div className="flex items-center justify-between gap-3">
        <h2 id={`area-${area.key}`} className="font-display text-xl font-bold">{area.title}</h2>
        <span className={`rounded-full px-3 py-0.5 text-sm font-semibold ${TONE_BADGE[area.tone]}`}>{TONE_WORD[area.tone]}</span>
      </div>
      <p className="mt-3 text-[16px] leading-relaxed">{area.text}</p>
      {area.why.length > 0 && (
        <ul className="mt-3 space-y-1 border-t border-rule pt-3 text-[14px] leading-snug text-slate">
          {area.why.map((line) => (
            <li key={line}>{line}</li>
          ))}
        </ul>
      )}
    </section>
  );
}

/** One sign's full horoscope for the day. */
export function SignDetail({ day, sign, system }: { day: Horoscope; sign: SignHoroscope; system: HoroscopeSystem }) {
  const [general, ...areas] = sign.areas;
  return (
    <div className="grid grid-cols-1 gap-10">
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-[minmax(0,1fr)_20rem]">
        <div>
          <DateLine day={day} />
          <p className={`mt-5 inline-block rounded-full px-4 py-1.5 font-semibold ${TONE_BADGE[sign.tone]}`}>{sign.headline}</p>
          <p className="mt-4 max-w-3xl text-lg leading-relaxed">{general.text}</p>
          {general.why.length > 0 && (
            <ul className="mt-3 max-w-3xl space-y-1 text-[15px] text-slate">
              {general.why.map((line) => <li key={line}>{line}</li>)}
            </ul>
          )}
          {sign.moon_moves && <p className="mt-3 text-[15px] text-slate italic">{sign.moon_moves}</p>}
        </div>
        <aside className="rounded-xl border border-gold-soft bg-paper-deep/60 p-5 text-[15px]">
          <h2 className="font-display text-lg font-bold">The day&rsquo;s sky</h2>
          <ul className="mt-2 space-y-1.5 text-slate">
            {day.sky.map((line) => <li key={line}>{line}</li>)}
          </ul>
          <p className="mt-3 text-[13px] text-slate">{day.reference}</p>
        </aside>
      </div>

      <div className="grid grid-cols-1 gap-5 md:grid-cols-2">
        {areas.map((a) => <AreaCard key={a.key} area={a} />)}
      </div>

      <section aria-labelledby="planets-heading">
        <h2 id="planets-heading" className="font-display text-2xl font-bold">
          {system === "vedic" ? `The planets from ${sign.name}` : `The planets in your solar houses`}
        </h2>
        <div className="mt-4 overflow-x-auto rounded-xl border border-gold-soft bg-white/75">
          <table className="w-full text-left text-[13px] min-[360px]:text-sm sm:text-[15px]">
            <thead className="border-b border-rule text-sm text-slate">
              <tr>
                <th scope="col" className="px-1.5 py-2 first:pl-2.5 min-[360px]:px-2.5 sm:px-4 sm:py-2.5 font-semibold">Planet</th>
                <th scope="col" className="px-1.5 py-2 first:pl-2.5 min-[360px]:px-2.5 sm:px-4 sm:py-2.5 font-semibold">Sign</th>
                <th scope="col" className="px-1.5 py-2 first:pl-2.5 min-[360px]:px-2.5 sm:px-4 sm:py-2.5 font-semibold"><span className="sm:hidden">House</span><span className="hidden sm:inline">{system === "vedic" ? "House from your Moon sign" : "Solar house"}</span></th>
                <th scope="col" className="px-1.5 py-2 first:pl-2.5 min-[360px]:px-2.5 sm:px-4 sm:py-2.5 font-semibold">{system === "vedic" ? "Gochara" : <><span className="sm:hidden">Aspect</span><span className="hidden sm:inline">Aspect to your sign</span></>}</th>
              </tr>
            </thead>
            <tbody>
              {sign.planets.map((p) => (
                <tr key={p.body} className="border-b border-rule last:border-0">
                  <th scope="row" className="px-1.5 py-2 first:pl-2.5 min-[360px]:px-2.5 sm:px-4 sm:py-2.5 font-semibold text-ink">
                    {p.body}{p.retrograde && <span className="block text-xs font-normal text-slate sm:ml-1 sm:inline sm:text-sm">(retrograde)</span>}
                  </th>
                  <td className="px-1.5 py-2 first:pl-2.5 min-[360px]:px-2.5 sm:px-4 sm:py-2.5">{p.sign}</td>
                  <td className="px-1.5 py-2 first:pl-2.5 min-[360px]:px-2.5 sm:px-4 sm:py-2.5">{ordinal(p.house)}</td>
                  <td className="px-1.5 py-2 first:pl-2.5 min-[360px]:px-2.5 sm:px-4 sm:py-2.5 text-slate">{p.status}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      {sign.background.length > 0 && (
        <section aria-labelledby="background-heading" className="max-w-3xl">
          <h2 id="background-heading" className="font-display text-2xl font-bold">The longer background</h2>
          <p className="mt-1 text-slate">Saturn, Jupiter, Rahu and Ketu move slowly and colour months at a time.</p>
          <dl className="mt-4 space-y-4">
            {sign.background.map((b) => (
              <div key={b.planet}>
                <dt className="font-semibold text-ink">{b.planet} in {b.sign}, your {ordinal(b.house)} sign</dt>
                <dd className="mt-1 leading-relaxed text-slate">{b.text}</dd>
              </div>
            ))}
          </dl>
        </section>
      )}
    </div>
  );
}

export function SignNav({ day, system, current }: { day: Horoscope; system: HoroscopeSystem; current?: string }) {
  return (
    <nav aria-label="All signs" className="flex flex-wrap gap-2">
      {day.signs.map((s) => (
        <Link
          key={s.slug}
          href={`${SYSTEM[system].path}/${s.slug}`}
          aria-current={s.slug === current ? "page" : undefined}
          className={`inline-flex items-center gap-1.5 rounded-full border px-3 py-1.5 text-sm ${s.slug === current ? "border-ink bg-ink text-paper" : "border-gold-soft bg-white/70 text-ink hover:border-gold"}`}
        >
          <Glyph slug={s.slug} />
          {system === "vedic" ? s.name : s.sign}
        </Link>
      ))}
    </nav>
  );
}

export function MethodNote({ system }: { system: HoroscopeSystem }) {
  return (
    <section className="max-w-3xl border-l-[3px] border-gold pl-5 text-[15px] leading-relaxed text-slate">
      <h2 className="font-display text-xl font-bold text-ink">How this is worked out</h2>
      <p className="mt-2">
        {SYSTEM[system].method} Each area&rsquo;s tone comes from weighted, documented rules, and every
        sentence is a reviewed text chosen by those rules; nothing is written by AI. Positions are
        calculated with the Swiss Ephemeris for sunrise at Ujjain, India.
      </p>
      <p className="mt-2">
        {system === "vedic"
          ? "Read it for your Moon sign (rashi), not your Sun sign. "
          : "Read it for your Sun sign: the sign the Sun was in, in the tropical zodiac, when you were born. "}
        It is traditional guidance and the same for everyone with that sign; your own chart and
        dashas say more.
      </p>
    </section>
  );
}
