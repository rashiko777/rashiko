/**
 * Business details shown on legal pages. Placeholders in [brackets] must be filled in before
 * launch (and the legal pages reviewed by a lawyer).
 */
export const SITE = {
  brand: "Rashiko",
  /** The public address: canonical links, the sitemap and breadcrumbs for search engines. */
  url: "https://rashiko.com",
  /** The free, non-commercial site: no payment, no email, reports downloaded on the site. Set at
   * build time (NEXT_PUBLIC_FREE_SITE=true) together with the server's FREE_ORDERS=true. */
  free: process.env.NEXT_PUBLIC_FREE_SITE === "true",
  /** The site's complete source code (AGPL-3.0, required by the Swiss Ephemeris licence). */
  sourceUrl: "https://github.com/rashiko777/rashiko",
  freeRetentionDays: 30,
  legalName: "[Legal name of the business]",
  address: "[Registered address]",
  contactEmail: "support@rashiko.com",
  grievanceOfficer: "[Name of the grievance officer]",
  governingCity: "[City]",
  retentionDays: 365,
  unpaidExpiryHours: 24,
  expiredRetentionDays: 7,
  lastUpdated: "11 December 2026",
  freeUpdated: "11 December 2026",
  /** The privacy policy changed on its own (the approximate city in visit counts). */
  privacyUpdated: "14 December 2026",
} as const;
