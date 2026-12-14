import Link from "next/link";
import { BadgeCheck, BookOpen, CalendarDays, Clock, Code2, FileText, Layers, Lock } from "lucide-react";
import { Suspense } from "react";

import { BookIcon, Horizon, LayersIcon, ShieldIcon, TargetIcon } from "@/components/art";
import { LocationPrompt } from "@/components/here-picker";
import { MySign } from "@/components/my-sign";
import { Journey } from "@/components/home-personal";
import { LocalDay } from "@/components/local-day";
import { DateLine, SignGrid, SYSTEM } from "@/components/horoscope";
import { HoroscopeTabs } from "@/components/horoscope-tabs";
import { PersonalCta } from "@/components/personal-cta";
import { ReportBook } from "@/components/report-book";
import { SkyHero } from "@/components/sky-hero";
import { Tiers } from "@/components/tiers";
import { Button } from "@/components/ui/button";
import { DEFAULT_PANCHANG_PLACE, getHoroscope, getPanchang, getProducts, getSky, type Horoscope } from "@/lib/server-api";
import { SITE } from "@/lib/site";

const CHECKS = [
  ["identical", "Ayanamsa"],
  ["0.01″", "Planet positions"],
  ["0.01″", "Lagna"],
  ["1 second", "Sunrise and sunset"],
  ["2 minutes", "Dasha start times"],
] as const;

const REPORT_POINTS = [
  [BookOpen, "Detailed birth details and charts", "Your planetary blueprint at a glance"],
  [Layers, "Divisional charts (D2 to D60)", "Each area of life in its own chart"],
  [CalendarDays, "Planetary periods and forecasts", "Your dashas to the day, and the years ahead"],
  [FileText, "Clear interpretations", "What each placement means, in plain language"],
] as const;

const PROMISES = [
  [Clock, "Free Kundali in a minute", "No sign-up, no email"],
  [BadgeCheck, "Checked, not assumed", "Matches Jagannatha Hora to the arc-second"],
  [Lock, "Private by design", "Birth details encrypted, deleted on request"],
  [Code2, "Open source", "Every calculation can be read and checked"],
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
        <MySign day={day} system={system} />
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
  const [day, sky] = await Promise.all([getPanchang(), getSky()]);
  const at = (name: string) => sky?.bodies.find((b) => b.name === name)?.longitude;
  return <LocalDay initial={day} initialId={DEFAULT_PANCHANG_PLACE} sun={at("Sun")} moon={at("Moon")} />;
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
      <section className="on-dark night-sky relative -mt-6 overflow-hidden text-ivory">
        <Suspense fallback={<SkyHero sky={null} vedic={null} />}>
          <Hero />
        </Suspense>
        <Horizon className="pointer-events-none absolute inset-x-0 bottom-0 h-24 w-full sm:h-32" />
      </section>
      <LocationPrompt />

      {/* ---------------------------------------------------------------- what you can rely on */}
      <section aria-label="What you can rely on" className="border-b border-border bg-background">
        <ul className="mx-auto grid w-full max-w-7xl grid-cols-2 gap-x-6 gap-y-5 px-5 py-7 sm:px-8 lg:grid-cols-4">
          {PROMISES.map(([Icon, title, text]) => (
            <li key={title} className="flex items-start gap-3">
              <Icon aria-hidden className="mt-0.5 size-5 shrink-0 text-primary-text" />
              <div>
                <p className="text-[15px] font-semibold text-foreground">{title}</p>
                <p className="text-[13px] leading-snug text-muted-foreground">{text}</p>
              </div>
            </li>
          ))}
        </ul>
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

      {/* ---------------------------------------------------------------- reports */}
      <section id="reports" className="mx-auto w-full max-w-7xl scroll-mt-24 px-5 py-16 sm:px-8 sm:py-20">
        <SectionTitle
          title="Reports to keep"
          lead="Complete astrology reports, calculated with precision and written in plain words, as a PDF you download and print."
        />
        <div className="mt-14 grid items-center gap-12 lg:grid-cols-[minmax(0,0.85fr)_minmax(0,1.15fr)]">
          <div className="max-w-xl">
            <h3 className="font-display text-[2.2rem] leading-[1.05] font-bold sm:text-[2.7rem]">Your stars, documented for life.</h3>
            <p className="mt-4 text-[17px] leading-relaxed text-slate">
              More than a horoscope. A detailed, structured report that brings together your birth chart, divisional
              charts, planetary periods and personal readings in one easy-to-read PDF.
            </p>
            <ul className="mt-7 grid gap-5">
              {REPORT_POINTS.map(([Icon, title, text]) => (
                <li key={title} className="flex items-start gap-4">
                  <Icon aria-hidden className="mt-0.5 size-6 shrink-0 text-primary-text" strokeWidth={1.5} />
                  <div>
                    <p className="text-[16px] font-semibold text-foreground">{title}</p>
                    <p className="text-[14px] leading-snug text-muted-foreground">{text}</p>
                  </div>
                </li>
              ))}
            </ul>
          </div>
          <ReportBook captions={false} />
        </div>

        <div className="mt-24">
          <SectionTitle
            id="choose"
            title="Choose your astrology experience"
            lead="From your first birth chart to a deeper understanding of your whole life."
          />
          <div className="mt-12">
            <Suspense fallback={<p className="text-center text-slate">Loading reports</p>}>
              <ReportTiers />
            </Suspense>
          </div>
          {SITE.free && (
            <p className="mt-8 text-center text-[13px] text-muted-foreground">
              Reports are free while Rashiko is in beta: the prices show what each will cost later.
            </p>
          )}
          <p className="mt-6 text-center">
            <Link href="/reports" className="text-[16px] font-semibold text-primary-text underline-offset-4 hover:underline">
              See all the reports: career, marriage, wealth, dasha and divisional charts
            </Link>
          </p>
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
        <div className="mt-12 rounded-3xl border border-gold-soft bg-surface/70 p-6 sm:p-9">
          <Suspense fallback={<p className="text-slate">Working out the day</p>}>
            <TodayPanchang />
          </Suspense>
        </div>
        <div className="mt-8">
          <PersonalCta />
        </div>
      </section>

      {/* ---------------------------------------------------------------- why */}
      <section id="why" className="border-t border-rule bg-paper-deep py-16 sm:py-20">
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
                "About 110 pages in the Detailed Horoscope and over 200 in the Brihat: charts, tables, dashas, yogas and readings on every area of life."],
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

          <div className="on-dark mt-14 rounded-2xl bg-surface px-6 py-8 text-ivory sm:px-10">
            <div className="grid items-center gap-8 lg:grid-cols-[1fr_2.4fr]">
              <div>
                <h3 className="font-display text-2xl font-bold text-ivory">Checked, not assumed</h3>
                <p className="mt-2 text-[15px] text-ivory/70">
                  Differences from Jagannatha Hora in our test charts.
                </p>
              </div>
              <dl className="grid grid-cols-2 gap-6 sm:grid-cols-5">
                {CHECKS.map(([value, what]) => (
                  <div key={what} className="border-l border-gold/30 pl-4">
                    <dt className="text-[13px] text-ivory/65">{what}</dt>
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

      {/* ---------------------------------------------------------------- begin */}
      <section className="on-dark night-sky relative -mb-24 overflow-hidden text-ivory">
        <div className="relative z-10 mx-auto flex w-full max-w-4xl flex-col items-center px-5 py-20 text-center sm:px-8 sm:py-24">
          <h2 className="font-display text-[2.4rem] leading-tight font-bold text-balance text-ivory sm:text-[3.2rem]">
            Your chart, in under a minute
          </h2>
          <p className="mt-4 max-w-xl text-[17px] text-ivory/75">
            Date, time and place of birth. Your Lagna, Moon sign, nakshatra and the period you are in, free and without signing up.
          </p>
          <div className="mt-9 flex flex-wrap items-center justify-center gap-x-7 gap-y-4">
            <Button asChild size="lg" className="h-12 rounded-full px-8 text-[16px]">
              <Link href="/preview">Generate Free Kundali</Link>
            </Button>
            <Link href="#reports" className="text-[16px] text-ivory/85 underline decoration-gold/50 underline-offset-[6px] hover:text-gold">
              Compare the reports
            </Link>
          </div>
        </div>
      </section>
    </>
  );
}
