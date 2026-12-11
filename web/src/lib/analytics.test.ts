import { afterEach, describe, expect, it, vi } from "vitest";

import { analyticsHeaders, analyticsIds } from "./analytics";

afterEach(() => {
  localStorage.clear();
  vi.unstubAllGlobals();
  vi.restoreAllMocks();
});

describe("analytics IDs", () => {
  it("keeps the visitor and starts a new visit after 30 minutes", () => {
    const first = analyticsIds(1_000_000);
    const soon = analyticsIds(1_000_000 + 29 * 60_000);
    const later = analyticsIds(1_000_000 + 29 * 60_000 + 31 * 60_000);
    expect(first).not.toBeNull();
    expect(soon?.visitor).toBe(first?.visitor);
    expect(soon?.session).toBe(first?.session);
    expect(later?.visitor).toBe(first?.visitor);
    expect(later?.session).not.toBe(first?.session);
  });

  it("sends nothing when the browser asks not to be tracked", () => {
    Object.defineProperty(navigator, "globalPrivacyControl", { value: true, configurable: true });
    expect(analyticsIds()).toBeNull();
    expect(analyticsHeaders()).toEqual({});
    expect(localStorage.length).toBe(0);
    Reflect.deleteProperty(navigator, "globalPrivacyControl");
  });
});
