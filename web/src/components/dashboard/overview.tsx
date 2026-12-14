"use client";

import { ArrowDownRight, ArrowUpRight, Download, Filter, RotateCcw, X } from "lucide-react";
import { usePathname, useRouter, useSearchParams } from "next/navigation";
import { useEffect, useMemo, useState, useTransition } from "react";
import { Area, AreaChart, Bar, BarChart, CartesianGrid, XAxis, YAxis } from "recharts";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardAction, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { type ChartConfig, ChartContainer, ChartTooltip, ChartTooltipContent } from "@/components/ui/chart";
import { Progress } from "@/components/ui/progress";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Skeleton } from "@/components/ui/skeleton";
import { Tabs, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { ToggleGroup, ToggleGroupItem } from "@/components/ui/toggle-group";
import type { components } from "@/lib/api/schema";
import { cn } from "@/lib/utils";

import { useDashboardSettings } from "./settings";
import { WorldMap } from "./world-map";

type Dashboard = components["schemas"]["Dashboard"];
type Totals = components["schemas"]["Totals"];
type Count = components["schemas"]["Count"];

export const RANGES = [
  ["1", "Today"],
  ["7", "7 days"],
  ["30", "30 days"],
  ["90", "90 days"],
  ["365", "12 months"],
] as const;

const FILTERS = [
  { key: "device", label: "Device", option: "devices" },
  { key: "browser", label: "Browser", option: "browsers" },
  { key: "os", label: "System", option: "systems" },
  { key: "country", label: "Country", option: "countries" },
  { key: "city", label: "City", option: "cities" },
  { key: "region", label: "Region", option: "regions" },
  { key: "source", label: "Source", option: "sources" },
  { key: "page", label: "Page", option: "pages" },
] as const;


const number = (n: number) => n.toLocaleString("en-IN");
const rupees = (paise: number) =>
  (paise / 100).toLocaleString("en-IN", { style: "currency", currency: "INR", maximumFractionDigits: 0 });
const percent = (x: number) => `${Math.round(x * 100)}%`;
const duration = (s: number) => (s < 60 ? `${Math.round(s)}s` : `${Math.floor(s / 60)}m ${Math.round(s % 60)}s`);
const shortDate = (iso: string) =>
  new Date(`${iso}T00:00:00`).toLocaleDateString("en-IN", { day: "numeric", month: "short" });

/** The analytics overview. Range and filters live in the address, so a view can be bookmarked or shared. */
export function Overview() {
  const router = useRouter();
  const pathname = usePathname();
  const params = useSearchParams();
  const [settings] = useDashboardSettings();
  const [pending, startTransition] = useTransition();
  const days = params.get("days") ?? String(settings.days);
  const compare = params.get("compare") !== null ? params.get("compare") !== "0" : settings.compare;
  const query = useMemo(() => {
    const q = new URLSearchParams({ days });
    for (const f of FILTERS) {
      const v = params.get(f.key);
      if (v) q.set(f.key, v);
    }
    return q.toString();
  }, [days, params]);

  const [result, setResult] = useState<{ query: string; board: Dashboard | null; failed: boolean } | null>(null);
  useEffect(() => {
    let active = true;
    void fetch(`/api/admin/analytics?${query}`, { cache: "no-store" })
      .then((r) => (r.ok ? (r.json() as Promise<Dashboard>) : Promise.reject(new Error(String(r.status)))))
      .then((board) => active && setResult({ query, board, failed: false }))
      .catch(() => active && setResult({ query, board: null, failed: true }));
    return () => {
      active = false;
    };
  }, [query]);

  function update(changes: Record<string, string | null>) {
    const next = new URLSearchParams(params.toString());
    for (const [k, v] of Object.entries(changes)) {
      if (v === null || v === "") next.delete(k);
      else next.set(k, v);
    }
    startTransition(() => router.replace(`${pathname}?${next.toString()}` as "/dashboard", { scroll: false }));
  }

  const board = result?.board ?? null;
  const loading = !result || result.query !== query || pending;
  const active = FILTERS.filter((f) => params.get(f.key));

  return (
    <div className="grid gap-4 md:gap-6">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight">Overview</h1>
          <p className="text-sm text-muted-foreground">
            {board ? `${shortDate(board.start)} to ${shortDate(board.end)}, India time` : "Visitors, what they use and what they buy"}
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <ToggleGroup
            type="single"
            variant="outline"
            size="sm"
            value={days}
            onValueChange={(v) => v && update({ days: v })}
            aria-label="Period"
          >
            {RANGES.map(([value, label]) => (
              <ToggleGroupItem key={value} value={value} className="px-3">
                {label}
              </ToggleGroupItem>
            ))}
          </ToggleGroup>
          <Button variant="outline" size="sm" onClick={() => update({ compare: compare ? "0" : "1" })} aria-pressed={compare}>
            {compare ? "Comparing" : "Compare"}
          </Button>
          <Button variant="outline" size="sm" asChild>
            <a href={`/api/admin/analytics?${query}`} download="rashiko-analytics.json">
              <Download /> Export
            </a>
          </Button>
        </div>
      </div>

      <Card className="py-3">
        <CardContent className="flex flex-wrap items-center gap-2 px-3">
          <Filter className="size-4 text-muted-foreground" aria-hidden />
          {FILTERS.map((f) => {
            const value = params.get(f.key);
            const choices = board?.options?.[f.option] ?? [];
            return (
              <Select key={f.key} value={value ?? ""} onValueChange={(v) => update({ [f.key]: v })}>
                <SelectTrigger size="sm" aria-label={f.label} className={cn("min-w-28", value && "border-primary text-foreground")}>
                  <SelectValue placeholder={f.label} />
                </SelectTrigger>
                <SelectContent>
                  {(value && !choices.includes(value) ? [value, ...choices] : choices).map((c) => (
                    <SelectItem key={c} value={c}>
                      {c}
                    </SelectItem>
                  ))}
                  {choices.length === 0 && !value && <div className="px-2 py-1.5 text-sm text-muted-foreground">Nothing yet</div>}
                </SelectContent>
              </Select>
            );
          })}
          {active.length > 0 && (
            <Button
              variant="ghost"
              size="sm"
              onClick={() => update(Object.fromEntries(FILTERS.map((f) => [f.key, null])))}
            >
              <RotateCcw /> Clear filters
            </Button>
          )}
        </CardContent>
        {active.length > 0 && (
          <CardContent className="flex flex-wrap gap-2 px-3">
            {active.map((f) => (
              <Badge key={f.key} variant="secondary" className="gap-1">
                {f.label}: {params.get(f.key)}
                <button type="button" aria-label={`Remove ${f.label} filter`} onClick={() => update({ [f.key]: null })}>
                  <X className="size-3" />
                </button>
              </Badge>
            ))}
          </CardContent>
        )}
      </Card>

      {result?.failed && !loading ? (
        <Card>
          <CardContent>The analytics could not be loaded. Check that the API is running, then reload.</CardContent>
        </Card>
      ) : !board ? (
        <OverviewSkeleton />
      ) : (
        <div className={cn("grid gap-4 transition-opacity md:gap-6", loading && "opacity-60")} aria-busy={loading}>
          <Kpis board={board} compare={compare} />
          <div className="grid gap-4 md:gap-6 xl:grid-cols-3">
            <Traffic board={board} />
            <Funnel steps={board.funnel ?? []} />
          </div>
          <div className="grid gap-4 md:gap-6 lg:grid-cols-2">
            <Revenue board={board} />
            <Timing hours={board.hours ?? []} weekdays={board.weekdays ?? []} />
          </div>
          <div className="grid gap-4 md:gap-6 xl:grid-cols-3">
            <Card className="xl:col-span-2">
              <CardHeader>
                <CardTitle>Where visitors are</CardTitle>
                <CardDescription>Approximate city and country (from the IP address, which is not kept). Click a country or city to filter.</CardDescription>
              </CardHeader>
              <CardContent>
                <WorldMap
                  countries={board.countries ?? []}
                  cities={board.cities ?? []}
                  onPick={(name) => update({ country: name })}
                  onPickCity={(name) => update({ city: name })}
                />
              </CardContent>
            </Card>
            <div className="grid gap-4 md:gap-6">
              <Breakdown
                title="Countries"
                description="Visitors"
                rows={(board.countries ?? []).slice(0, 8).map((c) => ({ label: c.name, value: c.visitors }))}
                onPick={(v) => update({ country: v })}
              />
              <Breakdown
                title="Cities"
                description="Visitors"
                rows={(board.cities ?? []).slice(0, 8).map((c) => ({ label: c.name, value: c.visitors }))}
                onPick={(v) => update({ city: v })}
              />
            </div>
          </div>
          <div className="grid gap-4 md:gap-6 lg:grid-cols-2 xl:grid-cols-3">
            <Breakdown title="Pages" description="Most viewed" rows={board.top_pages} onPick={(v) => update({ page: v })} />
            <Breakdown title="Entry pages" description="Where visits begin" rows={board.entry_pages ?? []} onPick={(v) => update({ page: v })} />
            <Breakdown title="Sources" description="Sites that sent visits" rows={board.referrers} onPick={(v) => update({ source: v })} />
            <Breakdown title="Features" description="What people used" rows={board.features} />
            <Breakdown title="Downloads" description="By report" rows={board.downloads_by_report} />
            <Breakdown title="Regions" description="Time zone of the browser" rows={board.regions} onPick={(v) => update({ region: v })} />
            <Breakdown title="Devices" rows={board.devices} onPick={(v) => update({ device: v })} />
            <Breakdown title="Browsers" rows={board.browsers} onPick={(v) => update({ browser: v })} />
            <Breakdown title="Systems" rows={board.systems} onPick={(v) => update({ os: v })} />
          </div>
        </div>
      )}
    </div>
  );
}

function OverviewSkeleton() {
  return (
    <div className="grid gap-4" aria-busy="true">
      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {Array.from({ length: 4 }, (_, i) => (
          <Skeleton key={i} className="h-32" />
        ))}
      </div>
      <Skeleton className="h-80" />
    </div>
  );
}

const KPIS: { key: keyof Totals; label: string; format: (n: number) => string; lowerIsBetter?: boolean }[] = [
  { key: "visitors", label: "Visitors", format: number },
  { key: "sessions", label: "Visits", format: number },
  { key: "page_views", label: "Page views", format: number },
  { key: "conversions", label: "Converted visits", format: number },
  { key: "downloads", label: "Downloads", format: number },
  { key: "new_visitors", label: "New visitors", format: number },
  { key: "bounce_rate", label: "Bounce rate", format: percent, lowerIsBetter: true },
  { key: "average_duration", label: "Visit length", format: duration },
];

function Delta({ now, before, lowerIsBetter }: { now: number; before: number; lowerIsBetter?: boolean }) {
  if (before === 0) return <span className="text-xs text-muted-foreground">{now === 0 ? "No change" : "New"}</span>;
  const change = (now - before) / before;
  if (Math.abs(change) < 0.005) return <span className="text-xs text-muted-foreground">No change</span>;
  const up = change > 0;
  const good = up !== !!lowerIsBetter;
  const Icon = up ? ArrowUpRight : ArrowDownRight;
  return (
    <Badge variant="outline" className={cn("gap-0.5", good ? "text-success" : "text-destructive")}>
      <Icon className="size-3" aria-hidden />
      {up ? "+" : ""}
      {Math.round(change * 100)}%
    </Badge>
  );
}

function Kpis({ board, compare }: { board: Dashboard; compare: boolean }) {
  const totals = board.totals;
  if (!totals) return null;
  const rate = totals.sessions ? totals.conversions / totals.sessions : 0;
  return (
    <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
      {KPIS.map(({ key, label, format, lowerIsBetter }) => (
        <Card key={key} className="gap-2">
          <CardHeader>
            <CardDescription>{label}</CardDescription>
            <CardTitle className="text-3xl font-semibold tabular-nums">{format(totals[key])}</CardTitle>
            {compare && board.previous && (
              <CardAction>
                <Delta now={totals[key]} before={board.previous[key]} lowerIsBetter={lowerIsBetter} />
              </CardAction>
            )}
          </CardHeader>
          <CardContent className="text-xs text-muted-foreground">
            {compare && board.previous
              ? `${format(board.previous[key])} the period before`
              : key === "conversions"
                ? `${percent(rate)} of visits`
                : " "}
          </CardContent>
        </Card>
      ))}
    </div>
  );
}

const trafficConfig = {
  visitors: { label: "Visitors", color: "var(--chart-1)" },
  page_views: { label: "Page views", color: "var(--chart-2)" },
  sessions: { label: "Visits", color: "var(--chart-1)" },
  downloads: { label: "Downloads", color: "var(--chart-3)" },
  conversions: { label: "Converted visits", color: "var(--chart-3)" },
} satisfies ChartConfig;

type Metric = keyof typeof trafficConfig;

function Traffic({ board }: { board: Dashboard }) {
  const [metric, setMetric] = useState<Metric>("visitors");
  const data = board.days.map((d) => ({ ...d, label: shortDate(d.date) }));
  return (
    <Card className="xl:col-span-2">
      <CardHeader>
        <CardTitle>Traffic</CardTitle>
        <CardDescription>Day by day</CardDescription>
        <CardAction>
          <Tabs value={metric} onValueChange={(v) => setMetric(v as Metric)}>
            <TabsList>
              <TabsTrigger value="visitors">Visitors</TabsTrigger>
              <TabsTrigger value="page_views">Views</TabsTrigger>
              <TabsTrigger value="conversions">Converted</TabsTrigger>
              <TabsTrigger value="downloads">Downloads</TabsTrigger>
            </TabsList>
          </Tabs>
        </CardAction>
      </CardHeader>
      <CardContent>
        <ChartContainer config={trafficConfig} className="aspect-auto h-64 w-full">
          <AreaChart data={data} margin={{ left: 0, right: 8, top: 8 }}>
            <defs>
              <linearGradient id="fill-metric" x1="0" y1="0" x2="0" y2="1">
                <stop offset="5%" stopColor={`var(--color-${metric})`} stopOpacity={0.35} />
                <stop offset="95%" stopColor={`var(--color-${metric})`} stopOpacity={0.02} />
              </linearGradient>
            </defs>
            <CartesianGrid vertical={false} />
            <XAxis dataKey="label" tickLine={false} axisLine={false} tickMargin={8} minTickGap={24} />
            <YAxis tickLine={false} axisLine={false} width={32} allowDecimals={false} />
            <ChartTooltip cursor={false} content={<ChartTooltipContent indicator="line" />} />
            <Area
              dataKey={metric}
              type="monotone"
              stroke={`var(--color-${metric})`}
              strokeWidth={2}
              fill="url(#fill-metric)"
              isAnimationActive={false}
            />
          </AreaChart>
        </ChartContainer>
      </CardContent>
    </Card>
  );
}

function Funnel({ steps }: { steps: Count[] }) {
  const top = steps[0]?.value ?? 0;
  return (
    <Card>
      <CardHeader>
        <CardTitle>Funnel</CardTitle>
        <CardDescription>Visits reaching each step</CardDescription>
      </CardHeader>
      <CardContent className="grid gap-4">
        {steps.map((s, i) => {
          const share = top ? s.value / top : 0;
          const fromPrevious = i > 0 && steps[i - 1].value ? s.value / steps[i - 1].value : null;
          return (
            <div key={s.label} className="grid gap-1.5">
              <div className="flex items-baseline justify-between gap-2 text-sm">
                <span>{s.label}</span>
                <span className="tabular-nums">
                  <span className="font-medium">{number(s.value)}</span>
                  <span className="ml-2 text-xs text-muted-foreground">{percent(share)}</span>
                </span>
              </div>
              <Progress value={share * 100} aria-label={`${s.label}: ${percent(share)} of visits`} />
              {fromPrevious !== null && (
                <span className="text-xs text-muted-foreground">{percent(fromPrevious)} of the step before</span>
              )}
            </div>
          );
        })}
      </CardContent>
    </Card>
  );
}

const PRODUCT_NAMES: Record<string, string> = {
  "janma-kundli": "Detailed Horoscope",
  "brihat-kundli": "Brihat Kundali",
  "kundli-milan": "Kundali Milan",
  "life-report": "Life report (old)",
};

function Revenue({ board }: { board: Dashboard }) {
  const o = board.orders;
  if (!o) return null;
  const data = o.by_product.map((c) => ({
    product: PRODUCT_NAMES[c.label] ?? c.label,
    orders: c.value,
  }));
  return (
    <Card>
      <CardHeader>
        <CardTitle>Orders and revenue</CardTitle>
        <CardDescription>Orders placed in the period (all visits; filters do not apply)</CardDescription>
      </CardHeader>
      <CardContent className="grid gap-5">
        <dl className="grid grid-cols-2 gap-4 sm:grid-cols-4">
          {[
            ["Revenue", rupees(o.revenue)],
            ["Orders", number(o.orders)],
            ["Paid", number(o.paid)],
            ["Average", o.paid ? rupees(o.revenue / o.paid) : "–"],
          ].map(([k, v]) => (
            <div key={k}>
              <dt className="text-xs text-muted-foreground">{k}</dt>
              <dd className="text-xl font-semibold tabular-nums">{v}</dd>
            </div>
          ))}
        </dl>
        {data.length > 0 ? (
          <ChartContainer config={{ orders: { label: "Orders", color: "var(--chart-1)" } }} className="aspect-auto h-40 w-full">
            <BarChart data={data} layout="vertical" margin={{ left: 0, right: 16 }}>
              <XAxis type="number" hide allowDecimals={false} />
              <YAxis type="category" dataKey="product" tickLine={false} axisLine={false} width={110} />
              <ChartTooltip cursor={false} content={<ChartTooltipContent hideLabel />} />
              <Bar dataKey="orders" fill="var(--color-orders)" radius={4} barSize={18} isAnimationActive={false} />
            </BarChart>
          </ChartContainer>
        ) : (
          <p className="text-sm text-muted-foreground">No orders in this period. While the site is free, reports are downloads, shown under Downloads.</p>
        )}
      </CardContent>
    </Card>
  );
}

const WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];

function Timing({ hours, weekdays }: { hours: number[]; weekdays: number[] }) {
  const [view, setView] = useState<"hour" | "weekday">("hour");
  const data =
    view === "hour"
      ? hours.map((v, h) => ({ label: `${String(h).padStart(2, "0")}:00`, views: v }))
      : weekdays.map((v, d) => ({ label: WEEKDAYS[d], views: v }));
  return (
    <Card>
      <CardHeader>
        <CardTitle>When people visit</CardTitle>
        <CardDescription>Page views, India time</CardDescription>
        <CardAction>
          <Tabs value={view} onValueChange={(v) => setView(v as "hour" | "weekday")}>
            <TabsList>
              <TabsTrigger value="hour">Hour</TabsTrigger>
              <TabsTrigger value="weekday">Weekday</TabsTrigger>
            </TabsList>
          </Tabs>
        </CardAction>
      </CardHeader>
      <CardContent>
        <ChartContainer config={{ views: { label: "Page views", color: "var(--chart-2)" } }} className="aspect-auto h-52 w-full">
          <BarChart data={data} margin={{ left: 0, right: 8, top: 8 }}>
            <CartesianGrid vertical={false} />
            <XAxis dataKey="label" tickLine={false} axisLine={false} tickMargin={8} minTickGap={12} />
            <YAxis tickLine={false} axisLine={false} width={32} allowDecimals={false} />
            <ChartTooltip cursor={false} content={<ChartTooltipContent />} />
            <Bar dataKey="views" fill="var(--color-views)" radius={[4, 4, 0, 0]} isAnimationActive={false} />
          </BarChart>
        </ChartContainer>
      </CardContent>
    </Card>
  );
}

function Breakdown({
  title,
  description,
  rows,
  onPick,
}: {
  title: string;
  description?: string;
  rows: Count[];
  onPick?: (value: string) => void;
}) {
  const max = Math.max(1, ...rows.map((r) => r.value));
  return (
    <Card>
      <CardHeader>
        <CardTitle>{title}</CardTitle>
        {description && <CardDescription>{description}</CardDescription>}
      </CardHeader>
      <CardContent>
        {rows.length === 0 ? (
          <p className="text-sm text-muted-foreground">Nothing in this period.</p>
        ) : (
          <ul className="grid gap-1">
            {rows.map((r) => {
              const inner = (
                <>
                  <span
                    aria-hidden
                    className="absolute inset-y-0 left-0 rounded-md bg-primary/12"
                    style={{ width: `${(r.value / max) * 100}%` }}
                  />
                  <span className="relative truncate">{r.label}</span>
                  <span className="relative ml-auto tabular-nums text-muted-foreground">{number(r.value)}</span>
                </>
              );
              const cls = "relative flex w-full items-center gap-3 overflow-hidden rounded-md px-2 py-1.5 text-left text-sm";
              return (
                <li key={r.label}>
                  {onPick ? (
                    <button type="button" className={cn(cls, "hover:bg-muted")} onClick={() => onPick(r.label)} title={`Filter by ${r.label}`}>
                      {inner}
                    </button>
                  ) : (
                    <div className={cls}>{inner}</div>
                  )}
                </li>
              );
            })}
          </ul>
        )}
      </CardContent>
    </Card>
  );
}
