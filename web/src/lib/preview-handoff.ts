/**
 * Hands a chart made on the home page to the free chart page, so it opens already showing it
 * (no second calculation). Kept in sessionStorage: this tab only, gone when it closes.
 */
import type { Place } from "@/lib/api/client";
import type { components } from "@/lib/api/schema";

const KEY = "rashiko.preview";

export interface Handoff {
  request: components["schemas"]["PreviewRequest"] & { place: Place };
  preview: components["schemas"]["ChartPreview"];
}

export function stashPreview(handoff: Handoff): void {
  try {
    sessionStorage.setItem(KEY, JSON.stringify(handoff));
  } catch {
    // storage blocked: the chart page just starts empty
  }
}

/** The handed-over chart, once (it is removed as it is read). */
export function takePreview(): Handoff | null {
  try {
    const raw = sessionStorage.getItem(KEY);
    sessionStorage.removeItem(KEY);
    return raw ? (JSON.parse(raw) as Handoff) : null;
  } catch {
    return null;
  }
}
