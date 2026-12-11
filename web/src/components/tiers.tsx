import { Check } from "lucide-react";
import Link from "next/link";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";

import { formatPrice } from "@/lib/api/client";
import type { Product } from "@/lib/server-api";
import { cn } from "@/lib/utils";

interface Tier {
  id: string;
  name: string;
  price: string;
  lines: string[];
  action: { href: string; label: string } | null;
  note: string | null;
  now: boolean;
}

const PREVIEW: Tier = {
  id: "preview",
  name: "Free preview",
  price: "Free",
  lines: ["Your Rasi chart, drawn instantly", "Your personality, read from your Lagna, Moon sign and nakshatra", "The dasha you are running now", "Nothing stored, no email needed"],
  action: { href: "/preview", label: "See my free chart" },
  note: null,
  now: true,
};

function toTier(p: Product): Tier {
  const testing = p.orderable && !p.available;
  return {
    id: p.id,
    name: p.name,
    price: p.amount === 0 ? "Free during beta" : formatPrice(p.amount, p.currency),
    lines: p.highlights,
    action: p.orderable
      ? { href: `/order?product=${p.id}`, label: testing ? "Order (testing only)" : p.amount === 0 ? `Get the ${p.name}` : `Order the ${p.name}` }
      : null,
    note: testing
      ? "Not on sale yet: orderable here because this is a development setup."
      : p.available ? p.beta_note ?? null : p.coming_note ?? "Coming soon.",
    now: p.available,
  };
}

/** The reports side by side: what each contains and what it costs. The Janma Kundli is the one
 * we suggest for most people (the whole chart, read area by area). */
export function Tiers({ products }: { products: Product[] }) {
  const tiers = [PREVIEW, ...products.map(toTier)];
  return (
    <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
      {tiers.map((t) => {
        const featured = t.id === "janma-kundli" && t.now;
        return (
          <section
            key={t.id}
            aria-labelledby={`tier-${t.id}`}
            className={cn(
              "relative flex flex-col rounded-2xl border bg-card p-6 text-card-foreground",
              featured ? "border-primary shadow-[0_24px_60px_-28px_color-mix(in_oklch,var(--primary)_70%,transparent)] ring-1 ring-primary" : "border-border",
              !t.now && "bg-muted/40",
            )}
          >
            {featured && (
              <Badge className="absolute -top-3 left-6">Our suggestion</Badge>
            )}
            <h3 id={`tier-${t.id}`} className="text-lg font-semibold">{t.name}</h3>
            <p className={cn("mt-3 font-display text-4xl font-bold tracking-tight", !t.now && "text-muted-foreground")}>{t.price}</p>
            <ul className="mt-6 flex-1 space-y-2.5 text-[15px] leading-snug text-muted-foreground">
              {t.lines.map((line) => (
                <li key={line} className="flex gap-2.5">
                  <Check aria-hidden className="mt-0.5 size-4 shrink-0 text-primary-text" />
                  <span>{line}</span>
                </li>
              ))}
            </ul>
            <div className="mt-7">
              {t.note && <p className="mb-3 text-sm text-muted-foreground">{t.note}</p>}
              {t.action && (
                <Button asChild size="lg" variant={featured || t.id === "preview" ? "default" : "outline"} className="w-full">
                  <Link href={t.action.href as "/order"}>{t.action.label}</Link>
                </Button>
              )}
            </div>
          </section>
        );
      })}
    </div>
  );
}
