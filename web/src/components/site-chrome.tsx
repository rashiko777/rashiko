import Link from "next/link";

import { SITE } from "@/lib/site";

export function SiteHeader() {
  return (
    <header className="mb-6 border-b-[3px] border-gold bg-ink text-paper">
      <div className="mx-auto flex w-full max-w-6xl items-center justify-between px-6 py-4">
        <Link href="/" className="font-display text-2xl font-bold tracking-tight text-paper">
          Rashiko
        </Link>
        <nav aria-label="Main" className="flex items-center gap-6 text-[15px]">
          <Link href="/preview" className="text-paper/85 hover:text-paper">
            Free chart
          </Link>
          <Link href="/#reports" className="hidden text-paper/85 hover:text-paper sm:inline">
            Reports
          </Link>
          <Link href="/privacy" className="hidden text-paper/85 hover:text-paper sm:inline">
            Privacy
          </Link>
          <Link
            href="/order"
            className="rounded-sm bg-turmeric px-4 py-2 font-semibold text-ink hover:bg-gold"
          >
            {SITE.free ? "Get your Kundli" : "Order"}
          </Link>
        </nav>
      </div>
    </header>
  );
}

export function SiteFooter() {
  return (
    <footer className="mt-24 border-t-[3px] border-gold bg-ink text-paper/80">
      <div className="mx-auto grid w-full max-w-6xl gap-8 px-6 py-10 text-sm sm:grid-cols-[1fr_auto]">
        <div className="max-w-prose space-y-2">
          <p className="font-display text-base font-bold text-gold">Rashiko</p>
          <p>
            Reports are calculations made with classical Vedic (Parashari) methods, offered for
            guidance and interest. They are not medical, legal, financial or psychological advice.
          </p>
          <p>Place data © GeoNames, CC BY 4.0.</p>
          <p>
            {SITE.free && "Free and non-commercial. "}Rashiko is open source under the{" "}
            <a href={SITE.sourceUrl} className="underline underline-offset-4 hover:text-paper">GNU AGPL v3</a>
            ; it uses the Swiss Ephemeris under the same licence.
          </p>
        </div>
        <nav aria-label="Footer" className="flex flex-col gap-2 sm:items-end">
          <Link href="/privacy" className="hover:text-paper">Privacy policy</Link>
          <Link href="/terms" className="hover:text-paper">Terms</Link>
          {!SITE.free && <Link href="/refunds" className="hover:text-paper">Refunds</Link>}
          <Link href="/contact" className="hover:text-paper">Contact us</Link>
          <Link href="/delete-my-data" className="hover:text-paper">Delete my data</Link>
          <Link href="/credits" className="hover:text-paper">Credits</Link>
          <a href={SITE.sourceUrl} className="hover:text-paper">Source code</a>
        </nav>
      </div>
    </footer>
  );
}
