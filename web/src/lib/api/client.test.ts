import { describe, expect, it } from "vitest";

import { formatPrice, isApiError } from "./client";

describe("formatPrice", () => {
  it("shows whole rupees without decimals", () => {
    expect(formatPrice(49900, "INR")).toBe("₹499");
  });
  it("keeps paise when present", () => {
    expect(formatPrice(49950, "INR")).toBe("₹499.50");
  });
});

describe("isApiError", () => {
  it("recognises the API error shape", () => {
    expect(isApiError({ error: { code: "unknown_place", message: "x", details: {} } })).toBe(true);
    expect(isApiError({ detail: "Not Found" })).toBe(false);
    expect(isApiError(null)).toBe(false);
  });
});
