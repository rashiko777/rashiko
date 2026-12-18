"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useRef } from "react";

import { SANSKRIT } from "@/components/horoscope";
import { QuickFind } from "@/components/quick-find";
import { signSlug, sunSign, useMyChart, type MyChart } from "@/lib/me";
import { LIVE_MENU, sectionOf, type MenuItem, type MenuSection } from "@/lib/site-menu";

const link = "text-[15px] font-medium text-ivory transition-colors hover:text-primary-text";

/** With a saved chart, the Horoscope menu starts with the visitor's own two signs. */
function mine(section: MenuSection, me: MyChart | null): MenuItem[] {
  if (section.label !== "Horoscope" || !me) return [];
  const moon = signSlug(me.moonSign);
  return [
    { label: `My rashiphal: ${SANSKRIT[moon]}`, href: `/rashiphal/${moon}`, note: `${me.moonSign} Moon sign, today` },
    { label: `My horoscope: ${sunSign(me)}`, href: `/horoscope/${signSlug(sunSign(me))}`, note: "Western, by Sun sign" },
  ];
}

function Chevron({ className = "" }: { className?: string }) {
  return (
    <svg viewBox="0 0 12 12" width="10" height="10" aria-hidden="true" className={className}>
      <path d="m2 4 4 4 4-4" fill="none" stroke="currentColor" strokeWidth="1.5" />
    </svg>
  );
}

/** The main navigation: a row of menus on wide screens; on small ones a menu button that opens
 * each section as an accordion. "Free Kundli" stays in view at every width. */
export function MainNav() {
  const path = usePathname();
  const me = useMyChart();
  const cta = me ? "My Kundli" : "Get free Kundli";
  const here = sectionOf(path);
  const menu = useRef<HTMLDetailsElement>(null);
  useEffect(() => {
    if (menu.current) menu.current.open = false; // close the mobile menu after navigating
  }, [path]);

  return (
    <>
      <nav aria-label="Main" className="hidden items-center gap-6 lg:flex xl:gap-7">
        {LIVE_MENU.map((section, index) => {
          const active = section === here;
          const items = [...mine(section, me), ...section.items];
          const wide = items.length > 5;
          // the first menus open to the right and the last to the left, so none runs off screen
          const align = index < 2 ? "left-0" : index >= LIVE_MENU.length - 2 ? "right-0" : "left-1/2 -translate-x-1/2";
          return (
            <div key={section.label} className="group relative">
              <Link
                href={section.href}
                aria-haspopup="true"
                aria-current={active ? "true" : undefined}
                className={`${link} relative inline-flex items-center gap-1 py-2 ${active ? "text-primary-text after:absolute after:inset-x-0 after:-bottom-0.5 after:h-0.5 after:bg-gold" : ""}`}
              >
                {section.label}
                <Chevron className="mt-0.5 opacity-70" />
              </Link>
              <div className={`invisible absolute top-full z-30 pt-3 opacity-0 transition-opacity group-focus-within:visible group-focus-within:opacity-100 group-hover:visible group-hover:opacity-100 ${align}`}>
                <ul className={`grid gap-0.5 rounded-lg border border-gold/30 bg-surface p-2 shadow-2xl shadow-black/40 ${wide ? "w-[36rem] grid-cols-2" : "w-72"}`}>
                  {items.map((item) => (
                    <li key={item.href}>
                      <Link
                        href={item.href}
                        aria-current={item.href === path ? "page" : undefined}
                        className="block rounded-md px-3 py-2 hover:bg-deep aria-[current=page]:bg-deep"
                      >
                        <span className="block font-semibold text-ivory">{item.label}</span>
                        <span className="block text-sm text-ivory/60">{item.note}</span>
                      </Link>
                    </li>
                  ))}
                </ul>
              </div>
            </div>
          );
        })}
      </nav>

      <div className="flex items-center gap-1.5 sm:gap-3">
        <QuickFind />
        <Link
          href="/preview"
          className="rounded-md bg-gold px-2.5 py-2 text-[14px] font-semibold whitespace-nowrap text-void transition-colors hover:bg-[#ffb627] sm:px-5 sm:py-2.5 sm:text-[15px]"
        >
          <span className="sm:hidden">{me ? "My Kundli" : "Free Kundli"}</span>
          <span className="hidden sm:inline">{cta}</span>
        </Link>
        <details ref={menu} className="group/menu relative lg:hidden">
          <summary
            className="flex h-11 w-11 cursor-pointer list-none items-center justify-center rounded-md border border-gold/40 text-primary-text [&::-webkit-details-marker]:hidden"
            aria-label="Menu"
          >
            <svg viewBox="0 0 24 24" width="22" height="22" aria-hidden="true" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round">
              <path d="M4 7h16M4 12h16M4 17h16" className="group-open/menu:hidden" />
              <path d="M6 6l12 12M18 6 6 18" className="hidden group-open/menu:block" />
            </svg>
          </summary>
          <div className="absolute top-full right-0 z-30 mt-3 max-h-[calc(100dvh-6rem)] w-[min(22rem,calc(100vw-2rem))] overflow-y-auto overscroll-contain rounded-lg border border-gold/30 bg-surface p-2 shadow-2xl shadow-black/50">
            <ul className="divide-y divide-rule">
              {LIVE_MENU.map((section) => (
                <li key={section.label}>
                  {/* each section opens on its own; the one you are in starts open */}
                  <details className="group/section" open={section === here}>
                    <summary className="flex min-h-12 cursor-pointer list-none items-center justify-between rounded-md px-3 text-[16px] font-semibold text-ivory [&::-webkit-details-marker]:hidden">
                      <span className={section === here ? "text-primary-text" : undefined}>{section.label}</span>
                      <Chevron className="text-primary-text transition-transform group-open/section:rotate-180" />
                    </summary>
                    <ul className="pb-2">
                      {[...mine(section, me), ...section.items].map((item) => (
                        <li key={item.href}>
                          <Link
                            href={item.href}
                            aria-current={item.href === path ? "page" : undefined}
                            className="block rounded-md px-3 py-2 pl-5 hover:bg-deep aria-[current=page]:bg-deep"
                          >
                            <span className="block text-ivory">{item.label}</span>
                            <span className="block text-[13px] text-ivory/55">{item.note}</span>
                          </Link>
                        </li>
                      ))}
                    </ul>
                  </details>
                </li>
              ))}
            </ul>
          </div>
        </details>
      </div>
    </>
  );
}
