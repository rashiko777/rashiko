"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

import { BirthChart } from "@/components/birth-chart";
import { PlaceSearch } from "@/components/place-search";
import { BodyReadout } from "@/components/sky-instrument";
import { SkySphere } from "@/components/sky-sphere";
import { analyticsHeaders } from "@/lib/analytics";
import { api, isApiError, type Place } from "@/lib/api/client";
import type { components } from "@/lib/api/schema";
import { reportFileName } from "@/lib/file-name";
import { forgetMyChart, placeName, saveMyChart, signSlug, useMyChart, westernSunOf } from "@/lib/me";
import { takePreview } from "@/lib/preview-handoff";
import { SITE } from "@/lib/site";

type Preview = components["schemas"]["ChartPreview"];

/** Paragraph labels in readings ("Work and money: ..."), shown in bold (as in the PDFs). */
const LABELS = ["Work and money", "Relationships", "Health and energy", "Mind and mood"];

/** The free preview: birth details in, Rasi chart and key facts out. Nothing is stored on our
 * side; the visitor can choose to remember the chart in their own browser. */
export function PreviewForm() {
  const me = useMyChart();
  const [birthDate, setBirthDate] = useState("");
  const [birthTime, setBirthTime] = useState("");
  const [place, setPlace] = useState<Place | null>(null);
  const [style, setStyle] = useState<"north" | "south">("north");
  const [fold, setFold] = useState<0 | 1 | null>(null);
  const [askFold, setAskFold] = useState(false);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [preview, setPreview] = useState<Preview | null>(null);
  const [view, setView] = useState<"chart" | "sky">("chart");
  const [skyPick, setSkyPick] = useState<string | null>("Moon");
  /** Only for the PDF's file name; it never leaves the browser. */
  const [name, setName] = useState("");
  const [downloading, setDownloading] = useState(false);
  const [downloadError, setDownloadError] = useState("");
  /** The details the shown chart was made from (the form may have changed since). */
  const [shown, setShown] = useState<{ birthDate: string; birthTime: string; place: Place; style: "north" | "south" } | null>(null);

  // A chart made on the home page opens here already shown (no second calculation), with the
  // same details in the form. Otherwise details remembered on this device fill the form.
  const [filled, setFilled] = useState(false);
  useEffect(() => {
    const handoff = takePreview();
    void Promise.resolve().then(() => {
      if (handoff) {
        const { request: r, preview: p } = handoff;
        const chosen = r.chart_style === "south" ? "south" : "north";
        setBirthDate(r.birth_date);
        setBirthTime(r.birth_time);
        setPlace(r.place);
        setStyle(chosen);
        setPreview(p);
        setShown({ birthDate: r.birth_date, birthTime: r.birth_time, place: r.place, style: chosen });
      }
      setFilled(true);
    });
  }, []);

  function fillSaved() {
    if (!me) return;
    setBirthDate(me.birthDate);
    setBirthTime(me.birthTime);
    setPlace(me.place);
    setStyle(me.chartStyle);
  }

  useEffect(() => {
    if (filled && me && !preview && !birthDate && !birthTime && !place) {
      void Promise.resolve().then(fillSaved);
    }
    // fill once, when the page opens with remembered details and an empty form
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [filled, me]);

  function remember() {
    if (!preview || !shown) return;
    saveMyChart({
      birthDate: shown.birthDate,
      birthTime: shown.birthTime,
      place: shown.place,
      chartStyle: shown.style,
      moonSign: preview.moon_sign,
      westernSun: westernSunOf(preview.details),
      moonNakshatra: preview.moon_nakshatra,
      lagna: preview.lagna,
      dasha: preview.dasha,
    });
  }

  function showAs(next: "north" | "south" | "sky") {
    if (next === "sky") {
      setView("sky");
      return;
    }
    setView("chart");
    setStyle(next);
    if (shown) setShown({ ...shown, style: next });
    if (me && remembered && me.chartStyle !== next) saveMyChart({ ...me, chartStyle: next });
  }

  const remembered = Boolean(
    me && shown && me.birthDate === shown.birthDate && me.birthTime === shown.birthTime && me.place.geonames_id === shown.place.geonames_id,
  );

  const request = () => ({
    birth_date: birthDate,
    birth_time: birthTime,
    geonames_id: place?.geonames_id ?? 0,
    fold,
    chart_style: style,
  });

  async function downloadPdf() {
    setDownloading(true);
    setDownloadError("");
    try {
      const response = await fetch("/api/preview/pdf", {
        method: "POST",
        headers: { "Content-Type": "application/json", ...analyticsHeaders() },
        body: JSON.stringify(request()),
      });
      if (!response.ok) throw new Error(String(response.status));
      const url = URL.createObjectURL(await response.blob());
      const a = document.createElement("a");
      a.href = url;
      a.download = reportFileName(name, "Janma Kundli");
      a.click();
      setTimeout(() => URL.revokeObjectURL(url), 10_000);
    } catch {
      setDownloadError("The PDF could not be made just now. Please try again.");
    } finally {
      setDownloading(false);
    }
  }

  async function submit(event: React.FormEvent) {
    event.preventDefault();
    if (!birthDate || !birthTime || !place) {
      setError("Enter the date, time and place of birth.");
      return;
    }
    setBusy(true);
    setError("");
    const { data, error: failure } = await api.POST("/api/preview", {
      body: request(),
    });
    setBusy(false);
    if (data) {
      setPreview(data);
      setShown({ birthDate, birthTime, place, style });
      return;
    }
    if (isApiError(failure)) {
      if (failure.error.code === "ambiguous_local_time") setAskFold(true);
      setError(failure.error.code === "invalid_request" ? "Check the date and time of birth." : failure.error.message);
    } else {
      setError("We could not reach Rashiko. Check your connection and try again.");
    }
  }

  return (
    <div className="grid items-start gap-14 lg:grid-cols-[minmax(0,26rem)_1fr]">
      <form onSubmit={submit} noValidate className="grid gap-6">
        {me && !preview && (
          <p className="rounded-lg border border-gold-soft bg-surface/70 p-4 text-[15px] text-ink">
            Filled in from the birth details remembered on this device ({placeName(me.place)}). Change anything
            before you generate.
          </p>
        )}
        <div className="grid gap-6 sm:grid-cols-2">
          <div>
            <label htmlFor="birth_date" className="label">Date of birth</label>
            <input id="birth_date" type="date" className="field" min="1800-01-01" value={birthDate}
              onChange={(e) => { setBirthDate(e.target.value); setAskFold(false); setFold(null); }} />
          </div>
          <div>
            <label htmlFor="birth_time" className="label">Time of birth</label>
            <input id="birth_time" type="time" step={1} className="field" value={birthTime}
              onChange={(e) => { setBirthTime(e.target.value); setAskFold(false); setFold(null); }} />
          </div>
        </div>
        <div>
          <label htmlFor="place" className="label">Place of birth</label>
          <PlaceSearch value={place} onChange={setPlace} />
        </div>
        {askFold && (
          <fieldset>
            <legend className="label">Which one?</legend>
            <div className="flex gap-6">
              {([[0, "The first (before the clocks moved back)"], [1, "The second"]] as const).map(([value, label]) => (
                <label key={value} className="flex items-center gap-2">
                  <input type="radio" name="fold" className="accent-ink" checked={fold === value} onChange={() => setFold(value)} />
                  {label}
                </label>
              ))}
            </div>
          </fieldset>
        )}
        {error && <p role="alert" className="text-kumkum">{error}</p>}
        <div>
          <button type="submit" disabled={busy}
            className="rounded-[10px] bg-gold px-6 py-3 text-lg font-semibold text-void hover:bg-[#ffb627] disabled:opacity-60">
            {busy ? "Calculating" : "Get my free Kundli"}
          </button>
          <p className="mt-3 text-sm text-slate">Calculated on request and not stored. No name or email needed.</p>
        </div>
      </form>

      {preview && (
        <section aria-labelledby="preview-heading" className="grid gap-8">
          <div className="on-dark night-sky relative overflow-hidden rounded-3xl p-5 text-ivory shadow-[0_40px_90px_-40px_rgb(16_26_48/0.8)] sm:p-8">
            <div className="scanline" aria-hidden />
            <h2 id="preview-heading" className="sr-only">Your chart</h2>
            <p className="text-[14px] text-gold">{preview.birth}, {preview.place}</p>
            <dl className="mt-5 grid grid-cols-2 gap-x-6 gap-y-6">
              {([
                ["Lagna (rising sign)", preview.lagna, null],
                ["Moon sign (rashi)", preview.moon_sign, null],
                ["Birth nakshatra", preview.moon_nakshatra, null],
                preview.dasha
                  ? ["Current Dasha", `${preview.dasha.mahadasha}–${preview.dasha.antardasha}`,
                    `${preview.dasha.mahadasha} Mahadasha, ${preview.dasha.antardasha} Antardasha, until ${preview.dasha.until}`]
                  : ["Current Dasha", "Not available", null],
              ] as const).map(([term, value, note]) => (
                <div key={term} className="border-l border-gold/40 pl-4">
                  <dt className="text-[13px] text-ivory/60">{term}</dt>
                  <dd className="mt-0.5 font-display text-[1.45rem] leading-tight font-bold sm:text-[1.75rem]">{value}</dd>
                  {note && <dd className="mt-1 text-[13px] leading-snug text-ivory/65">{note}</dd>}
                </div>
              ))}
            </dl>
            <div className="mt-8 flex flex-wrap items-center justify-between gap-4">
              <div role="tablist" aria-label="How to show the chart" className="inline-flex flex-wrap rounded-full border border-gold/30 bg-surface/50 p-1">
                {([["north", "North Indian"], ["south", "South Indian"], ["sky", "As the sky"]] as const).map(([v, label]) => {
                  const on = v === "sky" ? view === "sky" : view === "chart" && (shown?.style ?? "north") === v;
                  return (
                    <button key={v} type="button" role="tab" aria-selected={on} onClick={() => showAs(v)}
                      className={`rounded-full px-4 py-1.5 text-[14px] font-semibold transition ${on ? "bg-gold text-ink" : "text-ivory/75 hover:text-ivory"}`}>
                      {label}
                    </button>
                  );
                })}
              </div>
            </div>
            <div className="mt-6">
              {view === "chart" ? (
                <BirthChart key={`${preview.birth}-${shown?.style}`} bodies={preview.bodies} style={shown?.style ?? "north"} />
              ) : (
                <div className="mx-auto grid max-w-xl gap-3">
                  <SkySphere bodies={preview.bodies} highlightSign={preview.moon_sign} selected={skyPick} onSelect={setSkyPick}
                    label={`The sky at birth: Lagna ${preview.lagna}, Moon in ${preview.moon_sign}`} />
                  <div className="text-center"><BodyReadout body={preview.bodies.find((b) => b.name === skyPick)} /></div>
                </div>
              )}
            </div>
            <div className="mt-6 flex flex-wrap items-center gap-4">
              <label className="flex items-center gap-2 text-[15px]">
                Name for the file (optional)
                <input value={name} onChange={(e) => setName(e.target.value)} maxLength={60} autoComplete="name"
                  className="w-44 rounded-[10px] border border-gold/50 bg-transparent px-3 py-2" />
              </label>
              <button type="button" onClick={downloadPdf} disabled={downloading}
                className="rounded-full border border-gold/50 px-5 py-2.5 font-semibold text-gold hover:bg-gold/10 disabled:opacity-60">
                {downloading ? "Preparing the PDF" : "Download as PDF"}
              </button>
              {downloadError && <p role="alert" className="text-[#f29bb1]">{downloadError}</p>}
            </div>
          </div>
          <div className="grid gap-6 md:grid-cols-2">
            <div className="rounded-2xl border border-gold-soft bg-paper-deep/70 p-5">
              {remembered ? (
                <p className="text-[15px] text-ink">
                  Remembered on this device. The rashiphal, panchang and report form now start from your chart.{" "}
                  <button type="button" onClick={forgetMyChart} className="text-slate underline underline-offset-4 hover:text-ink">Forget it</button>
                </p>
              ) : (
                <>
                  <p className="text-[15px] leading-relaxed text-ink">
                    Remember this chart on this device, and Rashiko shows you the day for your Moon sign, the
                    panchang for your city and fills in the report form for you. It stays in this browser only.
                  </p>
                  <button type="button" onClick={remember} className="mt-3 rounded-[10px] bg-gold px-4 py-2 font-semibold text-void hover:bg-[#ffb627]">
                    Remember my birth details on this device
                  </button>
                </>
              )}
            </div>
            <div className="rounded-2xl border-l-[3px] border-turmeric bg-surface/60 p-5">
              <p className="leading-relaxed">
                The Detailed Horoscope adds the Navamsa and 18 divisional charts, every planet&rsquo;s degree,
                nakshatra and dignity, readings on every area of life, all dasha periods with dates and
                Ashtakavarga, as a printable PDF of about 150 pages.
              </p>
              <Link href="/order?product=janma-kundli" className="mt-4 inline-block rounded-[10px] bg-turmeric px-5 py-2.5 font-semibold text-void hover:bg-turmeric-deep hover:text-ivory">
                {SITE.free ? "Get the Detailed Horoscope, free" : "Get the Detailed Horoscope"}
              </Link>
            </div>
          </div>
        </section>
      )}
      {preview && preview.details.length > 0 && (
        <section aria-labelledby="signs-heading" className="lg:col-span-2">
          <h2 id="signs-heading" className="font-display text-3xl font-bold">Know your signs</h2>
          <dl className="mt-6 grid gap-x-8 gap-y-5 rounded-xl border border-gold-soft bg-surface/70 p-6 sm:grid-cols-2 lg:grid-cols-3">
            {preview.details.map((d) => (
              <div key={d.label}>
                <dt className="text-sm text-slate">{d.label}</dt>
                <dd className="mt-0.5 text-[17px] font-semibold text-ink">{d.value}</dd>
                {d.note && <dd className="mt-1 text-[13px] leading-snug text-slate">{d.note}</dd>}
              </div>
            ))}
          </dl>
          <p className="mt-4 text-[15px] text-slate">
            Your Moon sign is the one to follow in the{" "}
            <Link href={`/rashiphal/${signSlug(preview.moon_sign)}`} className="text-ink underline underline-offset-4">daily rashiphal</Link>.
          </p>
        </section>
      )}
      {preview && preview.personality.length > 0 && (
        <section aria-labelledby="nature-heading" className="max-w-3xl lg:col-span-2">
          <h2 id="nature-heading" className="font-display text-3xl font-bold">Your nature</h2>
          <div className="mt-6 space-y-7">
            {preview.personality.map((reading) => (
              <article key={reading.heading}>
                <h3 className="text-lg font-semibold">{reading.heading}</h3>
                {reading.paragraphs.map((para, i) => {
                  const label = LABELS.find((l) => para.startsWith(`${l}: `));
                  return (
                    <p key={i} className="mt-2 text-[17px] leading-relaxed">
                      {label ? <><strong>{label}.</strong> {para.slice(label.length + 2)}</> : para}
                    </p>
                  );
                })}
              </article>
            ))}
          </div>
        </section>
      )}

    </div>
  );
}
