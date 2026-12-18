"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";

import { Corners } from "@/components/art";
import { TONE_DOT } from "@/components/horoscope";
import { vedicName } from "@/components/my-sign";
import { HerePicker, useHerePlace } from "@/components/here-picker";
import { PlaceSearch } from "@/components/place-search";
import { BodyReadout } from "@/components/sky-instrument";
import { SkySphere } from "@/components/sky-sphere";
import { api, isApiError, type Place } from "@/lib/api/client";
import type { components } from "@/lib/api/schema";
import { DEFAULT_PLACE } from "@/lib/here";
import { placeName, signSlug, useMyChart } from "@/lib/me";
import { stashPreview } from "@/lib/preview-handoff";
import type { Horoscope } from "@/lib/server-api";
import { SITE } from "@/lib/site";

type Sky = components["schemas"]["SkyNow"];

const link = "font-semibold text-[#ffb627] underline-offset-4 hover:underline";
const input =
  "h-[46px] w-full min-w-0 rounded-[10px] border border-input bg-secondary px-2 text-[15px] sm:px-3.5 sm:text-base text-ivory focus:border-gold focus:outline-none focus:ring-2 focus:ring-gold/50";

/** The sky now over the visitor's town (Ujjain until they choose), refreshed every two minutes:
 * the Lagna moves a degree every four minutes or so, so the wheel visibly turns. */
function useLiveSky(initial: Sky | null): Sky | null {
  const here = useHerePlace();
  const [live, setLive] = useState<{ id: number; sky: Sky } | null>(null);
  useEffect(() => {
    let stop = false;
    const id = here.geonames_id;
    const load = async () => {
      const { data } = await api.GET("/api/sky", {
        params: { query: id === DEFAULT_PLACE.geonames_id ? {} : { geonames_id: id } },
      });
      if (!stop && data) setLive({ id, sky: data });
    };
    if (id !== DEFAULT_PLACE.geonames_id) void load();
    const timer = setInterval(load, 120_000);
    return () => {
      stop = true;
      clearInterval(timer);
    };
  }, [here.geonames_id]);
  return live?.id === here.geonames_id ? live.sky : initial;
}

/** Birth details in, then straight to the free Kundli page with the chart already made. */
function BirthForm() {
  const router = useRouter();
  const [birthDate, setBirthDate] = useState("");
  const [birthTime, setBirthTime] = useState("");
  const [place, setPlace] = useState<Place | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function submit(event: React.FormEvent) {
    event.preventDefault();
    if (!birthDate || !birthTime || !place) {
      setError("Enter the date, time and place of birth.");
      return;
    }
    setBusy(true);
    setError("");
    const request = {
      birth_date: birthDate,
      birth_time: birthTime,
      geonames_id: place.geonames_id,
      chart_style: "north" as const,
    };
    const { data, error: failure } = await api.POST("/api/preview", { body: request });
    if (data) {
      stashPreview({ request: { ...request, place }, preview: data });
      router.push("/preview");
      return; // stays busy until the next page opens
    }
    setBusy(false);
    setError(
      isApiError(failure)
        ? failure.error.code === "ambiguous_local_time"
          ? "That time happened twice on that day (clocks moved back). Use the Free Kundli page to choose which."
          : failure.error.code === "invalid_request" ? "Check the date and time of birth." : failure.error.message
        : "We could not reach Rashiko. Check your connection and try again.",
    );
  }

  return (
    <form onSubmit={submit} noValidate className="grid grid-cols-2 gap-3 rounded-2xl border border-input bg-card p-4 sm:gap-3.5 sm:p-5">
      <label className="grid min-w-0 gap-1.5 text-[13px] font-medium text-muted-foreground">
        Date of birth
        <input type="date" required min="1800-01-01" value={birthDate} onChange={(e) => setBirthDate(e.target.value)} className={input} />
      </label>
      <label className="grid min-w-0 gap-1.5 text-[13px] font-medium text-muted-foreground">
        Time of birth
        <input type="time" required value={birthTime} onChange={(e) => setBirthTime(e.target.value)} className={input} />
      </label>
      <div className="grid gap-1.5 text-[13px] font-medium text-muted-foreground col-span-2">
        <label htmlFor="hero-place">Place of birth</label>
        <PlaceSearch id="hero-place" value={place} onChange={setPlace} className={input} />
      </div>
      {error && <p role="alert" className="text-[15px] text-kumkum col-span-2">{error}</p>}
      <button type="submit" disabled={busy} className="cta col-span-2">
        {busy ? "Making your Kundli" : "Get my free Kundli"}
      </button>
    </form>
  );
}

/** The home page's first screen: the birth form (or, for a visitor with a saved chart, their
 * day), beside the live sky over their town. */
export function SkyHero({ sky: initialSky, vedic }: { sky: Sky | null; vedic: Horoscope | null }) {
  const here = useHerePlace();
  const sky = useLiveSky(initialSky);
  const me = useMyChart();
  const [selected, setSelected] = useState<string | null>(null);
  const bodies = sky?.bodies ?? [];
  const today = me && vedic ? vedic.signs.find((s) => s.slug === signSlug(me.moonSign)) : undefined;
  const heading = "font-display text-[2.6rem] leading-[1.05] font-semibold text-balance text-ivory sm:text-[3.25rem]";

  return (
    <div className="relative z-10 mx-auto grid w-full max-w-7xl gap-x-16 gap-y-10 px-5 pt-8 pb-14 sm:px-8 lg:grid-cols-[minmax(0,1.12fr)_minmax(0,1fr)]">
      <div className="flex min-w-0 flex-col gap-4">
        {me ? (
          <>
            <p className="text-[15px] font-semibold text-gold">Namaste. {vedic ? vedic.date_label : "Today"}</p>
            <h1 className={heading}>{today ? today.headline : "Your day today"}</h1>
            {today?.areas[0]?.text && (
              <p className="flex items-start gap-3 text-[18px] leading-relaxed text-ivory/90">
                <span aria-hidden className={`mt-2.5 h-2.5 w-2.5 shrink-0 rounded-full ${TONE_DOT[today.tone]}`} />
                {today.areas[0].text}
              </p>
            )}
            <p className="max-w-[34rem] text-[15px] leading-relaxed text-muted-foreground">
              Read for {vedicName(me.moonSign)}, your Moon sign: the sign the Moon was in when you were born. It is
              lit on the wheel.
            </p>
            <div className="mt-3 flex flex-wrap items-center gap-4">
              <Link href={`/rashiphal/${signSlug(me.moonSign)}`} className="cta">Read my day in full</Link>
              <Link href="/preview" className="cta cta-quiet">Open my Kundli</Link>
            </div>
            <p className="mt-2 text-[14px] text-muted-foreground">
              Sunrise and Rahu Kaal for <Link href="/panchang" className="underline underline-offset-4 hover:text-gold">{placeName(here)}</Link>.
            </p>
          </>
        ) : (
          <>
            <p className="flex items-center gap-3 text-[13px] font-bold tracking-[0.2em] text-gold uppercase">
              <span aria-hidden className="size-2 rounded-full bg-[#c1272d] ring-[3px] ring-[#4a1b17]" /> Free Vedic Kundli
            </p>
            <h1 className={heading}>
              Your free <span className="text-[#ffb627]">Kundli</span>, calculated precisely and explained simply.
            </h1>
            <p lang="hi" className="font-deva text-[1.12rem] leading-snug text-balance text-gold-line sm:text-[1.4rem]">
              आपकी जन्म कुंडली, सटीक गणना, सरल भाषा में
            </p>
            <p className="max-w-[34rem] text-[17px] leading-relaxed text-ivory/85">
              Enter your date, time and place of birth. Get your birth chart, Moon sign, dashas and a PDF report in
              under a minute. No sign-up.
            </p>
            <BirthForm />
            <div className="flex flex-wrap gap-x-7 gap-y-2 text-[15px]">
              <Link href="/milan" className={link}>Match two Kundlis →</Link>
              <Link href="/rashiphal" className={link}>Today&rsquo;s horoscope →</Link>
            </div>
            <p className="text-[13px] text-muted-foreground">
              {SITE.free ? "Free during beta. " : ""}Checked against Jagannatha Hora, the software many astrologers use.
            </p>
          </>
        )}
      </div>

      <figure className="relative min-w-0 self-start rounded-3xl border border-input bg-background p-[5px]">
        <div className="relative rounded-[20px] border border-gold-line bg-card px-4 pt-7 pb-8 sm:px-7">
          <Corners />
          <div className="flex items-start justify-between gap-3 px-4">
            <div>
              <h2 className="font-display text-[1.6rem] leading-tight font-semibold text-ivory">The sky over {placeName(here)}, right now</h2>
              <p lang="hi" className="mt-0.5 font-deva text-[15px] text-gold-line">इस समय का आकाश</p>
            </div>
            <span className="mt-1 shrink-0 rounded-full border border-gold/50 px-2.5 py-1 text-[11px] font-bold tracking-[0.12em] text-gold uppercase">Live</span>
          </div>
          <div className="mt-3 flex flex-wrap items-center gap-3 px-4 text-[14px] text-muted-foreground">
            <HerePicker tone="dark" />
            {sky && <span>{sky.local_time} today</span>}
          </div>
          <div className="mt-3">
            {bodies.length > 0 ? (
              <SkySphere
                className="instrument-in"
                wide
                bodies={bodies}
                highlightSign={me?.moonSign}
                selected={selected}
                onSelect={setSelected}
                label={sky ? `The sky over ${sky.place} at ${sky.local_time}: Lagna ${sky.lagna}, Moon in ${sky.moon_sign}` : "The sky"}
              />
            ) : (
              <div className="mx-auto aspect-[4/3] w-full rounded-[50%] border border-gold/40" />
            )}
          </div>
          <figcaption className="mt-3 px-2 text-[15px] leading-relaxed text-ivory/85">
            {selected ? (
              <BodyReadout body={bodies.find((b) => b.name === selected)} />
            ) : (
              "Your Kundli is this same picture, drawn for the moment you were born. Tap a planet to see where it sits."
            )}
          </figcaption>
        </div>
      </figure>
    </div>
  );
}
