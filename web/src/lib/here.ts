/**
 * "Where I am": the town the visitor chose for the panchang and the sky, kept only in this
 * browser (localStorage). From their device's location if they allow it (rounded to about a
 * kilometre and used once to find the nearest town; the position itself is not kept), or picked
 * by name. Until then the site shows Ujjain, the old meridian of Indian astronomy.
 */
import { useSyncExternalStore } from "react";

import { api, type Place } from "@/lib/api/client";

const KEY = "rashiko.here";
const ASKED = "rashiko.here.asked";
const EVENT = "rashiko-here";

/** Ujjain: Mahakaleshwar's city, and the prime meridian of the Surya Siddhanta. */
export const DEFAULT_PLACE: Place = {
  geonames_id: 1253914,
  label: "Ujjain, Madhya Pradesh, India",
  country_code: "IN",
  latitude: 23.18239,
  longitude: 75.77643,
  timezone: "Asia/Kolkata",
  population: 515215,
};

export interface Here {
  place: Place;
  from: "device" | "chosen";
}

let cachedRaw: string | null = null;
let cached: Here | null = null;

function storage(key: string): string | null {
  try {
    return localStorage.getItem(key);
  } catch {
    return null;
  }
}

function snapshot(): Here | null {
  const raw = storage(KEY);
  if (raw !== cachedRaw) {
    cachedRaw = raw;
    try {
      cached = raw ? (JSON.parse(raw) as Here) : null;
    } catch {
      cached = null;
    }
  }
  return cached;
}

function subscribe(onChange: () => void): () => void {
  const onStorage = (event: StorageEvent) => (event.key === KEY || event.key === ASKED) && onChange();
  window.addEventListener(EVENT, onChange);
  window.addEventListener("storage", onStorage);
  return () => {
    window.removeEventListener(EVENT, onChange);
    window.removeEventListener("storage", onStorage);
  };
}

/** The chosen town, or null (not chosen, or on the server). */
export function useHere(): Here | null {
  return useSyncExternalStore(subscribe, snapshot, () => null);
}

/** Whether to offer the location question: not yet answered on this device. */
export function useShouldAsk(): boolean {
  return useSyncExternalStore(
    subscribe,
    () => storage(ASKED) === null && storage(KEY) === null,
    () => false,
  );
}

function write(key: string, value: string | null): void {
  try {
    if (value === null) localStorage.removeItem(key);
    else localStorage.setItem(key, value);
  } catch {
    // storage blocked: the choice lasts for this page only
  }
  window.dispatchEvent(new Event(EVENT));
}

export function setHere(here: Here): void {
  write(ASKED, "1");
  write(KEY, JSON.stringify(here));
}

export function dismissAsk(): void {
  write(ASKED, "1");
}

export function forgetHere(): void {
  write(KEY, null);
}

export type LocateFailure = "unsupported" | "denied" | "unavailable" | "no_town";

/** Ask the browser for the device's position and find the nearest town. */
export function locate(): Promise<Place | LocateFailure> {
  return new Promise((resolve) => {
    if (!("geolocation" in navigator)) return resolve("unsupported");
    navigator.geolocation.getCurrentPosition(
      async ({ coords }) => {
        // About a kilometre is plenty for a panchang; nothing finer leaves the browser.
        const round = (v: number) => Math.round(v * 100) / 100;
        const { data } = await api.POST("/api/places/nearest", {
          body: { latitude: round(coords.latitude), longitude: round(coords.longitude) },
        });
        resolve(data ?? "no_town");
      },
      (error) => resolve(error.code === error.PERMISSION_DENIED ? "denied" : "unavailable"),
      { enableHighAccuracy: false, maximumAge: 30 * 60_000, timeout: 15_000 },
    );
  });
}

export const LOCATE_MESSAGE: Record<LocateFailure, string> = {
  unsupported: "This browser cannot share a location. Choose your town instead.",
  denied: "Location is turned off for this site. Choose your town instead.",
  unavailable: "Your location could not be found just now. Choose your town instead.",
  no_town: "No town was found near you. Choose your town instead.",
};
