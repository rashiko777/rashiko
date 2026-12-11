import Link from "next/link";

import { formatPrice } from "@/lib/api/client";
import type { Product } from "@/lib/server-api";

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

/** The reports side by side: what each contains and what it costs. */
export function Tiers({ products }: { products: Product[] }) {
  const tiers = [PREVIEW, ...products.map(toTier)];
  return (
    <div className="grid gap-x-8 gap-y-12 sm:grid-cols-2 lg:grid-cols-4">
      {tiers.map((t) => (
        <section key={t.id} aria-labelledby={`tier-${t.id}`}
          className={`flex flex-col border-t-[3px] pt-5 ${t.now ? "border-ink" : "border-dashed border-turmeric"}`}>
          <h3 id={`tier-${t.id}`} className="font-display text-xl font-bold">{t.name}</h3>
          <p className={`mt-2 font-display text-3xl font-extrabold ${t.now ? "" : "text-slate"}`}>{t.price}</p>
          <ul className="mt-5 flex-1 space-y-2 text-[15px] leading-snug text-slate">
            {t.lines.map((line) => (
              <li key={line} className="pl-4 -indent-4">
                <span aria-hidden="true" className="mr-2 text-turmeric">◆</span>
                {line}
              </li>
            ))}
          </ul>
          <div className="mt-6 min-h-12">
            {t.note && <p className="mb-3 text-sm text-slate italic">{t.note}</p>}
            {t.action && (
              <Link href={t.action.href}
                className={`inline-block rounded-sm px-5 py-2.5 font-semibold ${t.id === "janma-kundli" ? "bg-turmeric text-ink hover:bg-turmeric-deep hover:text-paper" : "border border-ink/40 text-ink hover:border-ink"}`}>
                {t.action.label}
              </Link>
            )}
          </div>
        </section>
      ))}
    </div>
  );
}
