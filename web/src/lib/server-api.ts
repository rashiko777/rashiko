/**
 * Server-side reads from the API (server components only). Cached briefly: the home page must
 * not hit the API on every visit, and still shows a sky that is at most a minute old.
 */
import { cacheLife } from "next/cache";

import type { components } from "./api/schema";

const API_ORIGIN = process.env.API_ORIGIN ?? "http://127.0.0.1:8000";

export type SkyNow = components["schemas"]["SkyNow"];
export type Product = components["schemas"]["ProductOut"];

async function getJson<T>(path: string): Promise<T | null> {
  try {
    const response = await fetch(`${API_ORIGIN}${path}`);
    return response.ok ? ((await response.json()) as T) : null;
  } catch {
    return null; // API unreachable: pages render without live data
  }
}

/** Cache a result for minutes, a failure only for seconds: an API restart must not blank a page
 * until the cache expires. */
function cacheFor(result: unknown): void {
  if (result === null) cacheLife("seconds");
  else cacheLife("minutes");
}

export async function getSky(): Promise<SkyNow | null> {
  "use cache";
  const sky = await getJson<SkyNow>("/api/sky");
  cacheFor(sky);
  return sky;
}

export async function getProducts(): Promise<Product[]> {
  "use cache";
  const products = await getJson<Product[]>("/api/products");
  cacheFor(products);
  return products ?? [];
}

export type Horoscope = components["schemas"]["DailyHoroscope"];
export type SignHoroscope = components["schemas"]["SignHoroscope"];
export type HoroscopeSystem = "vedic" | "western";
export type Panchang = components["schemas"]["DailyPanchang"];

/** New Delhi: the panchang shown before a visitor picks their own city. */
export const DEFAULT_PANCHANG_PLACE = 1261481;

/** Today's horoscope for all twelve signs. The API works each day out once; a new day shows
 * within minutes of midnight in India. */
export async function getHoroscope(system: HoroscopeSystem): Promise<Horoscope | null> {
  "use cache";
  const day = await getJson<Horoscope>(`/api/horoscope/${system}`);
  cacheFor(day);
  return day;
}

export async function getPanchang(geonamesId: number = DEFAULT_PANCHANG_PLACE): Promise<Panchang | null> {
  "use cache";
  const day = await getJson<Panchang>(`/api/panchang?geonames_id=${geonamesId}`);
  cacheFor(day);
  return day;
}
