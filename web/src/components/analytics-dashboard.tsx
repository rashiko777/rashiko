"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

import { useAdminGuard } from "@/components/studio";
import type { components } from "@/lib/api/schema";

type Dashboard = components["schemas"]["Dashboard"];
type Count = components["schemas"]["Count"];
type Day = components["schemas"]["Day"];

const RANGES = [
  [7, "7 days"],
  [30, "30 days"],
  [90, "90 days"],
  [365, "12 months"],
] as const;

const number = (n: number) => n.toLocaleString("en-IN");
const shortDate = (iso: string) =>
  new Date(`${iso}T00:00:00`).toLocaleDateString("en-IN", { day: "numeric", month: "short" });
const longDate = (iso: string) =>
  new Date(`${iso}T00:00:00`).toLocaleDateString("en-IN", { weekday: "short", day: "numeric", month: "short", year: "numeric" });

/** Our own analytics (ADR-0016): visitors, what they use and what they download. */
export function AnalyticsDashboard() {
  const email = useAdminGuard();
  const [days, setDays] = useState<number>(30);
  const [board, setBoard] = useState<Dashboard | null>(null);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    if (!email) return;
    let active = true;
    void fetch(`/api/admin/analytics?days=${days}`, { cache: "no-store" })
      .then((r) => (r.ok ? (r.json() as Promise<Dashboard>) : Promise.reject(new Error(String(r.status)))))
      .then((data) => {
        if (!active) return;
        setBoard(data);
        setFailed(false);
      })
      .catch(() => active && setFailed(true));
    return () => {
      active = false;
    };
  }, [email, days]);

  if (!email) return <p className="text-slate">Checking your sign-in</p>;
  return (
    <div className="space-y-8">
      <div>
        <Link href="/admin" className="text-slate underline underline-offset-4">Rule Studio</Link>
        <h2 className="mt-3 font-display text-3xl font-bold">Visitors and usage</h2>
        <p className="mt-1 max-w-3xl text-slate">
          Counted by Rashiko itself, India time. A visitor is one browser: the same person on a phone and a laptop counts
          twice, and browsers that ask not to be tracked are not counted. Bots are left out.
        </p>
      </div>

      <div role="tablist" aria-label="Period" className="flex flex-wrap gap-1">
        {RANGES.map(([value, label]) => (
          <button key={value} type="button" role="tab" aria-selected={days === value} onClick={() => setDays(value)}
            className={`rounded-sm px-3 py-1.5 text-[15px] ${days === value ? "bg-surface text-ivory" : "text-slate hover:text-ink"}`}>
            {label}
          </button>
        ))}
      </div>

      {failed && <p className="text-kumkum">The numbers could not be loaded. Reload the page to try again.</p>}
      {!board && !failed && <p className="text-slate">Loading</p>}
      {board && <Board board={board} />}
    </div>
  );
}

function Board({ board }: { board: Dashboard }) {
  const empty = board.visitors === 0;
  return (
    <div className="space-y-10">
      <p className="text-sm text-slate">{longDate(board.start)} to {longDate(board.end)}</p>
      <dl className="grid grid-cols-1 gap-px overflow-hidden rounded-md border border-rule bg-rule min-[480px]:grid-cols-2 lg:grid-cols-4">
        <Stat label="Visitors" value={board.visitors} note={`${number(board.new_visitors)} new`} />
        <Stat label="Visits" value={board.sessions} note={`${board.pages_per_session} pages a visit`} />
        <Stat label="Page views" value={board.page_views} />
        <Stat label="Downloads" value={board.downloads} note={`by ${number(board.downloaders)} visitors; free charts and reports`} />
      </dl>

      {empty ? (
        <p className="text-slate">Nobody has been counted in this period yet. Counting started when this dashboard went live.</p>
      ) : (
        <>
          <DailyChart days={board.days} />
          <div className="grid grid-cols-1 gap-x-12 gap-y-10 lg:grid-cols-2">
            <Ranked title="What visitors use" rows={board.features} keepZeros />
            <Ranked title="Downloads by report" rows={board.downloads_by_report} />
            <Ranked title="Most viewed pages" rows={board.top_pages} />
            <Ranked title="Where visits came from" rows={board.referrers} />
            <Ranked title="Devices (by visit)" rows={board.devices} />
            <Ranked title="Browsers (by visit)" rows={board.browsers} />
            <Ranked title="Systems (by visit)" rows={board.systems} />
            <Ranked title="Time zones (by visit)" rows={board.regions} />
          </div>
        </>
      )}
    </div>
  );
}

function Stat({ label, value, note }: { label: string; value: number; note?: string }) {
  return (
    <div className="bg-paper px-5 py-4">
      <dt className="text-sm text-slate">{label}</dt>
      <dd className="mt-1 font-display text-4xl font-bold text-ink tabular-nums">{number(value)}</dd>
      {note && <dd className="mt-0.5 text-sm text-slate">{note}</dd>}
    </div>
  );
}

const CHART_H = 180;
const AXIS_W = 36;

/** Visitors per day: one bar a day, hover (or focus) for the day's numbers. */
function DailyChart({ days }: { days: readonly Day[] }) {
  const [hover, setHover] = useState<number | null>(null);
  const [asTable, setAsTable] = useState(false);
  const max = Math.max(1, ...days.map((d) => d.visitors));
  const step = niceStep(max);
  const top = Math.ceil(max / step) * step;
  const ticks = Array.from({ length: top / step + 1 }, (_, i) => i * step);
  const slot = 100 / days.length;
  const shown = hover === null ? null : days[hover];
  const labelEvery = Math.ceil(days.length / 8);

  return (
    <section aria-labelledby="daily-title">
      <div className="flex flex-wrap items-baseline justify-between gap-3">
        <h3 id="daily-title" className="font-display text-2xl font-bold">Visitors per day</h3>
        <button type="button" onClick={() => setAsTable(!asTable)} className="text-sm text-ink underline underline-offset-4">
          {asTable ? "Show as chart" : "Show as table"}
        </button>
      </div>
      {asTable ? (
        <div className="mt-3 max-h-96 overflow-auto">
          <table className="w-full text-sm tabular-nums">
            <thead><tr className="text-left text-slate"><th className="py-1 font-medium">Day</th><th className="py-1 text-right font-medium">Visitors</th><th className="py-1 text-right font-medium">Page views</th><th className="py-1 text-right font-medium">Downloads</th></tr></thead>
            <tbody>
              {days.map((d) => (
                <tr key={d.date} className="border-t border-rule"><td className="py-1">{longDate(d.date)}</td><td className="py-1 text-right">{number(d.visitors)}</td><td className="py-1 text-right">{number(d.page_views)}</td><td className="py-1 text-right">{number(d.downloads)}</td></tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : (
        <div className="relative mt-4" onMouseLeave={() => setHover(null)}>
          <div className="relative" style={{ height: CHART_H, marginLeft: AXIS_W }}>
            {ticks.map((t) => (
              <div key={t} className="absolute inset-x-0 border-t border-rule/70" style={{ bottom: `${(t / top) * 100}%` }}>
                <span className="absolute -top-2.5 right-full pr-2 text-xs text-slate tabular-nums" style={{ width: AXIS_W }}>{number(t)}</span>
              </div>
            ))}
            {days.map((d, i) => (
              <button
                key={d.date}
                type="button"
                aria-label={`${longDate(d.date)}: ${d.visitors} visitors, ${d.page_views} page views, ${d.downloads} downloads`}
                onMouseEnter={() => setHover(i)}
                onFocus={() => setHover(i)}
                onBlur={() => setHover(null)}
                className="absolute inset-y-0 flex items-end justify-center focus-visible:outline-none"
                style={{ left: `${i * slot}%`, width: `${slot}%` }}
              >
                <span
                  className={`block rounded-t-[4px] ${hover === i ? "bg-turmeric-deep" : "bg-deep"}`}
                  style={{ height: `${(d.visitors / top) * 100}%`, width: "calc(100% - 2px)", maxWidth: 28, minHeight: d.visitors ? 2 : 0 }}
                />
              </button>
            ))}
            {shown && hover !== null && (
              <div
                role="status"
                className="pointer-events-none absolute -top-2 z-10 w-max -translate-x-1/2 -translate-y-full rounded-md border border-rule bg-paper px-3 py-2 text-sm shadow-sm"
                style={{ left: `${Math.min(Math.max((hover + 0.5) * slot, 12), 88)}%` }}
              >
                <p className="font-semibold text-ink">{longDate(shown.date)}</p>
                <p className="text-body tabular-nums">{number(shown.visitors)} visitors · {number(shown.page_views)} page views · {number(shown.downloads)} downloads</p>
              </div>
            )}
          </div>
          <div className="relative mt-1.5 h-4 text-xs text-slate" style={{ marginLeft: AXIS_W }}>
            {days.map((d, i) =>
              i % labelEvery === 0 ? (
                <span key={d.date} className="absolute -translate-x-1/2 whitespace-nowrap" style={{ left: `${(i + 0.5) * slot}%` }}>{shortDate(d.date)}</span>
              ) : null,
            )}
          </div>
        </div>
      )}
    </section>
  );
}

function niceStep(max: number): number {
  const rough = max / 4;
  const power = 10 ** Math.floor(Math.log10(rough));
  const unit = [1, 2, 5, 10].find((m) => m * power >= rough) ?? 10;
  return Math.max(1, unit * power);
}

/** A ranked list with a bar for each row, longest first. */
function Ranked({ title, rows, keepZeros = false }: { title: string; rows: readonly Count[]; keepZeros?: boolean }) {
  const shown = keepZeros ? rows : rows.filter((r) => r.value > 0);
  const max = Math.max(1, ...shown.map((r) => r.value));
  return (
    <section>
      <h3 className="font-display text-xl font-bold">{title}</h3>
      {shown.length === 0 ? (
        <p className="mt-2 text-sm text-slate">None in this period.</p>
      ) : (
        <ul className="mt-3 space-y-2">
          {shown.map((r) => (
            <li key={r.label} className="text-sm">
              <div className="flex items-baseline justify-between gap-3">
                <span className="min-w-0 break-words text-ink">{r.label}</span>
                <span className="shrink-0 text-body tabular-nums">{number(r.value)}</span>
              </div>
              <div className="mt-1 h-1.5 rounded-full bg-paper-deep">
                <div className="h-full rounded-full bg-deep" style={{ width: `${(r.value / max) * 100}%` }} />
              </div>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
