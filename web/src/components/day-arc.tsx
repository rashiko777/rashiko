"use client";

import { useState, useSyncExternalStore } from "react";

import type { components } from "@/lib/api/schema";

type Panchang = components["schemas"]["DailyPanchang"];

const W = 600;
const H = 300;
const CX = W / 2;
const CY = 270;
const R = 240;

const minutes = (hhmm: string) => {
  const [h, m] = hhmm.slice(0, 5).split(":").map(Number);
  return h * 60 + m;
};

/** Minutes past midnight now, in the place's time zone; null on the server (no clock there). */
function useNowMinutes(timezone: string): number | null {
  return useSyncExternalStore(
    (onChange) => {
      const id = setInterval(onChange, 60_000);
      return () => clearInterval(id);
    },
    () => {
      const parts = new Intl.DateTimeFormat("en-GB", { timeZone: timezone, hour: "2-digit", minute: "2-digit", hour12: false }).format(new Date());
      return minutes(parts);
    },
    () => null,
  );
}

/** The day as the Sun's path from sunrise to sunset, with the day's timings on it. */
export function DayArc({ day, today = true }: { day: Panchang; today?: boolean }) {
  const rise = minutes(day.sunrise);
  const set = minutes(day.sunset);
  const now = useNowMinutes(day.timezone);
  const at = (t: number) => {
    const f = Math.min(1, Math.max(0, (t - rise) / (set - rise)));
    const a = Math.PI * (1 - f);
    return [Math.round((CX + R * Math.cos(a)) * 100) / 100, Math.round((CY - R * Math.sin(a)) * 100) / 100] as const;
  };
  const band = (start: string, end: string) => {
    const [x1, y1] = at(minutes(start));
    const [x2, y2] = at(minutes(end));
    return `M${x1} ${y1} A${R} ${R} 0 0 1 ${x2} ${y2}`;
  };
  const marks: { key: string; label: string; start: string; end: string; color: string; width: number }[] = [
    { key: "rahu", label: "Rahu Kaal", start: day.rahu_kaal.start, end: day.rahu_kaal.end, color: "#e8356d", width: 14 },
    { key: "yama", label: "Yamaganda", start: day.yamaganda.start, end: day.yamaganda.end, color: "#8a7360", width: 8 },
    { key: "gulika", label: "Gulika", start: day.gulika.start, end: day.gulika.end, color: "#8a7360", width: 8 },
    { key: "abhijit", label: "Abhijit", start: day.abhijit.start, end: day.abhijit.end, color: "#ee9237", width: 14 },
  ];
  const [probe, setProbe] = useState<number | null>(null);
  const daytime = today && now !== null && now >= rise && now <= set;
  const fmt = (t: number) => `${String(Math.floor(t / 60)).padStart(2, "0")}:${String(Math.round(t % 60)).padStart(2, "0")}`;
  const during = (t: number) =>
    marks.find((m) => minutes(m.start) <= t && t < minutes(m.end))?.label ?? null;

  function scrub(e: React.PointerEvent<SVGSVGElement>) {
    const box = e.currentTarget.getBoundingClientRect();
    const x = ((e.clientX - box.left) / box.width) * W - CX;
    const y = CY - ((e.clientY - box.top) / box.height) * (H + 24);
    const angle = Math.atan2(Math.max(y, 0), x); // 0 at sunset, pi at sunrise
    setProbe(Math.round(rise + (1 - angle / Math.PI) * (set - rise)));
  }
  const probeAt = probe !== null ? at(probe) : null;
  const probeWhat = probe !== null ? during(probe) : null;
  const sun = daytime && now !== null ? at(now) : null;

  return (
    <figure>
      <svg viewBox={`0 0 ${W} ${H + 24}`} role="img" aria-label={`Sunrise ${day.sunrise}, sunset ${day.sunset}; Rahu Kaal ${day.rahu_kaal.start} to ${day.rahu_kaal.end}; Abhijit ${day.abhijit.start} to ${day.abhijit.end}`} className="w-full touch-pan-y" onPointerMove={scrub} onPointerDown={scrub} onPointerLeave={() => setProbe(null)}>
        <line x1={CX - R - 30} y1={CY} x2={CX + R + 30} y2={CY} stroke="#b35f10" strokeOpacity="0.5" strokeWidth="1.5" />
        <path d={`M${CX - R} ${CY} A${R} ${R} 0 0 1 ${CX + R} ${CY}`} fill="none" stroke="var(--muted-foreground)" strokeOpacity="0.28" strokeWidth="14" strokeLinecap="round" />
        {marks.map((m) => (
          <path key={m.key} d={band(m.start, m.end)} fill="none" stroke={m.color} strokeWidth={m.width} strokeLinecap="butt" />
        ))}
        {sun && (
          <g>
            <circle cx={sun[0]} cy={sun[1]} r="16" fill="#ee9237" fillOpacity="0.25" />
            <circle cx={sun[0]} cy={sun[1]} r="9" fill="#ee9237" stroke="#b35f10" strokeWidth="1.5" />
          </g>
        )}
        {probeAt && probe !== null && (
          <g pointerEvents="none">
            <line x1={CX} y1={CY} x2={probeAt[0]} y2={probeAt[1]} stroke="#b35f10" strokeOpacity="0.35" strokeDasharray="4 5" />
            <circle cx={probeAt[0]} cy={probeAt[1]} r="11" fill="var(--background)" stroke="var(--foreground)" strokeWidth="2" />
            <text x={CX} y={CY - 70} textAnchor="middle" fontSize="34" fontWeight="700" fill="var(--foreground)" className="font-display">{fmt(probe)}</text>
            <text x={CX} y={CY - 38} textAnchor="middle" fontSize="17" fill={probeWhat === "Rahu Kaal" ? "#e8356d" : probeWhat === "Abhijit" ? "var(--primary-text)" : "var(--muted-foreground)"}>
              {probeWhat ?? "Clear of Rahu Kaal, Yamaganda and Gulika"}
            </text>
          </g>
        )}
        {!probeAt && (
          <text x={CX} y={CY - 46} textAnchor="middle" fontSize="15" fill="var(--muted-foreground)" fillOpacity="0.8">Point along the arc to read any time</text>
        )}
        <text x={CX - R} y={CY + 22} textAnchor="middle" fontSize="17" fill="var(--muted-foreground)">Sunrise {day.sunrise}</text>
        <text x={CX + R} y={CY + 22} textAnchor="middle" fontSize="17" fill="var(--muted-foreground)">Sunset {day.sunset}</text>
        {(() => {
          const [x, y] = at(minutes(day.abhijit.start));
          return <text x={x} y={y - 18} textAnchor="middle" fontSize="15" fontWeight="600" fill="var(--primary-text)">Abhijit</text>;
        })()}
        {(() => {
          const mid = (minutes(day.rahu_kaal.start) + minutes(day.rahu_kaal.end)) / 2;
          const [x, y] = at(mid);
          return <text x={x + (x - CX) * 0.12} y={y + 34 + (CY - y) * 0.06} textAnchor="middle" fontSize="15" fontWeight="600" fill="#e8356d">Rahu Kaal</text>;
        })()}
      </svg>
      <figcaption className="mt-3 flex flex-wrap justify-center gap-x-6 gap-y-2 text-[14px] text-slate">
        <span className="sr-only">The Sun&rsquo;s path through the day, with the day&rsquo;s timings marked on it.</span>
        {[
          ["#ee9237", "Abhijit, the most auspicious hour"],
          ["#e8356d", "Rahu Kaal, avoided for new beginnings"],
          ["#8a7360", "Yamaganda and Gulika"],
        ].map(([color, text]) => (
          <span key={text} className="inline-flex items-center gap-2">
            <span aria-hidden className="h-2 w-5 rounded-full" style={{ background: color }} />
            {text}
          </span>
        ))}
        {today && now !== null && !daytime && <span>The Sun has set; these are today&rsquo;s timings.</span>}
      </figcaption>
    </figure>
  );
}
