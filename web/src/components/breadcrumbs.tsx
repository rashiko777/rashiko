import Link from "next/link";

import { SITE } from "@/lib/site";

export interface Crumb {
  label: string;
  /** Omitted for the page itself (the last crumb). */
  href?: string;
}

/** Where a page sits in the site (Home › Horoscope › Aries), with the same trail for search
 * engines (schema.org BreadcrumbList). */
export function Breadcrumbs({ trail, className = "" }: { trail: Crumb[]; className?: string }) {
  const all: Crumb[] = [{ label: "Home", href: "/" }, ...trail];
  const data = {
    "@context": "https://schema.org",
    "@type": "BreadcrumbList",
    itemListElement: all.map((c, i) => ({
      "@type": "ListItem",
      position: i + 1,
      name: c.label,
      ...(c.href ? { item: new URL(c.href, SITE.url).toString() } : {}),
    })),
  };
  return (
    <nav aria-label="Breadcrumb" className={`text-sm text-slate ${className}`}>
      <ol className="flex flex-wrap items-center gap-x-1.5 gap-y-1">
        {all.map((c, i) => (
          <li key={`${c.label}-${i}`} className="flex items-center gap-1.5">
            {i > 0 && <span aria-hidden className="text-slate/60">›</span>}
            {c.href && i < all.length - 1 ? (
              <Link href={c.href} className="hover:text-ink hover:underline">{c.label}</Link>
            ) : (
              <span aria-current="page" className="text-ink">{c.label}</span>
            )}
          </li>
        ))}
      </ol>
      <script type="application/ld+json" dangerouslySetInnerHTML={{ __html: JSON.stringify(data).replace(/</g, "\\u003c") }} />
    </nav>
  );
}
