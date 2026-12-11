import Link from "next/link";
import { Suspense } from "react";

import { BookIcon, Horizon, LayersIcon, ShieldIcon, TargetIcon } from "@/components/art";
import { DayArc } from "@/components/day-arc";
import { Journey } from "@/components/home-personal";
import { DateLine, SignGrid, SYSTEM } from "@/components/horoscope";
import { HoroscopeTabs } from "@/components/horoscope-tabs";
import { PersonalCta } from "@/components/personal-cta";
import { ReportBook } from "@/components/report-book";
import { SkyHero } from "@/components/sky-hero";
import { Tiers } from "@/components/tiers";
import { getHoroscope, getPanchang, getProducts, getSky, type Horoscope } from "@/lib/server-api";
import { SITE } from "@/lib/site";

const CHECKS = [
  ["identical", "Ayanamsa"],
  ["0.01″", "Planet positions"],
  ["0.01″", "Lagna"],
  ["1 second", "Sunrise and sunset"],
  ["2 minutes", "Dasha start times"],
] as const;

async function Hero() {
  const [sky, vedic] = await Promise.all([getSky(), getHoroscope("vedic")]);
  return <SkyHero sky={sky} vedic={vedic} />;
}

async function DailyHoroscope() {
  const [vedic, western] = await Promise.all([getHoroscope("vedic"), getHoroscope("western")]);
  const panel = (day: Horoscope | null, system: "vedic" | "western") =>
    day ? (
      <div className="grid gap-5">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <DateLine day={day} />
          <Link href={SYSTEM[system].path} className="font-semibold text-turmeric-deep hover:text-ink">
            All twelve {system === "vedic" ? "rashis" : "Sun signs"} in full
          </Link>
        </div>
        <SignGrid day={day} system={system} />
        <p className="max-w-3xl text-[14px] leading-relaxed text-slate">{SYSTEM[system].method}</p>
      </div>
    ) : (
      <p className="text-slate">Today&rsquo;s horoscope is unavailable at the moment. Please try again shortly.</p>
    );
  return (
    <HoroscopeTabs
      tabs={[
        { id: "vedic", label: "Vedic Moon Sign", panel: panel(vedic, "vedic") },
        { id: "western", label: "Western Sun Sign", panel: panel(western, "western") },
      ]}
    />
  );
}

async function TodayPanchang() {
  const day = await getPanchang();
  if (!day) return <p className="text-slate">Today&rsquo;s panchang is unavailable at the moment.</p>;
  const rows: [string, string][] = [
    ["Tithi", `${day.tithi[0].name}, until ${day.tithi[0].until}`],
    ["Nakshatra", `${day.nakshatra[0].name}, until ${day.nakshatra[0].until}`],
    ["Rahu Kaal", `${day.rahu_kaal.start} to ${day.rahu_kaal.end}`],
    ["Abhijit muhurta", `${day.abhijit.start} to ${day.abhijit.end}`],
  ];
  return (
    <div className="grid items-center gap-8 md:grid-cols-[1.25fr_1fr]">
      <DayArc day={day} />
      <dl className="space-y-3">
        {rows.map(([term, value]) => (
          <div key={term} className="grid grid-cols-1 gap-0.5 border-b border-rule pb-2 min-[420px]:grid-cols-[auto_1fr] min-[420px]:gap-x-4">
            <dt className="text-sm text-slate">{term}</dt>
            <dd className="font-semibold text-ink min-[420px]:text-right">{value}</dd>
          </div>
        ))}
      </dl>
    </div>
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
        <Suspense fallback={<SkyHero sky={null} vedic={null} />}>
          <Hero />
        </Suspense>
        <Horizon className="pointer-events-none absolute inset-x-0 bottom-0 h-24 w-full sm:h-32" />
      </section>

      {/* ---------------------------------------------------------------- the journey */}
      <section id="start" className="bg-paper py-16 sm:py-20">
        <div className="mx-auto w-full max-w-7xl px-5 sm:px-8">
          <SectionTitle
            title="Three steps into your chart"
            lead="Each one leads to the next. Begin wherever you like; nothing asks you to sign up."
          />
          <Journey />
        </div>
      </section>

      {/* ---------------------------------------------------------------- daily horoscope */}
      <section id="horoscope" className="mx-auto w-full max-w-7xl scroll-mt-24 px-5 pb-16 sm:px-8 sm:pb-20">
        <SectionTitle
          title="Today"
          lead="Today for every sign, worked out from where the planets actually are: your Vedic Moon sign, or your Western Sun sign."
        />
        <div className="mt-10">
          <Suspense fallback={<p className="text-slate">Working out today&rsquo;s sky</p>}>
            <DailyHoroscope />
          </Suspense>
        </div>
        <div className="mt-12 rounded-3xl border border-gold-soft bg-white/70 p-6 sm:p-9">
          <div className="flex flex-wrap items-baseline justify-between gap-3">
            <h3 className="font-display text-[1.9rem] font-bold">The day over New Delhi</h3>
            <Link href="/panchang" className="font-semibold text-turmeric-deep hover:text-ink">Panchang for your city</Link>
          </div>
          <div className="mt-6">
            <Suspense fallback={<p className="text-slate">Calculating</p>}>
              <TodayPanchang />
            </Suspense>
          </div>
        </div>
        <div className="mt-8">
          <PersonalCta />
        </div>
      </section>

      {/* ---------------------------------------------------------------- reports */}
      <section id="reports" className="mx-auto w-full max-w-7xl px-5 py-16 sm:px-8 sm:py-20">
        <SectionTitle
          title="Reports to keep"
          lead="Every report is calculated the same way as your free chart; each adds more charts and readings, as a PDF you download and print."
        />
        <div className="mt-14">
          <ReportBook />
        </div>
        <div className="mt-16">
          <Suspense fallback={<p className="text-center text-slate">Loading reports</p>}>
            <ReportTiers />
          </Suspense>
        </div>
      </section>

      {/* ---------------------------------------------------------------- why */}
      <section id="why" className="-mb-24 border-t border-rule bg-paper-deep py-16 sm:py-20">
        <div className="mx-auto w-full max-w-7xl px-5 sm:px-8">
          <SectionTitle
            title="Why you can trust it"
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
                  ? `Birth details are encrypted before they are stored, no email or payment is asked for while we test, and everything is deleted after ${SITE.freeRetentionDays} days, or at once if you wish.`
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

    </>
  );
}
