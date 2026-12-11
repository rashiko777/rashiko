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
