"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

import { PlaceSearch } from "@/components/place-search";
import { analyticsHeaders } from "@/lib/analytics";
import { api, isApiError, type Place } from "@/lib/api/client";
import type { components } from "@/lib/api/schema";
import { forgetMyChart, placeName, saveMyChart, signSlug, useMyChart } from "@/lib/me";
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
  const [downloading, setDownloading] = useState(false);
  const [downloadError, setDownloadError] = useState("");
  /** The details the shown chart was made from (the form may have changed since). */
  const [shown, setShown] = useState<{ birthDate: string; birthTime: string; place: Place; style: "north" | "south" } | null>(null);

  // A chart made on the home page opens here already shown (no second calculation).
  useEffect(() => {
    const handoff = takePreview();
    if (!handoff) return;
    void Promise.resolve().then(() => {
      const { request: r, preview: p } = handoff;
      setBirthDate(r.birth_date);
      setBirthTime(r.birth_time);
      setPlace(r.place);
      setPreview(p);
      setShown({ birthDate: r.birth_date, birthTime: r.birth_time, place: r.place, style: "north" });
    });
  }, []);

  function fillSaved() {
    if (!me) return;
    setBirthDate(me.birthDate);
    setBirthTime(me.birthTime);
    setPlace(me.place);
    setStyle(me.chartStyle);
  }

  function remember() {
    if (!preview || !shown) return;
    saveMyChart({
      birthDate: shown.birthDate,
      birthTime: shown.birthTime,
      place: shown.place,
      chartStyle: shown.style,
      moonSign: preview.moon_sign,
      moonNakshatra: preview.moon_nakshatra,
      lagna: preview.lagna,
      dasha: preview.dasha,
    });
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
      a.download = "rashiko-free-chart.pdf";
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
          <div className="rounded-lg border border-gold-soft bg-white/70 p-4">
            <p className="text-[15px] text-ink">
              Your chart is remembered on this device: {me.moonSign} Moon, born {me.birthDate} in {placeName(me.place)}.
            </p>
            <button type="button" onClick={fillSaved} className="mt-2 font-semibold text-turmeric-deep underline underline-offset-4 hover:text-ink">
              Fill in my details
            </button>
          </div>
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
        <fieldset>
          <legend className="label">Chart style</legend>
          <div className="flex gap-6">
            {([["north", "North Indian"], ["south", "South Indian"]] as const).map(([value, label]) => (
              <label key={value} className="flex items-center gap-2">
                <input type="radio" name="chart_style" className="accent-ink" checked={style === value} onChange={() => setStyle(value)} />
                {label}
              </label>
            ))}
          </div>
        </fieldset>
        {error && <p role="alert" className="text-kumkum">{error}</p>}
        <div>
          <button type="submit" disabled={busy}
            className="rounded-sm bg-ink px-6 py-3 text-lg font-semibold text-paper hover:bg-turmeric-deep disabled:opacity-60">
            {busy ? "Calculating" : "Show my chart"}
          </button>
          <p className="mt-3 text-sm text-slate">Calculated on request and not stored. No name or email needed.</p>
        </div>
      </form>

      {preview && (
        <section aria-labelledby="preview-heading" className="grid gap-8 md:grid-cols-[minmax(0,22rem)_1fr]">
          <h2 id="preview-heading" className="sr-only">Your chart</h2>
          <div className="aspect-square w-full [&_svg]:h-full [&_svg]:w-full" dangerouslySetInnerHTML={{ __html: preview.svg }} />
          <div>
            <dl className="grid gap-4">
              {[
                ["Lagna (ascendant)", preview.lagna],
                ["Moon sign (rashi)", preview.moon_sign],
                ["Birth nakshatra", preview.moon_nakshatra],
                ["Running now", preview.dasha ? `${preview.dasha.mahadasha} mahadasha, ${preview.dasha.antardasha} antardasha until ${preview.dasha.until}` : "Not available"],
              ].map(([term, value]) => (
                <div key={term} className="border-b border-rule pb-3">
                  <dt className="text-sm text-slate">{term}</dt>
                  <dd className="text-lg font-semibold">{value}</dd>
                </div>
              ))}
            </dl>
            <p className="mt-2 text-sm text-slate">For {preview.place}.</p>
            <button type="button" onClick={downloadPdf} disabled={downloading}
              className="mt-5 rounded-sm border border-ink/40 px-5 py-2.5 font-semibold text-ink hover:border-ink disabled:opacity-60">
              {downloading ? "Preparing the PDF" : "Download as PDF"}
            </button>
            {downloadError && <p role="alert" className="mt-2 text-kumkum">{downloadError}</p>}
            <div className="mt-8 rounded-lg border border-gold-soft bg-paper-deep/70 p-4">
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
                  <button type="button" onClick={remember} className="mt-3 rounded-sm bg-ink px-4 py-2 font-semibold text-paper hover:bg-deep">
                    Remember on this device
                  </button>
                </>
              )}
            </div>
            <div className="mt-8 border-l-[3px] border-turmeric pl-5">
              <p className="leading-relaxed">
                The Janma Kundli report adds the Navamsa and 18 divisional charts, every planet&rsquo;s degree,
                nakshatra and dignity, readings on every area of life, all dasha periods with dates and
                Ashtakavarga, as a printable PDF of about 110 pages.
              </p>
              <Link href="/order?product=janma-kundli" className="mt-4 inline-block rounded-sm bg-turmeric px-5 py-2.5 font-semibold text-ink hover:bg-turmeric-deep hover:text-paper">
                {SITE.free ? "Get the Janma Kundli report, free" : "Get the Janma Kundli report"}
              </Link>
            </div>
          </div>
        </section>
      )}
      {preview && preview.details.length > 0 && (
        <section aria-labelledby="signs-heading" className="lg:col-span-2">
          <h2 id="signs-heading" className="font-display text-3xl font-bold">Know your signs</h2>
          <dl className="mt-6 grid gap-x-8 gap-y-5 rounded-xl border border-gold-soft bg-white/70 p-6 sm:grid-cols-2 lg:grid-cols-3">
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
