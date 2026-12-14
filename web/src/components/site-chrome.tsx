import Link from "next/link";

import { LotusMark } from "@/components/art";
import { MainNav } from "@/components/main-nav";
import { ThemeSwitch } from "@/components/theme";
import { SITE } from "@/lib/site";

export function Logo({ small = false }: { small?: boolean }) {
  return (
    <Link href="/" className="group flex shrink-0 items-center gap-2 text-ivory sm:gap-2.5" aria-label="Rashiko home">
      <LotusMark size={small ? 30 : 38} className="h-[30px] w-[30px] text-gold sm:h-auto sm:w-auto" />
      {/* in the header on a phone: the name only, so the menu button keeps its place */}
      <span className={`flex flex-col leading-none ${small ? "" : "max-[359px]:hidden"}`}>
        <span className={`flex gap-1 sm:flex-row sm:items-center sm:gap-2 ${small ? "flex-row items-center" : "flex-col items-start"}`}>
          <span className={`font-logo text-ivory ${small ? "text-xl tracking-[0.08em]" : "text-[1.15rem] tracking-[0.04em] sm:text-[1.6rem] sm:tracking-[0.08em]"}`}>RASHIKO</span>
          {SITE.free && (
            <span
              className="rounded-full border border-gold/50 bg-gold/10 px-1.5 py-px font-sans text-[0.55rem] leading-[1.3] font-semibold tracking-normal text-primary-text sm:text-[0.66rem]"
              title="Rashiko is in beta: free while we check every report"
            >
              Beta
            </span>
          )}
        </span>
        <span className={`mt-1 text-[0.62rem] tracking-[0.32em] text-gold/90 ${small ? "" : "hidden sm:block"}`}>VEDIC ASTROLOGY</span>
      </span>
    </Link>
  );
}

export function SiteHeader() {
  return (
    <header className="sticky top-0 z-40 mb-6 border-b border-border bg-background/80 backdrop-blur-xl supports-[backdrop-filter]:bg-background/70" style={{ viewTransitionName: "site-header" }}>
      <div className="mx-auto flex w-full max-w-7xl items-center justify-between gap-3 px-4 py-3 sm:gap-6 sm:px-8 sm:py-3.5">
        <Logo />
        <MainNav />
      </div>
    </header>
  );
}

export function SiteFooter() {
  return (
    <footer className="mt-24 border-t border-border bg-muted/50 text-muted-foreground">
      <div className="mx-auto grid w-full max-w-7xl gap-10 px-5 py-12 text-sm sm:px-8 md:grid-cols-[1.4fr_1fr_1fr]">
        <div className="max-w-md space-y-3">
          <Logo small />
          <p className="pt-2">
            Reports are calculations made with classical Vedic (Parashari) methods, offered for
            guidance and interest. They are not medical, legal, financial or psychological advice.
          </p>
          <p>
            {SITE.free && "Free during beta. "}Rashiko is open source under the{" "}
            <a href={SITE.sourceUrl} className="underline underline-offset-4 hover:text-gold">GNU AGPL v3</a>
            ; it uses the Swiss Ephemeris under the same licence. Place data © GeoNames, CC BY 4.0.
          </p>
          <ThemeSwitch className="mt-2" />
        </div>
        <nav aria-label="Free tools and reports" className="flex flex-col gap-2.5">
          <p className="mb-1 font-display text-lg text-gold">Free tools and reports</p>
          <Link href="/preview" className="hover:text-gold">Free Janma Kundali</Link>
          <Link href="/rashiphal" className="hover:text-gold">Daily rashiphal (Vedic)</Link>
          <Link href="/horoscope" className="hover:text-gold">Daily horoscope (Western)</Link>
          <Link href="/panchang" className="hover:text-gold">Panchang and Rahu Kaal</Link>
          <Link href="/milan" className="hover:text-gold">Guna milan</Link>
          <Link href="/order?product=janma-kundli" className="hover:text-gold">Detailed Horoscope</Link>
          <Link href="/order?product=brihat-kundli" className="hover:text-gold">Brihat Kundali</Link>
          <Link href="/#start" className="hover:text-gold">How it works</Link>
        </nav>
        <nav aria-label="Footer" className="flex flex-col gap-2.5">
          <p className="mb-1 font-display text-lg text-gold">Rashiko</p>
          <Link href="/privacy" className="hover:text-gold">Privacy policy</Link>
          <Link href="/terms" className="hover:text-gold">Terms</Link>
          {!SITE.free && <Link href="/refunds" className="hover:text-gold">Refunds</Link>}
          <Link href="/contact" className="hover:text-gold">Contact us</Link>
          <Link href="/delete-my-data" className="hover:text-gold">Delete my data</Link>
          <Link href="/credits" className="hover:text-gold">Credits</Link>
          <a href={SITE.sourceUrl} className="hover:text-gold">Source code</a>
        </nav>
      </div>
    </footer>
  );
}
