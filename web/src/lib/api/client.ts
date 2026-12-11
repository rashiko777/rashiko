/**
 * Typed client for the Rashiko API. Types are generated from the server's OpenAPI schema
 * (`pnpm api:types`), so the website cannot drift from what the API accepts and returns.
 *
 * The browser calls `/api/...` on the website's own origin; Next.js forwards it to the API
 * (see `rewrites` in next.config.ts). No cross-site requests, no CORS in production.
 */
import createClient from "openapi-fetch";

import { analyticsHeaders } from "@/lib/analytics";

import type { components, paths } from "./schema";

export const api = createClient<paths>({ baseUrl: "" });
// Our own analytics: lets the API count which features are used (ADR-0016).
api.use({
  onRequest({ request }) {
    for (const [name, value] of Object.entries(analyticsHeaders())) request.headers.set(name, value);
    return request;
  },
});

export type Product = components["schemas"]["ProductOut"];
export type Place = components["schemas"]["PlaceResult"];
export type OrderRequest = components["schemas"]["OrderRequest"];
export type CreatedOrder = components["schemas"]["CreatedOrder"];
export type OrderView = components["schemas"]["OrderView"];
export type CheckoutInfo = components["schemas"]["CheckoutInfo"];

/** The API's error body: `{"error": {"code", "message", "details"}}`. */
export interface ApiError {
  error: { code: string; message: string; details: Record<string, unknown> };
}

export function isApiError(value: unknown): value is ApiError {
  return (
    typeof value === "object" &&
    value !== null &&
    "error" in value &&
    typeof (value as ApiError).error?.code === "string"
  );
}

/** "₹499" from 49900 paise. */
export function formatPrice(amount: number, currency: string): string {
  if (amount === 0) return "Free";
  return new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency,
    maximumFractionDigits: amount % 100 === 0 ? 0 : 2,
  }).format(amount / 100);
}
