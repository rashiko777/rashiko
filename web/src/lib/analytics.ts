/**
 * Rashiko's own analytics (ADR-0016): a random visitor ID kept in this browser (localStorage,
 * not a cookie) and a visit ID that ends after 30 minutes without activity. Sent only to our
 * own API, never to another company. Browsers that ask not to be tracked (Do Not Track or
 * Global Privacy Control) get no IDs and send nothing. No name, birth detail or order is linked.
 */

const VISITOR = "rashiko.visitor";
const SESSION = "rashiko.visit";
const VISIT_ENDS_AFTER_MS = 30 * 60 * 1000;
/** Set from the dashboard's settings: this browser (the owner's own) is not counted. */
export const NOT_COUNTED = "rashiko.not-counted";

function trackingRefused(): boolean {
  const nav = navigator as Navigator & { globalPrivacyControl?: boolean };
  if (nav.doNotTrack === "1" || nav.globalPrivacyControl === true) return true;
  try {
    return localStorage.getItem(NOT_COUNTED) === "1";
  } catch {
    return false;
  }
}

function stored(storage: Storage, key: string): string | null {
  try {
    return storage.getItem(key);
  } catch {
    return null; // storage blocked (private mode in some browsers)
  }
}

function store(storage: Storage, key: string, value: string): void {
  try {
    storage.setItem(key, value);
  } catch {
    // storage blocked: this page view is still counted, the next one is a new visitor
  }
}

/** The visitor and visit IDs, refreshed on every call; null when tracking is refused. */
export function analyticsIds(now = Date.now()): { visitor: string; session: string } | null {
  if (typeof window === "undefined" || trackingRefused()) return null;
  let visitor = stored(localStorage, VISITOR);
  if (!visitor) {
    visitor = crypto.randomUUID();
    store(localStorage, VISITOR, visitor);
  }
  const [id, last] = (stored(localStorage, SESSION) ?? "").split(" ");
  const session = id && now - Number(last) < VISIT_ENDS_AFTER_MS ? id : crypto.randomUUID();
  store(localStorage, SESSION, `${session} ${now}`);
  return { visitor, session };
}

/** Headers for our own API calls, so the API can count what was used (nothing if refused). */
export function analyticsHeaders(): Record<string, string> {
  const ids = analyticsIds();
  return ids ? { "X-Rashiko-Visitor": ids.visitor, "X-Rashiko-Session": ids.session } : {};
}

let lastReferrer: string | null = null;

/** Count a page view. The referrer is sent only for the first page of a visit to the site. */
export function pageView(path: string): void {
  const headers = analyticsHeaders();
  if (!headers["X-Rashiko-Visitor"]) return;
  const referrer = lastReferrer === null ? document.referrer || null : null;
  lastReferrer = location.href;
  void fetch("/api/events", {
    method: "POST",
    keepalive: true,
    headers: { "Content-Type": "application/json", ...headers },
    body: JSON.stringify({
      name: "page_view",
      path,
      referrer,
      region: Intl.DateTimeFormat().resolvedOptions().timeZone || null,
      language: navigator.language || null,
    }),
  }).catch(() => undefined);
}
