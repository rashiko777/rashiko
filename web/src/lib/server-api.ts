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

export async function getSky(): Promise<SkyNow | null> {
  "use cache";
  cacheLife("minutes");
  return getJson<SkyNow>("/api/sky");
}

export async function getProducts(): Promise<Product[]> {
  "use cache";
  cacheLife("minutes");
  return (await getJson<Product[]>("/api/products")) ?? [];
}
