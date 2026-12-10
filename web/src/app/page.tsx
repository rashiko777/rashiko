import Link from "next/link";
import { Suspense } from "react";
import type { ReactNode } from "react";

import {
  ArrowRight,
  BookIcon,
  CareerIcon,
  ChartIcon,
  DashaIcon,
  Horizon,
  LayersIcon,
  MatchIcon,
  PlayIcon,
  ShieldIcon,
  SparkIcon,
  TargetIcon,
  ZodiacRing,
} from "@/components/art";
import { Tiers } from "@/components/tiers";
import { getPanchang, getProducts, getRashiphal, getSky } from "@/lib/server-api";
import { SITE } from "@/lib/site";

const SERVICES: {
  title: string;
  text: string;
  icon: ReactNode;
  href: string | null;
}[] = [
  {
    title: "Birth Chart (Kundli)",
    text: "Your complete Janma Kundli, with readings on every planet and house.",
    icon: <ChartIcon size={34} />,
    href: "/order?product=janma-kundli",
  },
  {
    title: "Divisional Charts",
    text: "D9, D10, D12, D60 and the rest: all sixteen vargas in the Brihat Kundli.",
    icon: <LayersIcon size={34} />,
    href: "/order?product=brihat-kundli",
  },
  {
    title: "Vimshottari Dasha",
    text: "Every planetary period of your life, with dates, and the one you are in now.",
    icon: <DashaIcon size={34} />,
    href: "/order?product=janma-kundli",
  },
  {
    title: "Kundli Matching",
    text: "Your guna milan score out of 36, with Nadi, Bhakoot and Mangal dosha.",
    icon: <MatchIcon size={34} />,
    href: "/milan",
  },
  {
    title: "Career & Finance",
    text: "What your houses and planets say about work, money and resources.",
    icon: <CareerIcon size={34} />,
    href: "/order?product=janma-kundli",
  },
  {
    title: "AI Astrologer",
    text: "Ask personal questions and get answers drawn from your own birth chart.",
    icon: <SparkIcon size={34} />,
    href: null,
  },
];

const CHECKS = [
  ["identical", "Ayanamsa"],
  ["0.01″", "Planet positions"],
  ["0.01″", "Lagna"],
  ["1 second", "Sunrise and sunset"],
  ["2 minutes", "Dasha start times"],
] as const;

async function HeroChart() {
  const sky = await getSky();
  return (
    <figure className="relative mx-auto w-full max-w-[34rem]">
      <div className="relative aspect-square w-full">
        <ZodiacRing className="absolute inset-0 h-full w-full" />
        <div className="absolute inset-[20%] rounded-[3px]">
          {sky ? (
            <div
              className="parchment chart-draw h-full w-full rounded-[3px] p-[3%] [&_svg]:h-full [&_svg]:w-full"
              // The SVG is produced by our own API from computed data, with all text escaped.
              dangerouslySetInnerHTML={{ __html: sky.svg }}
            />
          ) : (
            <div className="parchment h-full w-full rounded-[3px]" />
          )}
        </div>
      </div>
      <figcaption className="mx-auto -mt-2 max-w-sm text-center text-[13px] leading-relaxed text-paper/65">
        {sky ? (
          <>
            Live: the sky over {sky.place} at {sky.local_time} today. Lagna in {sky.lagna}, Moon in{" "}
            {sky.moon_sign} ({sky.moon_nakshatra}). Drawn a moment ago by the engine that makes your Kundli.
          </>
        ) : (
          "The live chart is unavailable at the moment. Your report is not affected."
        )}
      </figcaption>
    </figure>
  );
}

function HeroChartPlaceholder() {
  return (
    <div className="relative mx-auto aspect-square w-full max-w-[34rem]">
      <ZodiacRing className="absolute inset-0 h-full w-full" />
      <div className="parchment absolute inset-[20%] rounded-[3px]" />
    </div>
  );
}

const TONE_DOT: Record<string, string> = {
  favourable: "bg-[#6b8f3a]",
  mixed: "bg-gold",
  careful: "bg-[#b5533a]",
};

async function TodayRashiphal() {
  const day = await getRashiphal();
  if (!day) return <p className="text-slate">Today&rsquo;s rashiphal is unavailable at the moment.</p>;
  return (
    <div>
      <p className="text-[15px] text-slate">
        {day.date_label}: the Moon is in {day.moon_sign}, {day.nakshatra} nakshatra.
      </p>
      <ul className="mt-4 grid grid-cols-2 gap-2 sm:grid-cols-3">
        {day.signs.map((s) => (
          <li key={s.slug}>
            <Link href={`/rashiphal#${s.slug}`}
              className="flex h-full items-start gap-2.5 rounded-lg border border-gold-soft bg-white/70 px-3 py-2.5 hover:border-gold">
              <span aria-hidden className={`mt-1.5 h-2.5 w-2.5 shrink-0 rounded-full ${TONE_DOT[s.tone]}`} />
              <span className="leading-tight">
                <span className="block font-semibold text-ink">{s.sanskrit} <span className="font-normal text-slate">({s.sign})</span></span>
                <span className="block text-[13px] text-slate">{s.headline}</span>
              </span>
            </Link>
          </li>
        ))}
      </ul>
    </div>
  );
}

async function TodayPanchang() {
  const day = await getPanchang();
  if (!day) return <p className="text-paper/70">Today&rsquo;s panchang is unavailable at the moment.</p>;
  const rows: [string, string][] = [
    ["Tithi", `${day.tithi[0].name}, until ${day.tithi[0].until}`],
    ["Nakshatra", `${day.nakshatra[0].name}, until ${day.nakshatra[0].until}`],
    ["Sunrise and sunset", `${day.sunrise} and ${day.sunset}`],
    ["Rahu Kaal", `${day.rahu_kaal.start} to ${day.rahu_kaal.end}`],
    ["Abhijit muhurta", `${day.abhijit.start} to ${day.abhijit.end}`],
  ];
  return (
    <dl className="mt-4 space-y-3">
      {rows.map(([term, value]) => (
        <div key={term} className="flex flex-wrap justify-between gap-x-4 border-b border-paper/10 pb-2">
          <dt className="text-sm text-paper/65">{term}</dt>
          <dd className="font-semibold text-paper">{value}</dd>
        </div>
      ))}
    </dl>
  );
}

async function ReportTiers() {
  return <Tiers products={await getProducts()} />;
}

function SectionTitle({ id, title, lead }: { id?: string; title: string; lead: string }) {
  return (
    <div className="mx-auto max-w-3xl text-center">
      <div className="flex items-center justify-center gap-4">
        <span className="hidden h-px w-16 bg-gradient-to-r from-transparent to-turmeric-deep sm:block" aria-hidden />
        <h2 id={id} className="font-display text-[2rem] leading-tight font-bold sm:text-[2.5rem]">{title}</h2>
        <span className="hidden h-px w-16 bg-gradient-to-l from-transparent to-turmeric-deep sm:block" aria-hidden />
      </div>
      <p className="mx-auto mt-3 max-w-2xl text-[17px] text-slate">{lead}</p>
    </div>
  );
}

export default function Home() {
  return (
    <>
      {/* ---------------------------------------------------------------- hero */}
      <section className="on-dark night-sky relative -mt-6 overflow-hidden text-paper">
        <div className="relative z-10 mx-auto grid w-full max-w-7xl items-center gap-10 px-5 pt-12 pb-28 sm:px-8 md:pt-16 lg:grid-cols-[1.05fr_1fr] lg:gap-6 lg:pb-32">
          <div className="max-w-xl">
            <p className="text-[12px] font-medium tracking-[0.16em] text-paper/75 uppercase">
              Ancient wisdom · Precise calculation · Personal guidance
            </p>
            <h1 className="mt-5 font-display text-[2.75rem] leading-[1.04] font-bold text-paper sm:text-[3.6rem] xl:text-[4.1rem]">
              Your Birth Chart, Calculated to the <span className="text-gold">Arc-Second.</span>
            </h1>
            <p className="mt-6 max-w-[34rem] text-[17px] leading-relaxed text-paper/85 sm:text-lg">
              Rashiko prepares your Janma Kundli with the precision of traditional Vedic astrology
              and modern astronomical computation.{" "}
              {SITE.free ? "It's free, instant and easy to understand." : "Clear, printable and easy to understand."}
            </p>
            <div className="mt-9 flex flex-wrap items-center gap-x-7 gap-y-4">
              <Link
                href="/order"
                className="inline-flex items-center gap-3 rounded-full bg-gradient-to-b from-[#e6c766] to-gold px-7 py-3.5 text-lg font-semibold text-ink shadow-[0_8px_30px_rgb(212_175_55/0.35)] transition hover:from-[#f0d57f] hover:to-[#ddb946]"
              >
                {SITE.free ? "Get Your Free Kundli" : "Order Your Kundli"}
                <ArrowRight size={20} />
              </Link>
              <Link href="/#how" className="group inline-flex items-center gap-3 text-paper/90 hover:text-gold">
                <PlayIcon size={36} className="text-gold" />
                <span className="text-[17px]">See How It Works</span>
              </Link>
            </div>
            <ul className="mt-10 grid max-w-lg grid-cols-3 divide-x divide-paper/15 text-[13px] leading-snug text-paper/80">
              {[
                [<TargetIcon key="t" size={26} />, "High precision calculations"],
                [<LayersIcon key="l" size={26} />, "Detailed analysis"],
                [<ShieldIcon key="s" size={26} />, SITE.free ? "Free and instant" : "Private and secure"],
              ].map(([icon, label]) => (
                <li key={String(label)} className="flex items-center gap-2.5 px-3 first:pl-0 sm:px-4">
                  <span className="shrink-0 text-gold">{icon}</span>
                  {label}
                </li>
              ))}
            </ul>
          </div>
          <Suspense fallback={<HeroChartPlaceholder />}>
            <HeroChart />
          </Suspense>
        </div>
        <Horizon className="pointer-events-none absolute inset-x-0 bottom-0 h-24 w-full sm:h-32" />
      </section>

      {/* ---------------------------------------------------------------- services */}
      <section id="services" className="bg-paper py-16 sm:py-20">
        <div className="mx-auto w-full max-w-7xl px-5 sm:px-8">
          <SectionTitle
            title="Explore the Power of Vedic Astrology"
            lead="Accurate charts, deeper insights and practical guidance for life's important areas."
          />
          <ul className="mt-12 grid gap-4 sm:grid-cols-2 md:grid-cols-3 xl:grid-cols-6">
            {SERVICES.map((s) => {
              const body = (
                <>
                  <span className="shrink-0 text-turmeric-deep">{s.icon}</span>
                  <span className="flex flex-1 flex-col sm:items-center">
                    <h3 className="font-display text-[1.35rem] leading-tight font-bold sm:mt-4">{s.title}</h3>
                    <span className="mt-1.5 text-[14px] leading-snug text-slate sm:mt-2">{s.text}</span>
                    <span className={`mt-auto pt-3 text-[13px] font-semibold sm:pt-4 ${s.href ? "text-turmeric-deep" : "text-slate/80"}`}>
                      {s.href ? (SITE.free ? "Get it free" : "Order") : "Coming soon"}
                    </span>
                  </span>
                </>
              );
              const card = "flex h-full items-start gap-4 rounded-xl border px-5 py-5 text-left sm:flex-col sm:items-center sm:gap-0 sm:py-7 sm:text-center";
              return (
                <li key={s.title}>
                  {s.href ? (
                    <Link
                      href={s.href}
                      className={`${card} border-gold-soft bg-white/70 shadow-[0_1px_0_rgb(212_175_55/0.25)] transition hover:-translate-y-0.5 hover:border-gold hover:bg-white hover:shadow-[0_10px_30px_-12px_rgb(140_109_31/0.45)]`}
                    >
                      {body}
                    </Link>
                  ) : (
                    <div className={`${card} border-dashed border-gold-soft bg-paper-deep/60`}>{body}</div>
                  )}
                </li>
              );
            })}
          </ul>
        </div>
      </section>

      {/* ---------------------------------------------------------------- today */}
      <section id="today" className="mx-auto w-full max-w-7xl px-5 pb-16 sm:px-8 sm:pb-20">
        <SectionTitle
          title="Today in the Sky"
          lead="The daily rashiphal for every Moon sign and today's panchang, worked out from where the planets are."
        />
        <div className="mt-12 grid gap-8 lg:grid-cols-[1.6fr_1fr]">
          <div>
            <h3 className="font-display text-2xl font-bold">Rashiphal</h3>
            <Suspense fallback={<p className="mt-4 text-slate">Working out today&rsquo;s sky</p>}>
              <TodayRashiphal />
            </Suspense>
            <p className="mt-4 text-[15px]">
              <Link href="/rashiphal" className="font-semibold text-turmeric-deep hover:text-ink">Read today&rsquo;s rashiphal</Link>
              <span className="text-slate"> · Don&rsquo;t know your Moon sign? </span>
              <Link href="/preview" className="font-semibold text-turmeric-deep hover:text-ink">Find it free</Link>
            </p>
          </div>
          <div className="on-dark rounded-2xl bg-ink p-6 text-paper">
            <h3 className="font-display text-2xl font-bold text-paper">Panchang, New Delhi</h3>
            <Suspense fallback={<p className="mt-4 text-paper/70">Calculating</p>}>
              <TodayPanchang />
            </Suspense>
            <Link href="/panchang" className="mt-5 inline-block font-semibold text-gold hover:text-paper">
              Panchang for your city
            </Link>
          </div>
        </div>
      </section>

      {/* ---------------------------------------------------------------- why */}
      <section id="why" className="border-y border-rule bg-paper-deep py-16 sm:py-20">
        <div className="mx-auto w-full max-w-7xl px-5 sm:px-8">
          <SectionTitle
            title="Why Choose Rashiko"
            lead="The same care a good astrologer takes, with the astronomy done properly."
          />
          <div className="mt-12 grid gap-x-10 gap-y-10 md:grid-cols-2 lg:grid-cols-4">
            {[
              [<BookIcon key="b" size={30} />, "Classical methodology",
                "Parashari methods from Brihat Parashara Hora Shastra and the Lahiri (Chitrapaksha) ayanamsa, with the same settings as Jagannatha Hora, the reference many astrologers use."],
              [<TargetIcon key="t" size={30} />, "Accuracy you can check",
                "Planet positions from the Swiss Ephemeris, the astronomy professional software uses, and every result compared with Jagannatha Hora."],
              [<LayersIcon key="l" size={30} />, "Detailed analysis",
                "About 110 pages in the Janma Kundli and over 200 in the Brihat: charts, tables, dashas, yogas and readings on every area of life."],
              [<ShieldIcon key="s" size={30} />, "Private and secure",
                SITE.free
                  ? `Birth details are encrypted before they are stored, no email or payment is asked for, and everything is deleted after ${SITE.freeRetentionDays} days, or at once if you wish.`
                  : "Birth details and email addresses are encrypted before they are stored, and deleted automatically after a year, or at once if you wish."],
            ].map(([icon, title, text]) => (
              <div key={String(title)}>
                <span className="flex h-14 w-14 items-center justify-center rounded-full border border-gold-soft bg-paper text-turmeric-deep">
                  {icon}
                </span>
                <h3 className="mt-5 font-display text-2xl font-bold">{title}</h3>
                <p className="mt-2 text-[15px] leading-relaxed text-slate">{text}</p>
              </div>
            ))}
          </div>

          <div className="on-dark mt-14 rounded-2xl bg-ink px-6 py-8 text-paper sm:px-10">
            <div className="grid items-center gap-8 lg:grid-cols-[1fr_2.4fr]">
              <div>
                <h3 className="font-display text-2xl font-bold text-paper">Checked, not assumed</h3>
                <p className="mt-2 text-[15px] text-paper/70">
                  Differences from Jagannatha Hora in our test charts.
                </p>
              </div>
              <dl className="grid grid-cols-2 gap-6 sm:grid-cols-5">
                {CHECKS.map(([value, what]) => (
                  <div key={what} className="border-l border-gold/30 pl-4">
                    <dt className="text-[13px] text-paper/65">{what}</dt>
                    <dd className="order-first font-display text-2xl font-bold text-gold">
                      {value === "identical" ? "Identical" : `within ${value}`}
                    </dd>
                  </div>
                ))}
              </dl>
            </div>
          </div>
          <p className="mt-6 text-center text-[15px] text-slate">
            Read how we handle your data in our{" "}
            <Link href="/privacy" className="text-ink underline underline-offset-4">privacy policy</Link>, or{" "}
            <Link href="/delete-my-data" className="text-ink underline underline-offset-4">delete it yourself</Link>.
          </p>
        </div>
      </section>

      {/* ---------------------------------------------------------------- reports */}
      <section id="reports" className="mx-auto w-full max-w-7xl px-5 py-16 sm:px-8 sm:py-20">
        <SectionTitle
          title="Choose Your Report"
          lead="Start with a free look at your chart. Every report is calculated the same way; the readings are added on top, never instead."
        />
        <div className="mt-12">
          <Suspense fallback={<p className="text-center text-slate">Loading reports</p>}>
            <ReportTiers />
          </Suspense>
        </div>
      </section>

      {/* ---------------------------------------------------------------- how */}
      <section id="how" className="-mb-24 scroll-mt-24 border-t border-rule bg-paper-deep py-16 sm:py-20">
        <div className="mx-auto w-full max-w-6xl px-5 sm:px-8">
          <SectionTitle title="How It Works" lead="Three steps, a couple of minutes." />
          <ol className="mt-12 grid gap-10 sm:grid-cols-3">
            {[
              ["Enter the birth details", "Date, exact time and place of birth. We find the place's coordinates and time zone for you."],
              ...(SITE.free
                ? [
                    ["Wait a minute or two", "The chart is calculated and the report written while you watch the page."],
                    ["Download your PDF", "Save it and print it. No payment, no email address, no account."],
                  ]
                : [
                    ["Pay securely", "UPI, card or netbanking through Razorpay. We never see your card details."],
                    ["Receive your PDF", "It arrives by email, usually within a few minutes of payment."],
                  ]),
            ].map(([title, text], index) => (
              <li key={title} className="text-center">
                <span
                  className="mx-auto flex h-14 w-14 items-center justify-center rounded-full border border-gold bg-ink font-display text-2xl font-bold text-gold"
                  aria-hidden
                >
                  {index + 1}
                </span>
                <h3 className="mt-4 font-display text-2xl font-bold">{title}</h3>
                <p className="mx-auto mt-2 max-w-xs text-[15px] leading-relaxed text-slate">{text}</p>
              </li>
            ))}
          </ol>
          <div className="mt-12 flex flex-wrap justify-center gap-4">
            <Link
              href="/order"
              className="inline-flex items-center gap-3 rounded-full bg-ink px-7 py-3.5 text-lg font-semibold text-paper hover:bg-deep"
            >
              {SITE.free ? "Get Your Free Kundli" : "Order Your Kundli"}
              <ArrowRight size={20} className="text-gold" />
            </Link>
            <Link
              href="/preview"
              className="inline-flex items-center rounded-full border border-ink/30 px-7 py-3.5 text-lg font-semibold text-ink hover:border-ink"
            >
              See your chart first
            </Link>
          </div>
        </div>
      </section>
    </>
  );
}
