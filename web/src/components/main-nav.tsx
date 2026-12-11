"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useRef } from "react";

import { useMyChart } from "@/lib/me";

interface Item {
  label: string;
  href: string;
  /** Pages under this item, shown in its menu. */
  children?: { label: string; href: string; note: string }[];
  /** Paths that mark this item as the current page. */
  current?: (path: string) => boolean;
}

const REPORTS = [
  { label: "Janma Kundli", href: "/order?product=janma-kundli", note: "About 110 pages: every chart, dashas and readings" },
  { label: "Brihat Kundli", href: "/order?product=brihat-kundli", note: "Over 200 pages: everything, year by year" },
  { label: "Compare the reports", href: "/#reports", note: "What each one contains" },
];

const RASHIPHAL = [
  { label: "Vedic Moon sign (rashiphal)", href: "/rashiphal", note: "Chandra gochara, sidereal zodiac" },
  { label: "Western Sun sign", href: "/horoscope", note: "Tropical zodiac, solar houses and aspects" },
];

const ITEMS: Item[] = [
  { label: "Free chart", href: "/preview", current: (p) => p === "/preview" },
  {
    label: "Rashiphal", href: "/rashiphal", children: RASHIPHAL,
    current: (p) => p.startsWith("/rashiphal") || p.startsWith("/horoscope"),
  },
  { label: "Panchang", href: "/panchang", current: (p) => p === "/panchang" },
  { label: "Milan", href: "/milan", current: (p) => p === "/milan" },
  { label: "Reports", href: "/#reports", children: REPORTS, current: (p) => p.startsWith("/order") },
];

const link = "text-[15px] text-paper/80 transition-colors hover:text-gold";

/** The main navigation: a row on wide screens, a menu button on small ones. */
export function MainNav() {
  const path = usePathname();
  const me = useMyChart();
  const cta = me ? "My chart" : "See my free chart";
  const menu = useRef<HTMLDetailsElement>(null);
  useEffect(() => {
    if (menu.current) menu.current.open = false; // close the mobile menu after navigating
  }, [path]);

  return (
    <>
      <nav aria-label="Main" className="hidden items-center gap-7 lg:flex">
        {ITEMS.map((item) => {
          const active = item.current?.(path) ?? false;
          const cls = `${link} relative py-2 ${active ? "text-gold after:absolute after:inset-x-0 after:-bottom-0.5 after:h-0.5 after:bg-gold" : ""}`;
          if (!item.children) {
            return (
              <Link key={item.label} href={item.href} className={cls} aria-current={active ? "page" : undefined}>
                {item.label}
              </Link>
            );
          }
          return (
            <div key={item.label} className="group relative">
              <Link href={item.href} className={`${cls} inline-flex items-center gap-1`} aria-haspopup="true">
                {item.label}
                <svg viewBox="0 0 12 12" width="10" height="10" aria-hidden="true" className="mt-0.5 opacity-70">
                  <path d="m2 4 4 4 4-4" fill="none" stroke="currentColor" strokeWidth="1.5" />
                </svg>
              </Link>
              <div className="invisible absolute top-full left-1/2 z-30 w-72 -translate-x-1/2 pt-3 opacity-0 transition-opacity group-focus-within:visible group-focus-within:opacity-100 group-hover:visible group-hover:opacity-100">
                <ul className="rounded-lg border border-gold/30 bg-ink p-2 shadow-2xl shadow-black/40">
                  {item.children.map((child) => (
                    <li key={child.href}>
                      <Link href={child.href} className="block rounded-md px-3 py-2.5 hover:bg-deep">
                        <span className="block font-semibold text-paper">{child.label}</span>
                        <span className="block text-sm text-paper/60">{child.note}</span>
                      </Link>
                    </li>
                  ))}
                </ul>
              </div>
            </div>
          );
        })}
      </nav>

      <div className="flex items-center gap-3">
        <Link
          href="/preview"
          className="hidden rounded-md bg-gold px-5 py-2.5 text-[15px] font-semibold text-ink transition-colors hover:bg-[#e2c25a] sm:inline-block"
        >
          {cta}
        </Link>
        <details ref={menu} className="group relative lg:hidden">
          <summary
            className="flex h-11 w-11 cursor-pointer list-none items-center justify-center rounded-md border border-gold/40 text-gold [&::-webkit-details-marker]:hidden"
            aria-label="Menu"
          >
            <svg viewBox="0 0 24 24" width="22" height="22" aria-hidden="true" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round">
              <path d="M4 7h16M4 12h16M4 17h16" className="group-open:hidden" />
              <path d="M6 6l12 12M18 6 6 18" className="hidden group-open:block" />
            </svg>
          </summary>
          <div className="absolute top-full right-0 z-30 mt-3 max-h-[calc(100vh-6rem)] w-[min(20rem,calc(100vw-2rem))] overflow-y-auto rounded-lg border border-gold/30 bg-ink p-3 shadow-2xl shadow-black/50">
            <ul className="space-y-1">
              {ITEMS.map((item) =>
                item.children ? (
                  <li key={item.label} className="pt-2">
                    <p className="px-3 pb-1 text-xs tracking-wider text-gold/80 uppercase">{item.label}</p>
                    <ul>
                      {item.children.map((child) => (
                        <li key={child.href}><Link href={child.href} className="block rounded-md px-3 py-2.5 text-paper hover:bg-deep">{child.label}</Link></li>
                      ))}
                    </ul>
                  </li>
                ) : (
                  <li key={item.label}><Link href={item.href} className="block rounded-md px-3 py-2.5 text-paper hover:bg-deep">{item.label}</Link></li>
                ),
              )}
            </ul>
            <Link href="/preview" className="mt-3 block rounded-md bg-gold px-4 py-3 text-center font-semibold text-ink">
              {cta}
            </Link>
          </div>
        </details>
      </div>
    </>
  );
}
