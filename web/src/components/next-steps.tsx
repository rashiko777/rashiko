"use client";

import Link from "next/link";

import { placeName, signSlug, useMyChart, type MyChart } from "@/lib/me";
import { SITE } from "@/lib/site";

export type Step = "chart" | "today" | "report" | "panchang" | "milan";

interface Item {
  key: Step;
  title: string;
  text: string;
  href: string;
}

/** Where to go next, in the order of the journey; personal when a chart is remembered. */
export function steps(me: MyChart | null): Item[] {
  const place = (me ? placeName(me.place) : null);
  return [
    me
      ? { key: "chart", title: "My Kundali", text: `${me.moonSign} Moon, ${me.lagna} Lagna, ${me.moonNakshatra} nakshatra.`, href: "/preview" }
      : { key: "chart", title: "Generate My Free Kundali", text: "Moon sign, nakshatra, Lagna and the dasha you are in, in under a minute.", href: "/preview" },
    me
      ? { key: "today", title: `Today for ${me.moonSign} Moon`, text: "Your day from where the planets are, counted from your Moon sign.", href: `/rashiphal/${signSlug(me.moonSign)}` }
      : { key: "today", title: "Today's rashiphal", text: "The day for each Moon sign, from where the planets actually are.", href: "/rashiphal" },
    {
      key: "report",
      title: "The Detailed Horoscope",
      text: SITE.free
        ? "About 110 pages: every chart, your dashas with dates and readings on every area of life. Free during beta."
        : "About 110 pages: every chart, your dashas with dates and readings on every area of life.",
      href: "/order?product=janma-kundli",
    },
    {
      key: "panchang",
      title: place ? `Panchang for ${place}` : "Panchang for your city",
      text: "Tithi, nakshatra, sunrise and Rahu Kaal for the day.",
      href: "/panchang",
    },
    { key: "milan", title: "Kundali milan", text: "The guna milan of two charts out of 36, with the doshas explained.", href: "/milan" },
  ];
}

/** The end of a page: three places to go next, never a dead end. */
export function NextSteps({ from, title = "Where next" }: { from: Step; title?: string }) {
  const me = useMyChart();
  const items = steps(me).filter((s) => s.key !== from).slice(0, 3);
  return (
    <nav aria-labelledby="next-steps" className="mt-16 border-t border-rule pt-10">
      <h2 id="next-steps" className="font-display text-3xl font-bold">{title}</h2>
      <ul className="mt-6 grid grid-cols-1 gap-4 md:grid-cols-3">
        {items.map((item) => (
          <li key={item.key}>
            <Link
              href={item.href}
              className="group flex h-full flex-col rounded-xl border border-gold-soft bg-surface/70 p-5 transition-colors hover:border-gold hover:bg-surface"
            >
              <span className="font-display text-[1.45rem] leading-tight font-bold text-ink group-hover:underline group-hover:decoration-gold group-hover:underline-offset-4">
                {item.title}
              </span>
              <span className="mt-2 text-[15px] leading-relaxed text-slate">{item.text}</span>
            </Link>
          </li>
        ))}
      </ul>
    </nav>
  );
}
