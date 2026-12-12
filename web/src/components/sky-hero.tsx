"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useMemo, useRef, useState } from "react";

import { TONE_DOT } from "@/components/horoscope";
import { vedicName } from "@/components/my-sign";
import { HerePicker, useHerePlace } from "@/components/here-picker";
import { PlaceSearch } from "@/components/place-search";
import { BodyReadout, type SkyBody } from "@/components/sky-instrument";
import { SkySphere } from "@/components/sky-sphere";
import { api, isApiError, type Place } from "@/lib/api/client";
import type { components } from "@/lib/api/schema";
import { DEFAULT_PLACE } from "@/lib/here";
import { placeName, saveMyChart, signSlug, useMyChart, westernSunOf } from "@/lib/me";
import { stashPreview } from "@/lib/preview-handoff";
import type { Horoscope } from "@/lib/server-api";
import { SITE } from "@/lib/site";

type Sky = components["schemas"]["SkyNow"];
type Preview = components["schemas"]["ChartPreview"];

const gold =
  "inline-flex items-center justify-center rounded-full bg-gradient-to-b from-[#fdc185] to-gold px-7 py-3.5 text-[17px] font-semibold text-ink shadow-[0_10px_40px_-8px_rgb(212_175_55/0.55)] transition hover:from-[#ffcc99] hover:to-[#f59e49] disabled:opacity-60";
const quiet = "text-[16px] text-ivory/85 underline decoration-gold/50 underline-offset-[6px] hover:text-gold";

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

/** The home page's first screen: the real sky as an instrument, turned to your birth on request. */
export function SkyHero({ sky: initialSky, vedic }: { sky: Sky | null; vedic: Horoscope | null }) {
  const sky = useLiveSky(initialSky);
  const me = useMyChart();
  const router = useRouter();
  const [stage, setStage] = useState<"now" | "ask" | "birth">("now");
  const [birth, setBirth] = useState<Preview | null>(null);
  const [selected, setSelected] = useState<string | null>(null);
  const [birthDate, setBirthDate] = useState("");
  const [birthTime, setBirthTime] = useState("");
  const [place, setPlace] = useState<Place | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const wheel = useRef<HTMLElement>(null);
  const [request, setRequest] = useState<components["schemas"]["PreviewRequest"] | null>(null);

  // The menu's "Your birth sky" (/#birth-sky): the sky turns to a remembered birth, or the birth
  // form opens.
  const turnRef = useRef<(saved: NonNullable<typeof me>) => void>(() => {});
  useEffect(() => {
    const open = () => {
      if (window.location.hash !== "#birth-sky") return;
      history.replaceState(null, "", window.location.pathname + window.location.search);
      if (me) turnRef.current(me);
      else setStage((now) => (now === "now" ? "ask" : now));
    };
    open();
    window.addEventListener("hashchange", open);
    return () => window.removeEventListener("hashchange", open);
  }, [me]);

  const nowBodies = useMemo(() => [...(sky?.bodies ?? [])], [sky]);
  const bodies: readonly SkyBody[] = stage === "birth" && birth ? birth.bodies : nowBodies;
  const body = bodies.find((b) => b.name === selected);

  async function turn(details: { birthDate: string; birthTime: string; place: Place | null }) {
    if (!details.birthDate || !details.birthTime || !details.place) {
      setError("Enter the date, time and place of birth.");
      return;
    }
    setBusy(true);
    setError("");
    const body = {
      birth_date: details.birthDate,
      birth_time: details.birthTime,
      geonames_id: details.place.geonames_id,
      chart_style: me?.chartStyle ?? ("north" as const),
    };
    const { data, error: failure } = await api.POST("/api/preview", { body });
    setBusy(false);
    if (data) {
      setBirth(data);
      setRequest(body);
      setSelected("Moon");
      setStage("birth");
      // On a phone the wheel is below the text: bring it into view to watch the planets move.
      if (window.matchMedia("(max-width: 1023px)").matches) {
        wheel.current?.scrollIntoView({ behavior: "smooth", block: "center" });
      }
      return;
    }
    setError(
      isApiError(failure)
        ? failure.error.code === "ambiguous_local_time"
          ? "That time happened twice on that day (clocks moved back). Use the free Janma Kundali page to choose which."
          : failure.error.message
        : "We could not reach Rashiko. Check your connection and try again.",
    );
  }

  function turnToSaved(saved: NonNullable<typeof me>) {
    setPlace(saved.place);
    setBirthDate(saved.birthDate);
    setBirthTime(saved.birthTime);
    void turn(saved);
  }
  useEffect(() => {
    turnRef.current = turnToSaved;
  });

  function openFullChart() {
    if (birth && request && place) stashPreview({ request: { ...request, place }, preview: birth });
    router.push("/preview");
  }

  function remember() {
    if (!birth || !place) return;
    saveMyChart({
      birthDate, birthTime, place, chartStyle: "north",
      moonSign: birth.moon_sign, westernSun: westernSunOf(birth.details), moonNakshatra: birth.moon_nakshatra,
      lagna: birth.lagna, dasha: birth.dasha,
    });
  }

  const today = me && vedic ? vedic.signs.find((s) => s.slug === signSlug(me.moonSign)) : undefined;

  return (
    <div className="relative z-10 mx-auto grid w-full max-w-7xl items-center gap-x-10 gap-y-8 px-5 pt-10 pb-28 sm:px-8 md:pt-14 lg:grid-cols-[minmax(0,0.85fr)_minmax(0,1.5fr)] lg:pb-32">
      <div className="max-w-xl">
        {stage === "birth" && birth ? (
          <>
            <p className="text-[16px] text-gold">{birth.birth}, {birth.place}</p>
            <h1 className="mt-3 font-display text-[2.7rem] leading-[1.02] font-bold text-ivory sm:text-[3.6rem]">
              The sky at the moment you were born
            </h1>
            <dl className="mt-7 grid grid-cols-2 gap-x-6 gap-y-5 text-ivory">
              {[
                ["Lagna", birth.lagna],
                ["Moon sign", birth.moon_sign],
                ["Nakshatra", birth.moon_nakshatra],
                ["Current Dasha", birth.dasha ? `${birth.dasha.mahadasha}–${birth.dasha.antardasha}` : "Not available"],
              ].map(([k, v]) => (
                <div key={k} className="border-l border-gold/40 pl-4">
                  <dt className="text-[14px] text-ivory/60">{k}</dt>
                  <dd className="font-display text-[1.6rem] leading-tight font-bold">{v}</dd>
                </div>
              ))}
            </dl>
            <div className="mt-9 flex flex-wrap items-center gap-x-7 gap-y-4">
              <button type="button" onClick={openFullChart} className={gold}>Explore My Complete Janma Kundali</button>
              {me ? null : <button type="button" onClick={remember} className={quiet}>Remember my birth details on this device</button>}
            </div>
            <button type="button" onClick={() => { setStage("now"); setSelected(null); }} className="mt-6 text-[14px] text-ivory/55 hover:text-ivory">
              Return to Today&rsquo;s Sky
            </button>
          </>
        ) : me ? (
          <>
            <p className="text-[16px] text-gold">Namaste. {vedic ? vedic.date_label : "Today"}</p>
            <h1 className="mt-3 font-display text-[2.7rem] leading-[1.02] font-bold text-ivory sm:text-[3.6rem]">
              {today ? today.headline : "Your day today"}
            </h1>
            {today?.areas[0]?.text && (
              <p className="mt-5 flex items-start gap-3 text-[18px] leading-relaxed text-ivory/90">
                <span aria-hidden className={`mt-2.5 h-2.5 w-2.5 shrink-0 rounded-full ${TONE_DOT[today.tone]}`} />
                {today.areas[0].text}
              </p>
            )}
            <p className="mt-4 max-w-[34rem] text-[15px] leading-relaxed text-ivory/65">
              Read for {vedicName(me.moonSign)}, your Moon sign: the sign the Moon was in when you were born.
              It is lit on the wheel.
            </p>
            <div className="mt-9 flex flex-wrap items-center gap-x-7 gap-y-4">
              <Link href={`/rashiphal/${signSlug(me.moonSign)}`} className={gold}>Read my day in full</Link>
              <button type="button" disabled={busy} className={quiet} onClick={() => turnToSaved(me)}>
                {busy ? "Turning the sky" : "Turn the sky to my birth"}
              </button>
            </div>
            <p className="mt-5 text-[14px] text-ivory/55">Sunrise and Rahu Kaal for <Link href="/panchang" className="underline underline-offset-4 hover:text-gold">{placeName(me.place)}</Link>.</p>
          </>
        ) : (
          <>
            <h1 id="birth-sky" className="scroll-mt-28 font-display text-[2.8rem] leading-[1.02] font-bold text-balance text-ivory sm:text-[3.8rem] xl:text-[4.3rem]">
              The sky, exactly as it is.
            </h1>
            <p className="mt-6 max-w-[34rem] text-[16px] leading-relaxed text-ivory/80 sm:text-[18px]">
              Explore the heavens through the precision of Vedic astronomy. Discover the exact positions of the
              planets, their zodiac signs, degrees and Nakshatras, calculated for your location and moment in time.
            </p>
            <p className="mt-4 max-w-[34rem] text-[16px] leading-relaxed text-ivory/80 sm:text-[18px]">
              See the sky as it appears now. Or travel back to the moment you were born and discover your unique
              celestial blueprint.
            </p>
            <div className="mt-5 flex flex-wrap items-center gap-3 text-[14px] text-ivory/60">
              Sky over <HerePicker tone="dark" />
              {sky && <span>at {sky.local_time} today</span>}
            </div>
            {stage === "ask" ? (
              <form
                onSubmit={(e) => { e.preventDefault(); void turn({ birthDate, birthTime, place }); }}
                className="mt-8 grid max-w-lg gap-4 rounded-2xl border border-gold/30 bg-surface/60 p-5 backdrop-blur-sm"
                noValidate
              >
                <div className="grid grid-cols-1 gap-4 min-[420px]:grid-cols-2">
                  <label className="grid gap-1.5 text-[14px] text-ivory/70">
                    Date of birth
                    <input type="date" required min="1800-01-01" value={birthDate} onChange={(e) => setBirthDate(e.target.value)} className="field" />
                  </label>
                  <label className="grid gap-1.5 text-[14px] text-ivory/70">
                    Time of birth
                    <input type="time" step={1} required value={birthTime} onChange={(e) => setBirthTime(e.target.value)} className="field" />
                  </label>
                </div>
                <div className="grid gap-1.5 text-[14px] text-ivory/70">
                  <label htmlFor="hero-place">Place of birth</label>
                  <PlaceSearch id="hero-place" value={place} onChange={setPlace} />
                </div>
                {error && <p role="alert" className="text-[15px] text-[#f29bb1]">{error}</p>}
                <div className="flex flex-wrap items-center gap-x-6 gap-y-3">
                  <button type="submit" disabled={busy} className={gold}>{busy ? "Turning the sky" : "Turn the sky"}</button>
                  <span className="text-[13px] text-ivory/55">Nothing is stored. No name or email.</span>
                </div>
              </form>
            ) : (
              <div className="mt-9 flex flex-wrap items-center gap-x-7 gap-y-4">
                <button type="button" onClick={() => setStage("ask")} className={gold}>Explore My Birth Sky</button>
              </div>
            )}
            <p className="mt-7 text-[14px] text-ivory/55">
              {SITE.free ? "Free during beta. " : ""}Checked against Jagannatha Hora, the reference software astrologers use.
            </p>
          </>
        )}
      </div>

      <figure ref={wheel} className="mx-auto w-full min-w-0 max-w-[40rem] scroll-mt-24 lg:-mr-16 lg:-ml-6 lg:max-w-none xl:-mr-28">
        {bodies.length > 0 ? (
          <SkySphere
            className="instrument-in"
            wide
            bodies={bodies}
            highlightSign={stage === "birth" ? birth?.moon_sign : me?.moonSign}
            selected={selected}
            onSelect={setSelected}
            label={stage === "birth" && birth ? `The sky at birth: Lagna ${birth.lagna}, Moon in ${birth.moon_sign}` : sky ? `The sky over ${sky.place} at ${sky.local_time}: Lagna ${sky.lagna}, Moon in ${sky.moon_sign}` : "The sky"}
          />
        ) : (
          <div className="aspect-square w-full rounded-full border border-gold/40" />
        )}
        <figcaption className="mt-4 min-h-[3rem] text-center">
          <BodyReadout body={body} />
        </figcaption>
      </figure>
    </div>
  );
}
