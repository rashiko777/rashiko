"use client";

import { CalendarDays, Heart, Sparkle, type LucideIcon } from "lucide-react";
import Link from "next/link";
import { useEffect, useState, type ReactNode } from "react";

import { SANSKRIT, SLUGS } from "@/components/horoscope";
import { HerePicker, useHerePlace } from "@/components/here-picker";
import { api } from "@/lib/api/client";
import { signSlug, useMyChart } from "@/lib/me";
import type { Panchang } from "@/lib/server-api";
import { cn } from "@/lib/utils";

/** The rashis in Devanagari, by English slug. */
const DEVANAGARI: Record<string, string> = {
  aries: "मेष", taurus: "वृषभ", gemini: "मिथुन", cancer: "कर्क", leo: "सिंह", virgo: "कन्या",
  libra: "तुला", scorpio: "वृश्चिक", sagittarius: "धनु", capricorn: "मकर", aquarius: "कुम्भ", pisces: "मीन",
};

const more = "mt-auto pt-6 font-semibold text-primary-text underline-offset-4 hover:underline";

function Card({ icon: Icon, title, hindi, children }: { icon: LucideIcon; title: string; hindi: string; children: ReactNode }) {
  return (
    <section className="flex flex-col rounded-[20px] border border-gold-line bg-card p-5 shadow-[0_20px_45px_-25px_rgb(138_63_5/0.4)] sm:p-7">
      <div className="flex items-center gap-4">
        <span className="flex size-11 shrink-0 items-center justify-center rounded-full bg-secondary text-primary-text"><Icon aria-hidden className="size-5" /></span>
        <div>
          <h3 className="font-display text-[1.75rem] leading-none font-semibold">{title}</h3>
          <p lang="hi" className="mt-1 font-deva text-[15px] text-primary-text">{hindi}</p>
        </div>
      </div>
      {children}
    </section>
  );
}

/** Today's panchang for the visitor's town (Ujjain until they choose). */
function TodayPanchang({ initial, initialId }: { initial: Panchang | null; initialId: number }) {
  const here = useHerePlace();
  const [loaded, setLoaded] = useState<{ id: number; day: Panchang | null } | null>(null);
  useEffect(() => {
    if (here.geonames_id === initialId) return;
    let stop = false;
    void api.GET("/api/panchang", { params: { query: { geonames_id: here.geonames_id } } }).then(({ data }) => {
      if (!stop) setLoaded({ id: here.geonames_id, day: data ?? null });
    });
    return () => {
      stop = true;
    };
  }, [here.geonames_id, initialId]);

  const own = here.geonames_id === initialId;
  const day = own ? initial : loaded?.id === here.geonames_id ? loaded.day : null;
  const waiting = !own && loaded?.id !== here.geonames_id;
  return (
    <Card icon={CalendarDays} title="Today’s Panchang" hindi="आज का पंचांग">
      <div className="mt-4 flex flex-wrap items-center gap-3 text-[14px] text-muted-foreground">
        <HerePicker /> {day?.date_label}
      </div>
      {day ? (
        <>
          <div className="mt-4 rounded-xl border border-kumkum/35 bg-kumkum/8 px-4 py-3">
            <p className="text-[13px] font-bold tracking-[0.1em] text-kumkum uppercase">Rahu Kaal</p>
            <p className="font-display text-[1.5rem] leading-tight font-semibold">{day.rahu_kaal.start} to {day.rahu_kaal.end}</p>
            <p className="text-[13px] text-muted-foreground">Traditionally avoided for starting new work.</p>
          </div>
          <dl className="mt-5 grid grid-cols-2 gap-x-5">
            {[
              ["Tithi", day.tithi[0]?.name],
              ["Nakshatra", day.nakshatra[0]?.name],
              ["Yoga", day.yoga[0]?.name],
              ["Karana", day.karana[0]?.name],
              ["Sunrise", day.sunrise],
              ["Sunset", day.sunset],
            ].map(([term, value]) => (
              <div key={term} className="border-t border-border py-2.5">
                <dt className="text-[12px] font-bold tracking-[0.1em] text-primary-text uppercase">{term}</dt>
                <dd className="font-display text-[1.35rem] leading-tight font-semibold">{value}</dd>
              </div>
            ))}
          </dl>
        </>
      ) : (
        <p className="mt-6 text-muted-foreground" aria-live="polite">
          {waiting ? "Working out the day" : "The panchang is unavailable at the moment. Please try again shortly."}
        </p>
      )}
      <Link href="/panchang" className={more}>Open full Panchang →</Link>
    </Card>
  );
}

function PickRashi() {
  const me = useMyChart();
  const mine = me ? signSlug(me.moonSign) : null;
  return (
    <Card icon={Sparkle} title="Daily horoscope" hindi="राशिफल">
      <p className="mt-5 text-[15px] leading-relaxed text-muted-foreground">
        {mine ? "Your Moon sign is marked. Pick any rashi to read today’s outlook." : "Pick your Moon sign (rashi) to read today’s outlook. Not sure of it? Your free Kundli shows it."}
      </p>
      <ul className="mt-5 grid grid-cols-3 gap-2">
        {SLUGS.map((slug) => (
          <li key={slug}>
            <Link
              href={`/rashiphal/${slug}`}
              aria-label={`${SANSKRIT[slug]} (${slug[0].toUpperCase()}${slug.slice(1)})${mine === slug ? ", your Moon sign" : ""}`}
              className={cn(
                "flex h-[58px] flex-col items-center justify-center rounded-[10px] border transition-colors",
                mine === slug ? "border-gold bg-gold text-void" : "border-input bg-background hover:border-gold hover:bg-secondary",
              )}
            >
              <span lang="hi" className="font-deva text-[17px] leading-tight">{DEVANAGARI[slug]}</span>
              <span className="text-[12px] capitalize">{slug}</span>
            </Link>
          </li>
        ))}
      </ul>
      <Link href="/rashiphal" className={more}>Read today&rsquo;s rashiphal →</Link>
    </Card>
  );
}

function Matching() {
  return (
    <Card icon={Heart} title="Kundli matching" hindi="कुंडली मिलान">
      <p className="mt-5 text-[15px] leading-relaxed text-muted-foreground">
        Compare two charts across all eight kootas, 36 points in all, with Nadi, Bhakoot and Manglik explained calmly.
      </p>
      <ul className="mt-5 grid gap-px overflow-hidden rounded-xl border border-border bg-border">
        {[["Nadi", 8], ["Bhakoot", 7], ["Gana", 6], ["Graha Maitri", 5], ["Yoni", 4], ["Tara", 3], ["Vashya", 2], ["Varna", 1]].map(([name, points]) => (
          <li key={name} className="flex items-center gap-3 bg-card px-3.5 py-1.5 text-[14px]">
            <span className="w-24 shrink-0">{name}</span>
            <span aria-hidden className="h-1.5 flex-1 overflow-hidden rounded-full bg-secondary">
              <span className="block h-full rounded-full bg-gold" style={{ width: `${(Number(points) / 8) * 100}%` }} />
            </span>
            <span className="w-14 text-right text-muted-foreground tabular-nums">{points} {points === 1 ? "point" : "points"}</span>
          </li>
        ))}
      </ul>
      <Link href="/milan" className="cta mt-6">Check the match</Link>
      <Link href="/reports/kundli-milan" className={more}>About the detailed report →</Link>
    </Card>
  );
}

/** The three tools people come back for. */
export function FreeTools({ panchang, panchangPlace }: { panchang: Panchang | null; panchangPlace: number }) {
  return (
    <div className="mt-10 grid gap-6 md:grid-cols-2 lg:grid-cols-[1.1fr_1fr_1fr]">
      <TodayPanchang initial={panchang} initialId={panchangPlace} />
      <PickRashi />
      <Matching />
    </div>
  );
}
