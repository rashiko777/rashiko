/**
 * Server-side reads from the API (server components only). Cached briefly: the home page must
 * not hit the API on every visit, and still shows a sky that is at most a minute old.
 */
import { cacheLife } from "next/cache";
import { connection } from "next/server";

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

/* Each reader below waits for a request (``connection()``) before its cached fetch: the data is
 * live (today's sky, today's horoscope), so it is never baked into the build, where the API is
 * unreachable; between requests it is still served from the cache. Callers sit in <Suspense>. */

export async function getSky(): Promise<SkyNow | null> {
  await connection();
  return cachedSky();
}

async function cachedSky(): Promise<SkyNow | null> {
  "use cache";
  const sky = await getJson<SkyNow>("/api/sky");
  cacheFor(sky);
  return sky;
}

export async function getProducts(): Promise<Product[]> {
  await connection();
  return cachedProducts();
}

async function cachedProducts(): Promise<Product[]> {
  "use cache";
  const products = await getJson<Product[]>("/api/products");
  cacheFor(products);
  return products ?? [];
}

export type Horoscope = components["schemas"]["DailyHoroscope"];
export type SignHoroscope = components["schemas"]["SignHoroscope"];
export type HoroscopeSystem = "vedic" | "western";
export type Panchang = components["schemas"]["DailyPanchang"];

/** Ujjain (see DEFAULT_PLACE in lib/here.ts): until the visitor chooses their own town. */
export const DEFAULT_PANCHANG_PLACE = 1253914;

/** Today's (or tomorrow's) horoscope for all twelve signs. The API works each day out once; a
 * new day shows within minutes of midnight in India. */
export async function getHoroscope(system: HoroscopeSystem, when: "today" | "tomorrow" = "today"): Promise<Horoscope | null> {
  await connection();
  // tomorrow in India, where the horoscope's day is counted (from the API's place, Ujjain)
  const date =
    when === "tomorrow"
      ? new Intl.DateTimeFormat("en-CA", { timeZone: "Asia/Kolkata" }).format(new Date(Date.now() + 86_400_000))
      : undefined;
  return cachedHoroscope(system, date);
}

async function cachedHoroscope(system: HoroscopeSystem, date?: string): Promise<Horoscope | null> {
  "use cache";
  const day = await getJson<Horoscope>(`/api/horoscope/${system}${date ? `?date=${date}` : ""}`);
  cacheFor(day);
  return day;
}

export type PeriodHoroscope = components["schemas"]["PeriodHoroscope"];
export type PeriodSign = components["schemas"]["PeriodSign"];
export type PeriodKind = PeriodHoroscope["kind"];

/** This week's, month's or year's Vedic horoscope (the API works out which period is current). */
export async function getPeriodHoroscope(kind: PeriodKind): Promise<PeriodHoroscope | null> {
  await connection();
  return cachedPeriod(kind);
}

async function cachedPeriod(kind: PeriodKind): Promise<PeriodHoroscope | null> {
  "use cache";
  const period = await getJson<PeriodHoroscope>(`/api/horoscope/vedic/${kind}`);
  cacheFor(period);
  return period;
}

export type NakshatraDay = components["schemas"]["NakshatraDay"];

/** Today's Tara Bala for the 27 birth nakshatras. */
export async function getNakshatraDay(): Promise<NakshatraDay | null> {
  await connection();
  return cachedNakshatraDay();
}

async function cachedNakshatraDay(): Promise<NakshatraDay | null> {
  "use cache";
  const day = await getJson<NakshatraDay>("/api/horoscope/nakshatra");
  cacheFor(day);
  return day;
}

export async function getPanchang(geonamesId: number = DEFAULT_PANCHANG_PLACE): Promise<Panchang | null> {
  await connection();
  return cachedPanchang(geonamesId);
}

async function cachedPanchang(geonamesId: number): Promise<Panchang | null> {
  "use cache";
  const day = await getJson<Panchang>(`/api/panchang?geonames_id=${geonamesId}`);
  cacheFor(day);
  return day;
}
