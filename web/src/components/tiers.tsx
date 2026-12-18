import { Check } from "lucide-react";
import Link from "next/link";

import { formatPrice } from "@/lib/api/client";
import type { Product } from "@/lib/server-api";
import { cn } from "@/lib/utils";

interface Tier {
  id: string;
  name: string;
  hindi: string;
  /** The price, or the state ("Free during beta", "Coming soon"), shown as a pill. */
  price: string;
  /** The usual and offer prices ("₹999", "₹499"): the first struck through. */
  prices: [string | null, string] | null;
  intro: string | null;
  lines: string[];
  action: { href: string; label: string; quiet?: boolean } | null;
  note: string | null;
  now: boolean;
  /** Free today; the price shown applies after the beta. */
  later: boolean;
}

/** Each report's name in Hindi, under the English one. */
const HINDI: Record<string, string> = {
  free: "जन्म कुंडली",
  "janma-kundli": "विस्तृत जन्मपत्री",
  "brihat-kundli": "बृहत् कुंडली",
  "kundli-milan": "कुंडली मिलान",
};

const FREE_KUNDLI: Tier = {
  id: "free",
  name: "Janma Kundli",
  hindi: HINDI.free,
  price: "Free",
  prices: null,
  intro: "Your personalised Vedic birth chart, created using your exact birth details.",
  lines: [
    "Your detailed Rashi (D1) birth chart",
    "Your Lagna, Moon sign and nakshatra insights",
    "Planetary positions and significant yogas",
    "Your current Mahadasha and Antardasha",
    "Instant access, no registration or email required",
  ],
  action: { href: "/preview", label: "Get my free Kundli" },
  note: null,
  now: true,
  later: false,
};

function toTier(p: Product): Tier {
  const testing = p.orderable && !p.available;
  const soon = !p.available && !p.orderable;
  return {
    id: p.id,
    name: p.name,
    hindi: HINDI[p.id] ?? "",
    price: soon ? "Coming soon" : p.amount === 0 ? "Free during beta" : p.list_amount != null ? "Offer price" : "Price",
    prices: [p.list_amount != null ? formatPrice(p.list_amount, p.currency) : null, formatPrice(p.offer_amount, p.currency)],
    intro: null,
    lines: p.highlights,
    action: p.orderable
      ? { href: `/order?product=${p.id}`, label: testing ? "Order (testing only)" : `Get my ${p.name}` }
      : p.id === "kundli-milan"
        ? { href: "/milan", label: "Try the free guna score", quiet: true }
        : null,
    note: testing
      ? "Not on sale yet: orderable here because this is a development setup."
      : p.available ? p.beta_note ?? null : null,
    now: p.available,
    later: p.amount === 0,
  };
}

/** The free Janma Kundli and the reports side by side: what each contains and what it costs.
 * The Detailed Horoscope is the one we recommend for most people (the whole chart, read area by
 * area). */
export function Tiers({ products }: { products: Product[] }) {
  // The three tiers built first; the rest are on the reports page.
  const shown = products.filter((p) => ["janma-kundli", "brihat-kundli", "kundli-milan"].includes(p.id));
  const tiers = [FREE_KUNDLI, ...shown.map(toTier)];
  return (
    <div className="grid gap-5 md:grid-cols-2 xl:grid-cols-4">
      {tiers.map((t) => {
        const featured = t.id === "janma-kundli" && t.now;
        return (
          <section
            key={t.id}
            aria-labelledby={`tier-${t.id}`}
            className={cn(
              "relative flex flex-col rounded-[20px] border p-5 sm:p-6",
              // on a phone the recommendation comes first
              featured
                ? "order-first border-2 border-gold bg-[#2a140b] shadow-[0_0_45px_-12px_rgb(246_139_31/0.5)] md:order-none xl:-mt-4"
                : "border-input bg-card",
            )}
          >
            {featured && (
              <span className="absolute -top-3.5 left-1/2 -translate-x-1/2 rounded-full bg-gold px-3.5 py-1 text-[13px] font-bold whitespace-nowrap text-void">
                Our recommendation
              </span>
            )}
            <h3 id={`tier-${t.id}`} className="font-display text-[1.9rem] leading-tight font-semibold">{t.name}</h3>
            <p lang="hi" className="font-deva text-[16px] text-gold-line">{t.hindi}</p>
            <p className={cn("mt-4 w-fit rounded-full border px-3 py-0.5 text-[13px] font-semibold", t.now ? "border-gold/60 text-[#ffb627]" : "border-input text-muted-foreground")}>
              {t.price}
            </p>
            <p className="mt-3 flex flex-wrap items-baseline gap-x-2.5">
              {t.prices?.[0] && <s className="text-[15px] text-muted-foreground">{t.prices[0]}</s>}
              <span className="font-display text-[2.4rem] leading-none font-semibold">{t.prices ? t.prices[1] : "Free"}</span>
              {t.prices && t.later && <span className="text-[14px] text-muted-foreground">after beta</span>}
            </p>
            {t.intro && <p className="mt-4 text-[15px] leading-relaxed text-ivory/85">{t.intro}</p>}
            <ul className="mt-4 flex-1 space-y-2.5 text-[15px] leading-snug text-ivory/90">
              {t.lines.map((line) => (
                <li key={line} className="flex gap-2.5">
                  <Check aria-hidden className="mt-0.5 size-4 shrink-0 text-[#ffb627]" />
                  <span>{line}</span>
                </li>
              ))}
            </ul>
            <div className="mt-6">
              {t.note && <p className="mb-3 text-[13px] leading-relaxed text-muted-foreground">{t.note}</p>}
              {t.action && (
                <Link href={t.action.href as "/order"} className={cn("cta w-full px-3 text-[16px]", t.action.quiet && "cta-quiet")}>
                  {t.action.label}
                </Link>
              )}
            </div>
          </section>
        );
      })}
    </div>
  );
}
