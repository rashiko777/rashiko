"use client";

import { memo, useEffect, useMemo, useRef, useState } from "react";

import type { components } from "@/lib/api/schema";

export type SkyBody = components["schemas"]["SkyBody"];

/** Rashis in order from Aries, as written in Devanagari and in English. */
export const RASHIS = [
  ["मेष", "Aries"], ["वृषभ", "Taurus"], ["मिथुन", "Gemini"], ["कर्क", "Cancer"],
  ["सिंह", "Leo"], ["कन्या", "Virgo"], ["तुला", "Libra"], ["वृश्चिक", "Scorpio"],
  ["धनु", "Sagittarius"], ["मकर", "Capricorn"], ["कुम्भ", "Aquarius"], ["मीन", "Pisces"],
] as const;

/** The grahas' traditional short names, as written in Indian charts. */
export const GRAHA_SHORT: Record<string, string> = {
  Sun: "सू", Moon: "चं", Mars: "मं", Mercury: "बु", Jupiter: "गु",
  Venus: "शु", Saturn: "श", Rahu: "रा", Ketu: "के",
};

const C = 500; // centre of the 1000 x 1000 drawing
const R_OUTER = 488;
const R_RASHI_OUT = 470;
const R_RASHI_IN = 392;
const R_NAK_IN = 366;
const R_PLANET = 300;

const rad = (deg: number) => (deg * Math.PI) / 180;
const norm = (deg: number) => ((deg % 360) + 360) % 360;

/** A screen point for longitude ``lon`` with the Lagna on the left (the eastern horizon) and the
 * zodiac running anticlockwise, so the upper half of the circle is the sky above the horizon. */
function point(lon: number, lagna: number, r: number): [number, number] {
  const theta = rad(180 + (lon - lagna));
  // Rounded: the server and the browser must draw identical numbers (hydration).
  const round = (v: number) => Math.round(v * 100) / 100;
  return [round(C + r * Math.cos(theta)), round(C - r * Math.sin(theta))];
}

function arc(fromLon: number, toLon: number, lagna: number, r1: number, r2: number): string {
  const [ax, ay] = point(fromLon, lagna, r1);
  const [bx, by] = point(toLon, lagna, r1);
  const [cx, cy] = point(toLon, lagna, r2);
  const [dx, dy] = point(fromLon, lagna, r2);
  const large = norm(toLon - fromLon) > 180 ? 1 : 0;
  // anticlockwise on screen = sweep 0
  return `M${ax} ${ay} A${r1} ${r1} 0 ${large} 0 ${bx} ${by} L${cx} ${cy} A${r2} ${r2} 0 ${large} 1 ${dx} ${dy}Z`;
}

const ease = (t: number) => (t < 0.5 ? 4 * t * t * t : 1 - (-2 * t + 2) ** 3 / 2);

/** Interpolate along the shorter way round. */
function between(a: number, b: number, t: number): number {
  const d = ((b - a + 540) % 360) - 180;
  return norm(a + d * t);
}

export function useAnimatedBodies(target: readonly SkyBody[], duration = 2600): SkyBody[] {
  const [shown, setShown] = useState<SkyBody[]>([...target]);
  const from = useRef<SkyBody[]>([...target]);
  const current = useRef<SkyBody[]>([...target]);

  useEffect(() => {
    const start = current.current;
    const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (reduce || start.length !== target.length) {
      current.current = [...target];
      setShown([...target]);
      return;
    }
    from.current = start;
    let frame = 0;
    const t0 = performance.now();
    const step = (now: number) => {
      const t = Math.min(1, (now - t0) / duration);
      const k = ease(t);
      const next = target.map((b, i) => ({ ...b, longitude: between(from.current[i].longitude, b.longitude, k) }));
      current.current = next;
      setShown(next);
      if (t < 1) frame = requestAnimationFrame(step);
    };
    frame = requestAnimationFrame(step);
    return () => cancelAnimationFrame(frame);
  }, [target, duration]);

  return shown;
}

/** Spread markers that fall close together onto inner rings, so none overlap. */
function placeMarkers(bodies: readonly SkyBody[]): Map<string, number> {
  const planets = bodies.filter((b) => b.name !== "Lagna").sort((a, b) => a.longitude - b.longitude);
  const radius = new Map<string, number>();
  const placed: { lon: number; r: number }[] = [];
  for (const b of planets) {
    let r = R_PLANET;
    while (placed.some((p) => p.r === r && Math.abs(((b.longitude - p.lon + 540) % 360) - 180) < 9)) r -= 62;
    placed.push({ lon: b.longitude, r });
    radius.set(b.name, r);
  }
  return radius;
}

/** The rashi band, nakshatra band and degree scale for a Lagna at 0 Aries (turned by the caller). */
const Dial = memo(function Dial({ highlightSign, moonNak }: { highlightSign: string | null; moonNak: number | null }) {
  return (
    <>
      {RASHIS.map(([, english], i) => {
        const lit = highlightSign === english;
        return (
          <path key={english} d={arc(i * 30, i * 30 + 30, 0, R_RASHI_OUT, R_RASHI_IN)} fill={lit ? "#ee9237" : i % 2 ? "#1b1a1f" : "#1e1e22"} fillOpacity={lit ? 0.28 : 1} stroke="#ee9237" strokeOpacity="0.45" strokeWidth="1.2" />
        );
      })}
      {moonNak !== null && <path d={arc((moonNak * 360) / 27, ((moonNak + 1) * 360) / 27, 0, R_RASHI_IN, R_NAK_IN)} fill="#ee9237" fillOpacity="0.22" />}
      {Array.from({ length: 27 }, (_, i) => {
        const a = (i * 360) / 27;
        const [x1, y1] = point(a, 0, R_RASHI_IN);
        const [x2, y2] = point(a, 0, R_NAK_IN);
        return <line key={i} x1={x1} y1={y1} x2={x2} y2={y2} stroke="#ee9237" strokeOpacity="0.5" strokeWidth="1" />;
      })}
      <circle cx={C} cy={C} r={R_NAK_IN} fill="none" stroke="#ee9237" strokeOpacity="0.5" strokeWidth="1" />
      {Array.from({ length: 360 }, (_, d) => {
        const len = d % 30 === 0 ? 18 : d % 10 === 0 ? 12 : d % 5 === 0 ? 8 : 4;
        const [x1, y1] = point(d, 0, R_OUTER);
        const [x2, y2] = point(d, 0, R_OUTER - len);
        return <line key={d} x1={x1} y1={y1} x2={x2} y2={y2} stroke="#ee9237" strokeOpacity={d % 10 === 0 ? 0.85 : 0.45} strokeWidth={d % 30 === 0 ? 2 : 1} />;
      })}
      <circle cx={C} cy={C} r={R_OUTER} fill="none" stroke="#ee9237" strokeOpacity="0.8" strokeWidth="2" />
    </>
  );
});

export const dms = (deg: number) => {
  const total = Math.floor(deg * 3600 + 1e-6);
  return `${Math.floor(total / 3600)}° ${String(Math.floor((total % 3600) / 60)).padStart(2, "0")}′ ${String(total % 60).padStart(2, "0")}″`;
};

/**
 * The sky as an instrument: twelve rashis, twenty-seven nakshatras and a degree scale, with each
 * graha drawn at its exact longitude. When ``bodies`` changes, every graha travels to its new
 * place (the "turn it to my birth" moment).
 */
export function SkyInstrument({
  bodies,
  highlightSign,
  selected,
  onSelect,
  label,
}: {
  bodies: readonly SkyBody[];
  /** English rashi name to light up (e.g. the visitor's Moon sign). */
  highlightSign?: string | null;
  selected: string | null;
  onSelect: (name: string | null) => void;
  label: string;
}) {
  const shown = useAnimatedBodies(bodies);
  const lagna = shown.find((b) => b.name === "Lagna")?.longitude ?? 0;
  const radius = useMemo(() => placeMarkers(shown), [shown]);
  const moon = shown.find((b) => b.name === "Moon");
  const moonNak = moon ? Math.floor(moon.longitude / (360 / 27)) : null;

  return (
    <div role="group" aria-label={label} className="relative h-full w-full select-none">
    <svg viewBox="0 0 1000 1000" aria-hidden className="absolute inset-0 h-full w-full drop-shadow-[0_30px_60px_rgb(0_0_0/0.55)]">
      <defs>
        <radialGradient id="sky-face" cx="50%" cy="50%" r="50%">
          <stop offset="0%" stopColor="#212126" />
          <stop offset="70%" stopColor="#17161a" />
          <stop offset="100%" stopColor="#0f0f11" />
        </radialGradient>
        <linearGradient id="horizon-glow" x1="0" x2="0" y1="0" y2="1">
          <stop offset="0%" stopColor="#ee9237" stopOpacity="0" />
          <stop offset="100%" stopColor="#ee9237" stopOpacity="0.10" />
        </linearGradient>
      </defs>

      {/* face, and the half of the sky below the horizon, a shade darker */}
      <circle cx={C} cy={C} r={R_OUTER} fill="url(#sky-face)" />
      <path d={`M${C - R_RASHI_IN} ${C} A${R_RASHI_IN} ${R_RASHI_IN} 0 0 0 ${C + R_RASHI_IN} ${C}Z`} fill="#09090b" opacity="0.45" />
      <path d={`M${C - R_RASHI_IN} ${C} A${R_RASHI_IN} ${R_RASHI_IN} 0 0 1 ${C + R_RASHI_IN} ${C}Z`} fill="url(#horizon-glow)" />

      {/* The dial is drawn once, the right way up for a Lagna at 0 Aries, and turned as a whole:
          a moving sky costs one transform per frame, not 400 redrawn lines. */}
      <g transform={`rotate(${lagna.toFixed(3)} ${C} ${C})`}>
        <Dial highlightSign={highlightSign ?? null} moonNak={moonNak} />
      </g>
      {/* the sign names stay upright, so they are placed for the real Lagna */}
      {RASHIS.map(([deva, english], i) => {
        const lit = highlightSign === english;
        const [tx, ty] = point(i * 30 + 15, lagna, (R_RASHI_OUT + R_RASHI_IN) / 2);
        return (
          <g key={english}>
            <text x={tx} y={ty - 6} textAnchor="middle" dominantBaseline="middle" className="font-deva" fontSize="30" fill={lit ? "#ffcc99" : "#f4cca4"}>{deva}</text>
            <text x={tx} y={ty + 24} textAnchor="middle" dominantBaseline="middle" fontSize="14" letterSpacing="1" fill="#f4cca4" fillOpacity="0.55">{english}</text>
          </g>
        );
      })}

      {/* the horizon: east (the Lagna) on the left */}
      <line x1={C - R_NAK_IN} y1={C} x2={C + R_NAK_IN} y2={C} stroke="#ee9237" strokeOpacity="0.7" strokeWidth="1.5" strokeDasharray="6 8" />
      <text x={C - R_NAK_IN + 14} y={C - 14} fontSize="17" fill="#f4cca4" fillOpacity="0.8">East (Lagna)</text>
      <text x={C + R_NAK_IN - 14} y={C - 14} fontSize="17" textAnchor="end" fill="#f4cca4" fillOpacity="0.6">West</text>
      <text x={C} y={C - 150} fontSize="15" textAnchor="middle" fill="#f4cca4" fillOpacity="0.45">above the horizon</text>
      <text x={C} y={C + 160} fontSize="15" textAnchor="middle" fill="#f4cca4" fillOpacity="0.35">below the horizon</text>
      <circle cx={C} cy={C} r="5" fill="#ee9237" />

    </svg>

    {/* the planets float above the face of the instrument */}
    <svg viewBox="0 0 1000 1000" className="pointer-events-none absolute inset-0 h-full w-full overflow-visible">
      {/* Lagna pointer */}
      {(() => {
        const [x, y] = point(lagna, lagna, R_OUTER + 2);
        return <path d={`M${x - 2} ${y} l-22 -12 v24z`} fill="#e8356d" />;
      })()}

      {/* the grahas */}
      {shown
        .filter((b) => b.name !== "Lagna")
        .map((b) => {
          const r = radius.get(b.name) ?? R_PLANET;
          const [x, y] = point(b.longitude, lagna, r);
          const [tx, ty] = point(b.longitude, lagna, R_NAK_IN);
          const active = selected === b.name;
          return (
            <g
              key={b.name}
              role="button"
              tabIndex={0}
              aria-label={`${b.name}${b.retrograde ? ", retrograde" : ""}: ${dms(b.degree)} ${b.sign}, ${b.nakshatra} pada ${b.pada}`}
              aria-pressed={active}
              onMouseEnter={() => onSelect(b.name)}
              onFocus={() => onSelect(b.name)}
              onClick={() => onSelect(b.name)}
              onKeyDown={(e) => {
                if (e.key === "Enter" || e.key === " ") {
                  e.preventDefault();
                  onSelect(b.name);
                }
              }}
              className="pointer-events-auto cursor-pointer outline-none"
            >
              <line x1={x} y1={y} x2={tx} y2={ty} stroke="#ee9237" strokeOpacity={active ? 0.9 : 0.35} strokeWidth={active ? 2 : 1} />
              <circle cx={x} cy={y} r="46" fill="transparent" />
              <circle cx={x} cy={y} r={active ? 30 : 26} fill={active ? "#ee9237" : "#0f0f11"} stroke="#ee9237" strokeWidth="2" className="transition-[r] duration-200" />
              <text x={x} y={y + 1} textAnchor="middle" dominantBaseline="middle" className="font-deva" fontSize="24" fill={active ? "#121114" : "#ffcc99"}>
                {GRAHA_SHORT[b.name] ?? b.name.slice(0, 2)}
              </text>
              {b.retrograde && <circle cx={x + 22} cy={y - 22} r="6" fill="#e8356d" stroke="#0f0f11" strokeWidth="2" />}
            </g>
          );
        })}
    </svg>
    </div>
  );
}

/** The selected body's exact place, under the instrument. */
const LIGHT_KM_S = 299_792.458;

/** "384,400 km from the Earth; its light takes 1.3 seconds" (or a node's explanation). */
export function distanceWords(body: SkyBody): string {
  if (!body.distance_km) return "A point where the Moon's path crosses the Sun's, on the Moon's orbit; not a body.";
  const km = body.distance_km;
  const seconds = km / LIGHT_KM_S;
  const light = seconds < 60 ? `${seconds.toFixed(1)} seconds` : seconds < 3600 ? `${(seconds / 60).toFixed(1)} minutes` : `${(seconds / 3600).toFixed(1)} hours`;
  const shown = km < 10_000_000 ? `${Math.round(km).toLocaleString("en-IN")} km` : `${(km / 1_000_000).toLocaleString("en-IN", { maximumFractionDigits: 0 })} million km`;
  return `${shown} from the Earth; its light takes ${light} to reach us.`;
}

export function BodyReadout({ body }: { body: SkyBody | undefined }) {
  if (!body) {
    return <p className="text-[15px] text-ivory/60">Touch a planet to read its exact place.</p>;
  }
  return (
    <p className="text-[15px] text-ivory/85" aria-live="polite">
      <span className="font-semibold text-primary-text">{body.name}</span>
      {body.retrograde ? " (retrograde)" : ""} at {dms(body.degree)} {body.sign}, in {body.nakshatra} pada {body.pada}
      {(body.distance_km || body.name === "Rahu" || body.name === "Ketu") && (
        <span className="block text-[13px] text-ivory/60">{distanceWords(body)}</span>
      )}
    </p>
  );
}
