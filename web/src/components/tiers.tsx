import { ArrowRight, BookOpen, Check, HeartHandshake, ScrollText, Sparkles, type LucideIcon } from "lucide-react";
import Link from "next/link";

import { Button } from "@/components/ui/button";

import { formatPrice } from "@/lib/api/client";
import type { Product } from "@/lib/server-api";
import { cn } from "@/lib/utils";

interface Tier {
  id: string;
  name: string;
  icon: LucideIcon;
  /** The price, or the state ("Free during beta", "Coming soon"), shown as a pill. */
  price: string;
  /** The usual and offer prices ("₹999", "₹499"): the first struck through. */
  prices: [string | null, string] | null;
  intro: string | null;
  lines: string[];
  action: { href: string; label: string; quiet?: boolean } | null;
  note: string | null;
  now: boolean;
}

const ICONS: Record<string, LucideIcon> = {
  "janma-kundli": ScrollText,
  "brihat-kundli": BookOpen,
  "kundli-milan": HeartHandshake,
};

const FREE_KUNDALI: Tier = {
  id: "free",
  name: "Janma Kundali",
  icon: Sparkles,
  price: "Free",
  prices: null,
  intro: "Your personalised Vedic birth chart, created using your exact birth details.",
  lines: [
    "Your detailed Rashi (D1) birth chart",
    "Your Lagna, Moon sign and Nakshatra insights",
    "Planetary positions and significant Yogas",
    "Your current Mahadasha and Antardasha",
    "Instant access, no registration or email required",
  ],
  action: { href: "/preview", label: "Generate My Free Kundali" },
  note: null,
  now: true,
};

function toTier(p: Product): Tier {
  const testing = p.orderable && !p.available;
  const soon = !p.available && !p.orderable;
  return {
    id: p.id,
    name: p.name,
    icon: ICONS[p.id] ?? ScrollText,
    price: soon ? "Coming soon" : p.amount === 0 ? "Free for now" : p.list_amount != null ? "Offer price" : "Price",
    prices: [p.list_amount != null ? formatPrice(p.list_amount, p.currency) : null, formatPrice(p.offer_amount, p.currency)],
    intro: null,
    lines: p.highlights,
    action: p.orderable
      ? { href: `/order?product=${p.id}`, label: testing ? "Order (testing only)" : `Get My ${p.name}` }
      : p.id === "kundli-milan"
        ? { href: "/milan", label: "Try the free guna score", quiet: true }
        : null,
    note: testing
      ? "Not on sale yet: orderable here because this is a development setup."
      : p.available ? p.beta_note ?? null : null,
    now: p.available,
  };
}

/** The free Janma Kundali and the reports side by side: what each contains and what it costs.
 * The Detailed Horoscope is the one we recommend for most people (the whole chart, read area by
 * area). */
export function Tiers({ products }: { products: Product[] }) {
  // The three tiers built first; the rest are on the reports page.
  const shown = products.filter((p) => ["janma-kundli", "brihat-kundli", "kundli-milan"].includes(p.id));
  const tiers = [FREE_KUNDALI, ...shown.map(toTier)];
  return (
    <div className="grid gap-5 sm:grid-cols-2 xl:grid-cols-4">
      {tiers.map((t) => {
        const featured = t.id === "janma-kundli" && t.now;
        const Icon = t.icon;
        return (
          <section
            key={t.id}
            aria-labelledby={`tier-${t.id}`}
            className={cn(
              "relative flex flex-col rounded-2xl border p-6",
              featured
                ? "on-dark night-sky border-[#e9b26a]/70 text-ivory shadow-[0_30px_70px_-30px_rgb(243_163_71/0.6)] xl:-my-3 xl:py-9"
                : "border-border bg-card text-card-foreground",
            )}
          >
            {featured && (
              <span className="absolute -top-3 left-1/2 -translate-x-1/2 rounded-full bg-gold px-3 py-1 text-[12px] font-semibold whitespace-nowrap text-void">
                Our recommendation
              </span>
            )}
            <Icon aria-hidden className={cn("size-7", featured ? "text-gold" : "text-primary-text")} strokeWidth={1.5} />
            <h3 id={`tier-${t.id}`} className={cn("mt-4 font-display text-[1.7rem] leading-tight font-bold", featured && "text-ivory")}>{t.name}</h3>
            <p
              className={cn(
                "mt-3 w-fit rounded-full px-3 py-1 text-[13px] font-semibold",
                featured ? "bg-gold/15 text-gold" : t.now ? "bg-primary/12 text-primary-text" : "bg-muted text-muted-foreground",
              )}
            >
              {t.price}
            </p>
            {t.prices && (
              <p className="mt-3 flex items-baseline gap-2.5">
                {t.prices[0] && <s className={cn("text-[15px]", featured ? "text-ivory/55" : "text-muted-foreground")}>{t.prices[0]}</s>}
                <span className="font-display text-[1.5rem] leading-none font-bold">{t.prices[1]}</span>
              </p>
            )}
            {t.intro && <p className="mt-4 text-[15px] leading-snug">{t.intro}</p>}
            <ul className={cn("mt-5 flex-1 space-y-2.5 text-[15px] leading-snug", featured ? "text-ivory/85" : "text-muted-foreground")}>
              {t.lines.map((line) => (
                <li key={line} className="flex gap-2.5">
                  <Check aria-hidden className={cn("mt-0.5 size-4 shrink-0", featured ? "text-gold" : "text-primary-text")} />
                  <span>{line}</span>
                </li>
              ))}
            </ul>
            <div className="mt-7">
              {t.note && <p className={cn("mb-3 text-[13px]", featured ? "text-ivory/60" : "text-muted-foreground")}>{t.note}</p>}
              {t.action && (
                <Button asChild size="lg" variant={t.action.quiet ? "outline" : "default"} className="w-full">
                  <Link href={t.action.href as "/order"}>
                    {t.action.label} <ArrowRight aria-hidden />
                  </Link>
                </Button>
              )}
            </div>
          </section>
        );
      })}
    </div>
  );
}
