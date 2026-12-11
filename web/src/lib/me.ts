/**
 * "My chart": the visitor's birth details and the essentials of their chart, kept only in this
 * browser (localStorage) when they choose "Remember on this device". Never sent anywhere except
 * back to our API when they ask for something (a chart, a report). Used to make the site theirs:
 * their Moon sign's rashiphal, their city's panchang, the order form filled in.
 */
import { useSyncExternalStore } from "react";

import type { Place } from "@/lib/api/client";

const KEY = "rashiko.me";
const EVENT = "rashiko-me";

export interface MyChart {
  birthDate: string;
  birthTime: string;
  place: Place;
  chartStyle: "north" | "south";
  /** English sign names as the API gives them, e.g. "Gemini". */
  moonSign: string;
  /** The Western (tropical) Sun sign, for the Western horoscope. Missing in charts saved before
   * 11 December 2026: see ``sunSign``. */
  westernSun?: string;
  moonNakshatra: string;
  lagna: string;
  dasha: { mahadasha: string; antardasha: string; until: string } | null;
  savedAt: string;
}

function read(): string | null {
  try {
    return localStorage.getItem(KEY);
  } catch {
    return null;
  }
}

let cachedRaw: string | null = null;
let cached: MyChart | null = null;

function snapshot(): MyChart | null {
  const raw = read();
  if (raw !== cachedRaw) {
    cachedRaw = raw;
    try {
      cached = raw ? (JSON.parse(raw) as MyChart) : null;
    } catch {
      cached = null;
    }
  }
  return cached;
}

function subscribe(onChange: () => void): () => void {
  const onStorage = (event: StorageEvent) => event.key === KEY && onChange();
  window.addEventListener(EVENT, onChange);
  window.addEventListener("storage", onStorage); // other tabs
  return () => {
    window.removeEventListener(EVENT, onChange);
    window.removeEventListener("storage", onStorage);
  };
}

/** The saved chart, or null (always null while the page is rendered on the server). */
export function useMyChart(): MyChart | null {
  return useSyncExternalStore(subscribe, snapshot, () => null);
}

export function saveMyChart(chart: Omit<MyChart, "savedAt">): void {
  try {
    localStorage.setItem(KEY, JSON.stringify({ ...chart, savedAt: new Date().toISOString() }));
  } catch {
    return; // storage blocked: nothing is remembered
  }
  window.dispatchEvent(new Event(EVENT));
}

export function forgetMyChart(): void {
  try {
    localStorage.removeItem(KEY);
  } catch {
    // nothing stored
  }
  window.dispatchEvent(new Event(EVENT));
}

/** "gemini" for the rashiphal and horoscope pages. */
export function signSlug(sign: string): string {
  return sign.trim().toLowerCase();
}

/** "Pune" from "Pune, Maharashtra, India". */
export function placeName(place: Place): string {
  return place.label.split(",")[0].trim();
}

/** The Western Sun sign from a free chart's details. */
export function westernSunOf(details: readonly { label: string; value: string }[]): string | undefined {
  return details.find((d) => d.label === "Sun sign (Western)")?.value;
}

// Usual tropical dates the Sun enters each sign (a day either way in some years).
const SUN_ENTERS: [number, number, string][] = [
  [1, 20, "Aquarius"], [2, 19, "Pisces"], [3, 21, "Aries"], [4, 20, "Taurus"], [5, 21, "Gemini"],
  [6, 21, "Cancer"], [7, 23, "Leo"], [8, 23, "Virgo"], [9, 23, "Libra"], [10, 23, "Scorpio"],
  [11, 22, "Sagittarius"], [12, 22, "Capricorn"],
];

/** The visitor's Western Sun sign: as calculated for their chart, or (for a chart saved before it
 * was kept) from the usual dates. */
export function sunSign(me: MyChart): string {
  if (me.westernSun) return me.westernSun;
  const [, month, day] = me.birthDate.split("-").map(Number);
  let sign = "Capricorn";
  for (const [m, d, name] of SUN_ENTERS) if (month > m || (month === m && day >= d)) sign = name;
  return sign;
}
