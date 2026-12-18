/** The home page's fixed sections: the sample chart, the three steps, trust and questions. */
import { Code2, Heart, Lock, Minus, Plus, ShieldCheck } from "lucide-react";
import Link from "next/link";
import type { ReactNode } from "react";

import { LotusMark } from "@/components/art";
import { SectionTitle } from "@/components/section-title";
import { SITE } from "@/lib/site";
import { cn } from "@/lib/utils";

/** Where each house's sign number and planets go in a North Indian chart drawn 400 wide. */
const HOUSES: readonly [number, number][] = [
  [200, 84], [100, 24], [40, 84], [100, 184], [40, 284], [100, 344],
  [200, 284], [300, 344], [360, 284], [300, 184], [360, 84], [300, 24],
];

/** The sample person's birth chart (house 1 first): fictional, but calculated by Rashiko. */
const SAMPLE: readonly [number, string][] = [
  [11, "Asc Me"], [12, "Su"], [1, ""], [2, ""], [3, "Ju"], [4, "Ke"],
  [5, ""], [6, ""], [7, "Mo"], [8, ""], [9, "Sa"], [10, "Ma Ve Ra"],
];

function SampleChart() {
  return (
    <svg
      viewBox="-2 -2 404 404"
      className="mt-4 h-auto w-full"
      role="img"
      aria-label="A North Indian birth chart: Aquarius rising with Mercury, Sun in Pisces, Jupiter in Gemini, Ketu in Cancer, Moon in Libra, Saturn in Sagittarius, and Mars, Venus and Rahu in Capricorn"
    >
      <path d="M200 0 300 100 200 200 100 100Z" className="fill-[#ffe3ae] dark:fill-[#6b4a16]" />
      <path d="M0 0H400V400H0ZM0 0 400 400M400 0 0 400M200 0 400 200 200 400 0 200Z" fill="none" strokeWidth="2.5" className="stroke-[#b7852a]" />
      {HOUSES.map(([x, y], i) => {
        const [sign, planets] = SAMPLE[i];
        const names = planets.split(" ").filter(Boolean);
        const lines = names.length > 2 ? [names.slice(0, 2).join(" "), names.slice(2).join(" ")] : [names.join(" ")];
        return (
          <g key={sign} textAnchor="middle">
            <text x={x} y={y + 4} fontSize="13" className="fill-[#946313] dark:fill-[#d9b36a]">{sign}</text>
            {lines.map((line, n) => (
              <text key={n} x={x} y={y + 24 + n * 17} fontSize="16" fontWeight="700" className="fill-foreground">{line}</text>
            ))}
          </g>
        );
      })}
    </svg>
  );
}

const SHOWN: readonly [string, string, string][] = [
  ["Lagna (ascendant)", "Aquarius rising", "The sign rising at your birth. It sets the frame for your whole chart."],
  ["Moon sign (rashi)", "Moon in Libra", "Your rashi. It decides your daily horoscope and your match score."],
  ["Nakshatra", "Swati, pada 2", "Your birth star. It guides your name syllables and your dasha."],
  ["Current dasha", "Saturn period, Venus sub-period", "The planetary phase you are living in now, with dates. This one runs to October 2028."],
  ["Planets and yogas", "Every planet, by sign and house", "Where each planet sits, and the classical combinations it forms."],
];

export function WhatYouGet() {
  return (
    <>
      <SectionTitle label="What you get" title="This is what your free Kundli shows." hindi="आपकी कुंडली में आपको क्या मिलेगा" />
      <div className="mt-10 grid items-start gap-x-18 gap-y-10 lg:grid-cols-[minmax(0,520px)_1fr]">
        <figure className="rounded-[20px] border border-gold-line bg-card p-5 shadow-[0_20px_45px_-25px_rgb(138_63_5/0.4)] sm:px-11 sm:pt-5 sm:pb-6">
          <figcaption className="flex flex-wrap items-center justify-between gap-2 text-[13px] text-muted-foreground sm:-mx-6">
            <span className="rounded-full bg-secondary px-3 py-1 font-bold text-primary-text">Sample</span>
            Ananya Rao, 15 March 1990, 6:42 am, Mumbai
          </figcaption>
          <SampleChart />
          <p className="mt-3 text-center text-[13px] text-muted-foreground">A fictional person. Numbers show the sign in each house.</p>
        </figure>
        <div>
          <ol className="grid gap-6">
            {SHOWN.map(([label, value, text], i) => (
              <li key={label} className="flex gap-4">
                <span aria-hidden className="mt-1 flex size-[34px] shrink-0 items-center justify-center rounded-full bg-gold text-[15px] font-bold text-void">{i + 1}</span>
                <div>
                  <p className="text-[13px] font-bold tracking-[0.1em] text-primary-text uppercase">{label}</p>
                  <h3 className="font-display text-[1.65rem] leading-tight font-semibold">{value}</h3>
                  <p className="mt-0.5 text-[15px] leading-relaxed text-muted-foreground">{text}</p>
                </div>
              </li>
            ))}
          </ol>
          <div className="mt-8 flex flex-wrap items-center gap-x-7 gap-y-4">
            <Link href="/preview" className="cta">Get my free Kundli</Link>
            <a href="/samples/detailed-horoscope.pdf" className="font-semibold text-primary-text underline-offset-4 hover:underline">
              See a full sample report →
            </a>
          </div>
          <p className="mt-4 text-[13px] text-muted-foreground">
            {SITE.free ? "Free during beta. " : ""}No sign-up. Want more detail? The Detailed Horoscope adds every divisional chart.
          </p>
        </div>
      </div>
    </>
  );
}

const PANEL = "flex h-[218px] items-center justify-center rounded-[18px] border border-border bg-card";

function StepForm() {
  const box = "rounded-lg border border-input px-3 py-2 text-left text-[13px] text-ivory";
  return (
    <div aria-hidden className="grid w-[230px] grid-cols-2 gap-2.5">
      <span className={box}>15/03/1990</span>
      <span className={box}>06:42 am</span>
      <span className={cn(box, "col-span-2")}>Mumbai, India</span>
      <span className="col-span-2 rounded-lg bg-gradient-to-r from-[#f68b1f] to-[#ffb627] py-2 text-center text-[13px] font-bold text-void">Get my free Kundli</span>
    </div>
  );
}

function StepChart() {
  return (
    <svg viewBox="0 0 168 168" width="168" height="168" aria-hidden="true">
      <path d="M84 1 125 42 84 84 42 42Z" fill="#6b4a16" />
      <path d="M1 1H167V167H1ZM1 1 167 167M167 1 1 167M84 1 167 84 84 167 1 84Z" fill="none" stroke="#e8b44a" strokeWidth="2" />
      {([["Asc", 84, 49], ["Su", 43, 25], ["Ma", 125, 25], ["Ju", 18, 130], ["Mo", 150, 130]] as const).map(([t, x, y]) => (
        <text key={t} x={x} y={y} textAnchor="middle" fontSize="13" fontWeight="700" fill="#fbf1df">{t}</text>
      ))}
    </svg>
  );
}

function StepReport() {
  return (
    <div aria-hidden className="relative h-[156px] w-[150px]">
      <span className="absolute top-2 right-2 h-[138px] w-[104px] rotate-6 rounded-md bg-[#cbbda6]" />
      <span className="absolute top-0 left-0 flex h-[154px] w-[114px] flex-col items-center justify-center rounded-md border border-gold-line bg-background text-center">
        <LotusMark size={38} className="text-gold" />
        <span className="mt-1.5 font-logo text-[13px] font-semibold tracking-[0.14em] text-ivory">RASHIKO</span>
        <span className="mt-2 font-display text-[15px] leading-tight font-semibold text-ivory">Detailed<br />Horoscope</span>
      </span>
      <span className="absolute -right-1 -bottom-1 rounded-md bg-gold px-2 py-1 text-[12px] font-bold text-void">PDF</span>
    </div>
  );
}

const STEPS: readonly [string, string, string, ReactNode][] = [
  ["Enter your birth details", "Date, time and place of birth. We find the coordinates and time zone for you.", "Free", <StepForm key="f" />],
  ["See your free Kundli", "Your chart, Moon sign, nakshatra and current dasha appear in about a minute.", "Free", <StepChart key="c" />],
  ["Get a full report", "Want more detail? Choose a report and download it as a PDF to keep and print.", "Optional", <StepReport key="r" />],
];

export function HowItWorks() {
  return (
    <>
      <SectionTitle label="How it works" title="From birth details to your report, in three steps." hindi="तीन आसान चरणों में आपकी कुंडली" />
      <ol className="relative mt-10 grid gap-10 md:grid-cols-3 md:gap-11">
        <span aria-hidden className="absolute top-5 right-[17%] left-[17%] hidden border-t-2 border-dashed border-input md:block" />
        {STEPS.map(([title, text, tag, picture], i) => (
          <li key={title} className="relative text-center">
            <span className="mx-auto flex size-[42px] items-center justify-center rounded-full bg-gold font-display text-[20px] font-semibold text-void ring-8 ring-background">{i + 1}</span>
            <div className={cn(PANEL, "mt-4")}>{picture}</div>
            <p className={cn("mx-auto mt-4 w-fit rounded-full border px-3 py-0.5 text-[13px] font-semibold", i < 2 ? "border-gold/50 text-[#ffb627]" : "border-input text-muted-foreground")}>{tag}</p>
            <h3 className="mt-2 font-display text-[1.75rem] leading-tight font-semibold">{title}</h3>
            <p className="mx-auto mt-2 max-w-[20rem] text-[15px] leading-relaxed text-ivory/85">{text}</p>
          </li>
        ))}
      </ol>
      <div className="mt-10 text-center">
        <Link href="/preview" className="cta">Get my free Kundli</Link>
        <p className="mx-auto mt-4 max-w-2xl text-[14px] leading-relaxed text-muted-foreground">
          Takes about a minute. No sign-up. Not sure of your exact birth time? Use your best guess: the Moon changes sign
          only every two days or so, so your Moon sign is usually still right.
        </p>
      </div>
    </>
  );
}

const REASONS = [
  [ShieldCheck, "Compared with reference software", "Our charts are compared with Jagannatha Hora, the reference software many astrologers use."],
  [Code2, "Open source", "The calculation code is public, so anyone can read how your chart is made."],
  [Lock, "Private by design", "No account is needed to get your free Kundli, and your birth details are never shown to anyone else."],
  [Heart, "Explained with care", "Manglik, Sade Sati and difficult placements are described calmly, without fear."],
] as const;

const QUESTIONS: readonly [string, ReactNode][] = [
  [
    "How accurate does my birth time need to be?",
    "The closer the better. A few minutes can change your Lagna. If you only know the rough time, check the birth certificate or ask a parent. Your Moon sign depends far less on the time, so it is usually right even with a rough one.",
  ],
  [
    "Which system do you use?",
    "The Parashari method of Vedic astrology: the sidereal zodiac with the Lahiri (Chitrapaksha) ayanamsa, whole sign houses counted from your Lagna, and the Vimshottari dasha.",
  ],
  [
    "Can I get my report in Hindi or Marathi?",
    "Not yet. Reports are in English for now, with the traditional Sanskrit names beside the plain words.",
  ],
  [
    "Is my birth data private?",
    <>
      Your free Kundli is calculated when you ask and not stored. For a report, your details are encrypted before they are
      saved, and deleted after {SITE.free ? `${SITE.freeRetentionDays} days` : "a year"}, or at once{" "}
      <Link href="/delete-my-data" className="underline underline-offset-4">if you ask</Link>. Read the{" "}
      <Link href="/privacy" className="underline underline-offset-4">privacy policy</Link>.
    </>,
  ],
  [
    SITE.free ? "What will it cost after beta?" : "What does it cost?",
    <>
      The free Kundli costs nothing.{" "}
      {SITE.free ? "Reports are free while Rashiko is in beta; the price shown on each is what it will cost afterwards. " : ""}
      <Link href="/reports" className="underline underline-offset-4">See every report and its price</Link>.
    </>,
  ],
  [
    "Can astrology predict my future?",
    "No one can promise that. Astrology describes tendencies and timings as tradition reads them. Take it as one perspective to reflect on, not a verdict.",
  ],
];

export function TrustAndQuestions() {
  return (
    <div className="grid gap-x-24 gap-y-16 lg:grid-cols-[minmax(0,0.9fr)_minmax(0,1fr)]">
      <div>
        <SectionTitle align="left" label="Why trust Rashiko" title="Checked, not assumed." hindi="जाँचा-परखा, अनुमान नहीं" />
        <ul className="mt-7 grid gap-6">
          {REASONS.map(([Icon, title, text]) => (
            <li key={title} className="flex gap-4">
              <span className="flex size-11 shrink-0 items-center justify-center rounded-full bg-secondary text-primary-text"><Icon aria-hidden className="size-5" strokeWidth={1.8} /></span>
              <div>
                <h3 className="font-display text-[1.45rem] leading-tight font-semibold">{title}</h3>
                <p className="mt-0.5 max-w-md text-[15px] leading-relaxed text-muted-foreground">{text}</p>
              </div>
            </li>
          ))}
        </ul>
        <ul className="mt-7 flex flex-wrap gap-2">
          {["Swiss Ephemeris", "Lahiri ayanamsa", "Parashari method"].map((t) => (
            <li key={t} className="rounded-full border border-input bg-card px-3.5 py-1 text-[13px]">{t}</li>
          ))}
        </ul>
        <Link href="/how-we-check" className="mt-6 inline-block font-semibold text-primary-text underline-offset-4 hover:underline">See how we check our results →</Link>
      </div>
      <div id="faq" className="scroll-mt-28">
        <SectionTitle align="left" label="Common questions" title="Before you begin." hindi="अक्सर पूछे जाने वाले प्रश्न" />
        <div className="mt-7 grid gap-3">
          {QUESTIONS.map(([question, answer], i) => (
            <details key={question} open={i === 0} className="group rounded-[14px] border border-border bg-card open:border-gold-line open:shadow-[0_16px_35px_-25px_rgb(138_63_5/0.5)]">
              <summary className="flex cursor-pointer list-none items-center justify-between gap-4 px-5 py-3.5 font-display text-[1.3rem] leading-snug font-semibold [&::-webkit-details-marker]:hidden">
                {question}
                <Plus aria-hidden className="size-5 shrink-0 text-primary-text group-open:hidden" />
                <Minus aria-hidden className="hidden size-5 shrink-0 text-primary-text group-open:block" />
              </summary>
              <p className="px-5 pb-5 text-[15px] leading-relaxed text-muted-foreground">{answer}</p>
            </details>
          ))}
        </div>
        <p className="mt-5 text-[13px] text-muted-foreground">
          Astrology is a traditional system of guidance. It is not a substitute for medical, legal or financial advice.
        </p>
      </div>
    </div>
  );
}
