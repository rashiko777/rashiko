"use client";

import { useEffect, useId, useRef, useState } from "react";

import { PlaceSearch } from "@/components/place-search";
import type { Place } from "@/lib/api/client";
import { DEFAULT_PLACE, dismissAsk, LOCATE_MESSAGE, locate, setHere, useHere, useShouldAsk } from "@/lib/here";
import { placeName } from "@/lib/me";

/** The place the visitor's panchang and sky are for, with a way to change it. */
export function useHerePlace(): Place {
  return useHere()?.place ?? DEFAULT_PLACE;
}

function useLocate() {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  async function run() {
    setBusy(true);
    setError("");
    const found = await locate();
    setBusy(false);
    if (typeof found === "string") setError(LOCATE_MESSAGE[found]);
    else setHere({ place: found, from: "device" });
    return typeof found !== "string";
  }
  return { busy, error, run };
}

/**
 * "for Ujjain · Change": a small control that opens a panel to use the device's location or
 * choose a town. ``tone`` matches the background it sits on.
 */
export function HerePicker({ tone = "light", label = "Change place" }: { tone?: "light" | "dark"; label?: string }) {
  const here = useHerePlace();
  const [open, setOpen] = useState(false);
  const [choice, setChoice] = useState<Place | null>(null);
  const { busy, error, run } = useLocate();
  const panel = useId();
  const root = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!open) return;
    const close = (e: MouseEvent | KeyboardEvent) => {
      if (e instanceof KeyboardEvent ? e.key === "Escape" : !root.current?.contains(e.target as Node)) setOpen(false);
    };
    document.addEventListener("mousedown", close);
    document.addEventListener("keydown", close);
    return () => {
      document.removeEventListener("mousedown", close);
      document.removeEventListener("keydown", close);
    };
  }, [open]);

  const dark = tone === "dark";
  return (
    <div ref={root} className="relative inline-block">
      <button
        type="button"
        aria-expanded={open}
        aria-controls={panel}
        onClick={() => setOpen(!open)}
        className={`inline-flex items-center gap-1.5 rounded-full border px-3 py-1 text-[14px] font-semibold transition ${
          dark ? "border-gold/40 text-gold hover:bg-gold/10" : "border-gold-soft text-turmeric-deep hover:bg-gold-soft/40"
        }`}
      >
        <PinIcon /> {placeName(here)} <span className="sr-only">: {label}</span>
      </button>
      {open && (
        <div
          id={panel}
          role="dialog"
          aria-label="Choose the place for the panchang and the sky"
          className="absolute left-0 z-40 mt-2 w-[min(22rem,calc(100vw-2.5rem))] rounded-2xl border border-gold-soft bg-paper p-4 text-ink shadow-[0_24px_60px_-20px_rgb(16_26_48/0.5)]"
        >
          <button
            type="button"
            disabled={busy}
            onClick={async () => (await run()) && setOpen(false)}
            className="flex w-full items-center justify-center gap-2 rounded-[10px] bg-gold px-4 py-2.5 text-[15px] font-semibold text-void hover:bg-[#ffb627] disabled:opacity-60"
          >
            <PinIcon /> {busy ? "Finding your town" : "Use my location"}
          </button>
          {error && <p role="alert" className="mt-2 text-[14px] text-kumkum">{error}</p>}
          <label htmlFor={`${panel}-place`} className="mt-4 block text-[14px] text-slate">Or choose a town</label>
          <div className="mt-1.5">
            <PlaceSearch
              id={`${panel}-place`}
              value={choice}
              onChange={(place) => {
                setChoice(place);
                if (place) {
                  setHere({ place, from: "chosen" });
                  setOpen(false);
                }
              }}
            />
          </div>
          {here.geonames_id !== DEFAULT_PLACE.geonames_id && (
            <button
              type="button"
              onClick={() => { setHere({ place: DEFAULT_PLACE, from: "chosen" }); setOpen(false); }}
              className="mt-3 text-[14px] text-slate underline underline-offset-4 hover:text-ink"
            >
              Back to Ujjain
            </button>
          )}
          <p className="mt-3 text-[12px] leading-snug text-slate">
            Kept only on this device. Your position is used once to find the nearest town and is not stored.
          </p>
        </div>
      )}
    </div>
  );
}

/** First visit: a quiet question in the corner, never the browser's prompt until they say yes. */
export function LocationPrompt() {
  const ask = useShouldAsk();
  const { busy, error, run } = useLocate();
  const [choosing, setChoosing] = useState(false);
  const [choice, setChoice] = useState<Place | null>(null);
  if (!ask) return null;
  return (
    <aside
      aria-label="Your place"
      className="prompt-in fixed inset-x-3 bottom-3 z-50 rounded-2xl border border-gold/40 bg-surface/95 p-5 text-ivory shadow-[0_30px_80px_-20px_rgb(0_0_0/0.7)] backdrop-blur sm:inset-x-auto sm:right-6 sm:bottom-6 sm:w-[24rem]"
    >
      <p className="font-display text-[1.45rem] leading-tight font-bold">Where are you today?</p>
      <p className="mt-1.5 text-[15px] leading-relaxed text-ivory/75">
        Sunrise, Rahu Kaal and the rising sign depend on your town. Until you choose, we show Ujjain.
      </p>
      {choosing ? (
        <div className="mt-4">
          <label htmlFor="prompt-place" className="text-[14px] text-ivory/70">Your town</label>
          <div className="mt-1.5">
            <PlaceSearch
              id="prompt-place"
              value={choice}
              onChange={(place) => {
                setChoice(place);
                if (place) setHere({ place, from: "chosen" });
              }}
            />
          </div>
        </div>
      ) : (
        <div className="mt-4 flex flex-wrap items-center gap-x-5 gap-y-3">
          <button
            type="button"
            disabled={busy}
            onClick={() => void run()}
            className="inline-flex items-center gap-2 rounded-[10px] bg-gold px-5 py-2.5 text-[15px] font-semibold text-void hover:bg-[#ffb627] disabled:opacity-60"
          >
            <PinIcon /> {busy ? "Finding your town" : "Use my location"}
          </button>
          <button type="button" onClick={() => setChoosing(true)} className="text-[15px] text-ivory underline decoration-gold/60 underline-offset-4 hover:text-gold">
            Choose my town
          </button>
        </div>
      )}
      {error && <p role="alert" className="mt-3 text-[14px] text-[#f29bb1]">{error}</p>}
      <button type="button" onClick={dismissAsk} className="mt-4 text-[13px] text-ivory/55 hover:text-ivory">
        Keep Ujjain
      </button>
    </aside>
  );
}

function PinIcon() {
  return (
    <svg aria-hidden viewBox="0 0 16 16" width="14" height="14" fill="none" stroke="currentColor" strokeWidth="1.6">
      <path d="M8 15s5-4.6 5-8.5A5 5 0 0 0 3 6.5C3 10.4 8 15 8 15Z" />
      <circle cx="8" cy="6.5" r="1.8" />
    </svg>
  );
}
