import Link from "next/link";
import type { ReactNode } from "react";

import { LotusMark, Toran } from "@/components/art";
import { MainNav } from "@/components/main-nav";
import { ThemeSwitch } from "@/components/theme";
import { SITE } from "@/lib/site";

export function Logo({ footer = false }: { footer?: boolean }) {
  return (
    <Link href="/" className="flex shrink-0 items-center gap-2 text-ivory sm:gap-3" aria-label="Rashiko home">
      <LotusMark size={46} className="h-auto w-7 text-gold sm:w-[46px]" />
      {/* in the header on a phone: the name only, so the menu button keeps its place */}
      <span className={footer ? "flex flex-col" : "flex flex-col max-[359px]:hidden"}>
        <span className={footer ? "flex items-center gap-3" : "flex flex-col items-start gap-0.5 sm:flex-row sm:items-center sm:gap-3"}>
          <span className={`font-logo leading-none font-semibold tracking-[0.08em] sm:tracking-[0.16em] ${footer ? "text-[1.6rem]" : "text-[1.1rem] sm:text-[1.6rem]"}`}>RASHIKO</span>
          {SITE.free && !footer && (
            <span
              className="rounded-full bg-secondary px-1.5 py-px text-[0.58rem] leading-[1.4] font-bold text-primary-text sm:px-2.5 sm:py-0.5 sm:text-[0.7rem]"
              title="Rashiko is in beta: free while we check every report"
            >
              Beta
            </span>
          )}
        </span>
        <span className={`mt-1 text-[0.62rem] font-medium tracking-[0.3em] text-primary-text ${footer ? "" : "hidden sm:block"}`}>VEDIC ASTROLOGY</span>
      </span>
    </Link>
  );
}

export function SiteHeader() {
  return (
    <header className="sticky top-0 z-40 mb-6 border-b-4 border-gold-line bg-background" style={{ viewTransitionName: "site-header" }}>
      <div className="mx-auto flex w-full max-w-7xl items-center justify-between gap-3 px-4 py-2.5 sm:gap-6 sm:px-8 sm:py-3.5">
        <Logo />
        <MainNav />
      </div>
    </header>
  );
}

function Column({ title, children }: { title: string; children: ReactNode }) {
  return (
    <nav aria-label={title} className="flex flex-col items-start gap-2.5 text-[15px] text-ivory/90 [&_a:hover]:text-[#ffb627]">
      <p className="mb-1 text-[13px] font-bold tracking-[0.14em] text-gold-line uppercase">{title}</p>
      {children}
    </nav>
  );
}

const SHARE = `https://wa.me/?text=${encodeURIComponent(`Free Vedic Kundli, calculated precisely and explained simply: ${SITE.url}`)}`;

export function SiteFooter() {
  return (
    <footer className="on-dark bg-[#0d0504] text-ivory">
      <Toran />
      <div className="mx-auto w-full max-w-7xl px-5 pt-10 pb-8 sm:px-8">
        <div className="grid grid-cols-2 gap-x-8 gap-y-10 lg:grid-cols-[1.7fr_1fr_1fr_1fr]">
          <div className="col-span-2 flex max-w-sm flex-col items-start gap-4 lg:col-span-1">
            <Logo footer />
            <p className="text-[15px] leading-relaxed text-muted-foreground">Vedic birth charts, calculated precisely and explained in plain words.</p>
            <a href={SHARE} className="font-semibold text-[#ffb627] underline-offset-4 hover:underline">Share Rashiko on WhatsApp →</a>
            <ThemeSwitch />
          </div>
          <Column title="Free tools">
            <Link href="/preview">Free Kundli</Link>
            <Link href="/rashiphal">Daily rashiphal</Link>
            <Link href="/horoscope">Western horoscope</Link>
            <Link href="/panchang">Panchang and Rahu Kaal</Link>
            <Link href="/milan">Kundli matching</Link>
          </Column>
          <Column title="Reports">
            <Link href="/reports/janma-kundli">Detailed Horoscope</Link>
            <Link href="/reports/brihat-kundli">Brihat Kundli</Link>
            <Link href="/reports/comprehensive-horoscope">Comprehensive Horoscope</Link>
            <Link href="/reports">All reports</Link>
            <a href="/samples/detailed-horoscope.pdf">Sample report (PDF)</a>
          </Column>
          <Column title="Rashiko">
            <Link href="/how-we-check">How we check</Link>
            <Link href="/#faq">Common questions</Link>
            <a href={SITE.sourceUrl}>Source code</a>
            <Link href="/contact">Contact</Link>
            <Link href="/delete-my-data">Delete my data</Link>
          </Column>
        </div>
        <div className="mt-10 flex flex-wrap items-start justify-between gap-x-10 gap-y-4 border-t border-border pt-5 text-[13px] leading-relaxed text-muted-foreground">
          <p className="max-w-3xl">
            © 2026 Rashiko. Astrology is traditional guidance, not a substitute for medical, legal, financial or psychological
            advice. Open source under the{" "}
            <a href={SITE.sourceUrl} className="underline underline-offset-4 hover:text-gold">GNU AGPL v3</a>, with the Swiss
            Ephemeris under the same licence. Place data © GeoNames, CC BY 4.0.
          </p>
          <nav aria-label="Legal" className="flex flex-wrap gap-x-5 gap-y-2 [&_a:hover]:text-gold">
            <Link href="/privacy">Privacy</Link>
            <Link href="/terms">Terms</Link>
            {!SITE.free && <Link href="/refunds">Refunds</Link>}
            <Link href="/credits">Credits</Link>
          </nav>
        </div>
      </div>
    </footer>
  );
}
