"use client";

import Link from "next/link";

import { signSlug, useMyChart } from "@/lib/me";

/** Under every horoscope: the visitor's own chart, or the way to find it. */
export function PersonalCta({ slug }: { slug?: string }) {
  const me = useMyChart();
  const mine = me ? signSlug(me.moonSign) : null;
  const box = "on-dark flex flex-col items-start gap-4 rounded-2xl bg-surface p-6 text-ivory sm:flex-row sm:items-center sm:justify-between sm:p-8";
  const button = "shrink-0 rounded-md bg-gold px-6 py-3 font-semibold text-void hover:bg-[#f7ab60]";

  if (me && mine) {
    const here = slug === mine;
    return (
      <div className={box}>
        <div>
          <p className="font-display text-2xl font-bold text-ivory">
            {here ? "This is your Moon sign" : `Your Moon sign is ${me.moonSign}`}
          </p>
          <p className="mt-1 max-w-xl text-ivory/75">
            {me.dasha
              ? `You are in ${me.dasha.mahadasha} mahadasha, ${me.dasha.antardasha} antardasha, until ${me.dasha.until}. A sign horoscope is the same for everyone with your Moon sign; your own chart and dasha say more.`
              : "A sign horoscope is the same for everyone with your Moon sign; your own chart says more."}
          </p>
        </div>
        <Link href={here ? "/order?product=janma-kundli" : `/rashiphal/${mine}`} className={button}>
          {here ? "Get my Detailed Horoscope" : `Today for ${me.moonSign} Moon`}
        </Link>
      </div>
    );
  }
  return (
    <div className={box}>
      <div>
        <p className="font-display text-2xl font-bold text-ivory">Not sure of your Moon sign?</p>
        <p className="mt-1 max-w-xl text-ivory/75">
          A sign horoscope is the same for everyone with that sign. Your free Janma Kundali shows your own Moon
          sign, nakshatra and the dasha you are in now, in under a minute.
        </p>
      </div>
      <Link href="/preview" className={button}>
        Generate My Free Kundali
      </Link>
    </div>
  );
}
