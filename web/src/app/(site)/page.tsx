import Link from "next/link";
import { Suspense } from "react";

import { Diamond, LotusMark, Mandala, Toran } from "@/components/art";
import { LocationPrompt } from "@/components/here-picker";
import { HowItWorks, TrustAndQuestions, WhatYouGet } from "@/components/home-sections";
import { FreeTools } from "@/components/home-tools";
import { SectionTitle } from "@/components/section-title";
import { SkyHero } from "@/components/sky-hero";
import { Tiers } from "@/components/tiers";
import { DEFAULT_PANCHANG_PLACE, getHoroscope, getPanchang, getProducts, getSky } from "@/lib/server-api";
import { SITE } from "@/lib/site";

const PROMISES = [
  ["Free in a minute", "No sign-up, no email"],
  ["Checked, not assumed", "Matches professional astrology software"],
  ["Private by design", "Deleted on request"],
  ["Open source", "Every calculation can be read"],
] as const;

const wrap = "relative mx-auto w-full max-w-7xl px-5 sm:px-8";
const dark = "on-dark relative overflow-hidden bg-background text-ivory";

async function Hero() {
  const [sky, vedic] = await Promise.all([getSky(), getHoroscope("vedic")]);
  return <SkyHero sky={sky} vedic={vedic} />;
}

async function Tools() {
  return <FreeTools panchang={await getPanchang()} panchangPlace={DEFAULT_PANCHANG_PLACE} />;
}

async function ReportTiers() {
  return <Tiers products={await getProducts()} />;
}

export default function Home() {
  return (
    <>
      <section data-full-bleed className={`${dark} -mt-6`}>
        <Toran />
        <Mandala className="top-10 -right-56 size-[760px] opacity-15" />
        <Mandala className="-bottom-28 -left-52 size-[520px] opacity-10" />
        <Suspense fallback={<SkyHero sky={null} vedic={null} />}>
          <Hero />
        </Suspense>
        <div className="relative border-t border-border">
          <Diamond className="-top-[7px] ring-4 ring-background" />
          <ul className={`${wrap} grid grid-cols-2 gap-x-6 gap-y-5 py-7 lg:grid-cols-4`}>
            {PROMISES.map(([title, text]) => (
              <li key={title}>
                <p className="text-[15px] font-bold">{title}</p>
                <p className="text-[14px] leading-snug text-muted-foreground">{text}</p>
              </li>
            ))}
          </ul>
        </div>
      </section>
      <LocationPrompt />

      <section className="relative overflow-hidden">
        <Toran />
        <Mandala className="-right-44 -bottom-56 size-[620px] opacity-20 dark:opacity-10" />
        <div className={`${wrap} pt-10 pb-20`}><WhatYouGet /></div>
      </section>

      <section id="start" className={`${dark} scroll-mt-20`}>
        <Diamond className="-top-[7px]" />
        <Mandala className="-top-44 -left-36 size-[560px] opacity-12" />
        <div className={`${wrap} py-16 sm:py-20`}><HowItWorks /></div>
      </section>

      <section id="horoscope" className="relative scroll-mt-20 overflow-hidden">
        <Toran />
        <Mandala className="-bottom-44 -left-48 size-[560px] opacity-20 dark:opacity-10" />
        <div className={`${wrap} pt-10 pb-20`}>
          <SectionTitle label="Free tools" title="Free tools you can use every day." hindi="रोज़ काम आने वाले निःशुल्क टूल" />
          <Suspense fallback={<p className="mt-10 text-center text-muted-foreground">Working out the day</p>}>
            <Tools />
          </Suspense>
        </div>
      </section>

      <section id="reports" className={`${dark} scroll-mt-20`}>
        <Diamond className="-top-[7px]" />
        <Mandala className="-top-60 -right-60 size-[680px] opacity-15" />
        <div className={`${wrap} pt-16 pb-12 sm:pt-20`}>
          <SectionTitle
            label="Reports and pricing"
            title="Reports to keep."
            hindi="सहेजने योग्य रिपोर्ट"
            lead="Complete astrology reports, calculated with precision and written in plain words, as a PDF you download and print."
          />
          <div className="mt-12">
            <Suspense fallback={<p className="text-center text-muted-foreground">Loading reports</p>}>
              <ReportTiers />
            </Suspense>
          </div>
          {SITE.free && (
            <p className="mt-8 text-center text-[14px] text-muted-foreground">
              Reports are free while Rashiko is in beta. The prices shown are what each will cost afterwards.
            </p>
          )}
          <p className="mt-3 text-center">
            <Link href="/reports" className="text-[16px] font-semibold text-[#ffb627] underline-offset-4 hover:underline">
              See all the reports: career, marriage, wealth, dasha and divisional charts →
            </Link>
          </p>
        </div>
      </section>

      <section id="why" className="relative scroll-mt-20 overflow-hidden">
        <Toran />
        <Mandala className="-bottom-40 -left-52 size-[560px] opacity-20 dark:opacity-10" />
        <div className={`${wrap} pt-12 pb-20`}><TrustAndQuestions /></div>
      </section>

      <section className={`${dark} night-sky`}>
        <Diamond className="-top-[7px]" />
        <Mandala className="-top-32 left-1/2 size-[740px] -translate-x-1/2 opacity-20" />
        <div className="relative mx-auto flex w-full max-w-4xl flex-col items-center px-5 py-16 text-center sm:px-8 sm:py-20">
          <LotusMark size={60} className="text-gold" />
          <h2 className="mt-4 font-display text-[2.6rem] leading-[1.05] font-semibold text-balance sm:text-[3.5rem]">Your birth chart is waiting.</h2>
          <p lang="hi" className="mt-2 font-deva text-[1.3rem] text-gold-line">आपकी कुंडली आपका इंतज़ार कर रही है</p>
          <p className="mt-4 max-w-xl text-[17px] leading-relaxed text-ivory/85">
            Enter your date, time and place of birth. It takes about a minute, and your first Kundli is free.
          </p>
          <div className="mt-8 flex flex-wrap items-center justify-center gap-4">
            <Link href="/preview" className="cta">Get my free Kundli</Link>
            <Link href="/panchang" className="cta cta-quiet">Today&rsquo;s Panchang</Link>
          </div>
        </div>
      </section>
    </>
  );
}
