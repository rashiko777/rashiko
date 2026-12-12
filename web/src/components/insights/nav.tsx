import Link from "next/link";

import { cn } from "@/lib/utils";

export const INSIGHTS = [
  { href: "/insights/dasha", label: "Dasha periods", note: "Which planet's period you are in, and when it changes" },
  { href: "/insights/yogas", label: "Yogas and doshas", note: "The combinations in your chart, explained" },
  { href: "/insights/transits", label: "Transits", note: "Where the planets are today, for you" },
  { href: "/insights/divisional-charts", label: "Divisional charts", note: "D1 to D60, each area of life in its own chart" },
] as const;

export function InsightsNav({ current }: { current: string }) {
  return (
    <nav aria-label="Insights" className="flex flex-wrap gap-2">
      {INSIGHTS.map((i) => (
        <Link key={i.href} href={i.href} aria-current={i.href === current ? "page" : undefined}
          className={cn("rounded-full border px-4 py-1.5 text-[14px] font-medium", i.href === current ? "border-primary bg-primary text-primary-foreground" : "border-border hover:border-primary")}>
          {i.label}
        </Link>
      ))}
    </nav>
  );
}
