import type { MetadataRoute } from "next";

import { SLUGS } from "@/components/horoscope";
import { STAR_SLUGS } from "@/components/nakshatra-pages";
import { REPORT_IDS } from "@/components/report-pages";
import { SITE } from "@/lib/site";
import { LIVE_MENU } from "@/lib/site-menu";

/** Every page in the menu, each sign's page for each period, and each report's page. */
export default function sitemap(): MetadataRoute.Sitemap {
  const at = (path: string) => new URL(path, SITE.url).toString();
  const pages = new Set<string>(["/"]);
  for (const section of LIVE_MENU) for (const item of section.items) if (!/[?#]/.test(item.href)) pages.add(item.href);
  for (const slug of SLUGS) {
    pages.add(`/rashiphal/${slug}`);
    pages.add(`/rashiphal/${slug}/tomorrow`);
    for (const kind of ["weekly", "monthly", "yearly"]) pages.add(`/rashiphal/${slug}/${kind}`);
    pages.add(`/horoscope/${slug}`);
  }
  for (const star of STAR_SLUGS) pages.add(`/rashiphal/nakshatra/${star}`);
  for (const id of REPORT_IDS) pages.add(`/reports/${id}`);
  for (const path of ["/how-we-check", "/privacy", "/terms", "/refunds", "/contact", "/credits"]) pages.add(path);
  return [...pages].map((path) => ({ url: at(path) }));
}
