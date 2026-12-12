"use client";

import Link from "next/link";

import { SANSKRIT, SLUGS } from "@/components/horoscope";
import { signSlug, sunSign, type MyChart } from "@/lib/me";

const cap = (slug: string) => slug[0].toUpperCase() + slug.slice(1);

/** The visitor's own two signs, or a pointer to find them. */
function Yours({ me }: { me: MyChart | null }) {
  if (!me) {
    return (
      <Link href="/preview" className="block rounded-lg border border-gold/30 bg-gold/[0.06] px-4 py-3 hover:border-gold/60">
        <span className="block font-semibold text-ivory">Which sign is mine?</span>
        <span className="block text-sm text-ivory/60">
          Your free Janma Kundali tells you your Moon sign and Sun sign in a minute, and this menu remembers them.
        </span>
      </Link>
    );
  }
  const moon = signSlug(me.moonSign);
  const sun = signSlug(sunSign(me));
  return (
    <div className="grid gap-2 sm:grid-cols-2">
      <Link href={`/rashiphal/${moon}`} className="block rounded-lg border border-gold/40 bg-gold/[0.08] px-4 py-3 hover:border-gold">
        <span className="block text-[13px] text-gold">My rashiphal</span>
        <span className="block font-semibold text-ivory">{SANSKRIT[moon]} ({cap(moon)}) Moon sign</span>
      </Link>
      <Link href={`/horoscope/${sun}`} className="block rounded-lg border border-gold/40 bg-gold/[0.08] px-4 py-3 hover:border-gold">
        <span className="block text-[13px] text-gold">My horoscope</span>
        <span className="block font-semibold text-ivory">{cap(sun)} Sun sign</span>
      </Link>
    </div>
  );
}

function SignColumn({ title, note, path, vedic }: { title: string; note: string; path: string; vedic: boolean }) {
  return (
    <section aria-label={title}>
      <Link href={path} className="block rounded-md px-2 py-1 hover:bg-deep">
        <span className="block font-semibold text-ivory">{title}</span>
        <span className="block text-sm text-ivory/60">{note}</span>
      </Link>
      <ul className="mt-2 grid grid-cols-3 gap-1">
        {SLUGS.map((slug) => (
          <li key={slug}>
            <Link href={`${path}/${slug}`} className="block rounded-md px-2 py-1.5 text-[14px] leading-tight text-ivory/85 hover:bg-deep hover:text-gold">
              {vedic ? SANSKRIT[slug] : cap(slug)}
              {vedic && <span className="block text-[11px] text-ivory/45">{cap(slug)}</span>}
            </Link>
          </li>
        ))}
      </ul>
    </section>
  );
}

/** The Horoscope menu on wide screens: your signs first, then the two kinds side by side. */
export function HoroscopeMenu({ me }: { me: MyChart | null }) {
  return (
    <div className="w-[min(46rem,calc(100vw-2rem))] rounded-xl border border-gold/30 bg-surface p-4 shadow-2xl shadow-black/50">
      <Yours me={me} />
      <div className="mt-4 grid grid-cols-2 gap-5 border-t border-rule pt-4">
        <SignColumn vedic path="/rashiphal" title="Vedic rashiphal" note="By Moon sign (rashi), as read in India" />
        <SignColumn vedic={false} path="/horoscope" title="Western horoscope" note="By Sun sign, from your birth date" />
      </div>
    </div>
  );
}

/** The same, in the small-screen menu: no sign lists, just the way in. */
export function HoroscopeMenuShort({ me }: { me: MyChart | null }) {
  const row = "block rounded-md px-3 py-2.5 hover:bg-deep";
  return (
    <ul>
      {me ? (
        <>
          <li><Link href={`/rashiphal/${signSlug(me.moonSign)}`} className={row}><span className="text-ivory">My rashiphal</span> <span className="text-sm text-ivory/55">{SANSKRIT[signSlug(me.moonSign)]} Moon sign</span></Link></li>
          <li><Link href={`/horoscope/${signSlug(sunSign(me))}`} className={row}><span className="text-ivory">My horoscope</span> <span className="text-sm text-ivory/55">{sunSign(me)} Sun sign</span></Link></li>
        </>
      ) : (
        <li><Link href="/preview" className={row}><span className="text-ivory">Which sign is mine?</span> <span className="block text-sm text-ivory/55">Find it free in a minute</span></Link></li>
      )}
      <li><Link href="/rashiphal" className={row}><span className="text-ivory">Vedic rashiphal</span> <span className="block text-sm text-ivory/55">By Moon sign, all 12 rashis</span></Link></li>
      <li><Link href="/horoscope" className={row}><span className="text-ivory">Western horoscope</span> <span className="block text-sm text-ivory/55">By Sun sign, all 12 signs</span></Link></li>
    </ul>
  );
}
