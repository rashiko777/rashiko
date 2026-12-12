"use client";

import { useState } from "react";

import { dms, GRAHA_SHORT, RASHIS, type SkyBody } from "@/components/sky-instrument";

/** What each house (bhava) is read for, in a few words. */
export const HOUSE_MEANING = [
  "Self, body and temperament",
  "Wealth, family and speech",
  "Courage, siblings and effort",
  "Home, mother and inner peace",
  "Children, intellect and creativity",
  "Health, service and rivals",
  "Partnership and marriage",
  "Longevity, change and hidden matters",
  "Fortune, dharma and the father",
  "Career, action and standing",
  "Gains, friends and wishes fulfilled",
  "Expense, rest, foreign lands and release",
] as const;

const LORD = ["Mars", "Venus", "Mercury", "Moon", "Sun", "Mercury", "Venus", "Mars", "Jupiter", "Saturn", "Saturn", "Jupiter"];

const S = 1000;
type Pt = readonly [number, number];
const A: Pt = [0, 0], B: Pt = [S, 0], Cc: Pt = [S, S], D: Pt = [0, S];
const T: Pt = [S / 2, 0], R: Pt = [S, S / 2], Bm: Pt = [S / 2, S], L: Pt = [0, S / 2], O: Pt = [S / 2, S / 2];
const P1: Pt = [S / 4, S / 4], P2: Pt = [(3 * S) / 4, S / 4], P3: Pt = [(3 * S) / 4, (3 * S) / 4], P4: Pt = [S / 4, (3 * S) / 4];

/** North Indian: houses are fixed (the 1st at the top), signs move with the Lagna. */
const NORTH: Pt[][] = [
  [T, P2, O, P1], [A, T, P1], [A, P1, L], [L, P1, O, P4], [L, P4, D], [D, P4, Bm],
  [Bm, P4, O, P3], [Bm, P3, Cc], [Cc, P3, R], [R, P3, O, P2], [R, P2, B], [B, P2, T],
];

/** South Indian: signs are fixed (Pisces top left, then clockwise), houses move. [col, row]. */
const SOUTH_CELL: Pt[] = [
  [1, 0], [2, 0], [3, 0], [3, 1], [3, 2], [3, 3], [2, 3], [1, 3], [0, 3], [0, 2], [0, 1], [0, 0],
];

const centroid = (pts: Pt[]): Pt => {
  // the triangles' label point sits a little toward their wide side
  const x = pts.reduce((s, p) => s + p[0], 0) / pts.length;
  const y = pts.reduce((s, p) => s + p[1], 0) / pts.length;
  return [x, y];
};

interface House {
  number: number; // 1-12
  sign: number; // 0 = Aries
  shape: { kind: "poly"; pts: Pt[] } | { kind: "rect"; x: number; y: number; w: number; h: number };
  label: Pt;
  bodies: SkyBody[];
}

function houses(bodies: readonly SkyBody[], style: "north" | "south"): House[] {
  const lagna = bodies.find((b) => b.name === "Lagna");
  const lagnaSign = lagna ? Math.floor(lagna.longitude / 30) : 0;
  const planets = bodies.filter((b) => b.name !== "Lagna");
  return Array.from({ length: 12 }, (_, i) => {
    const sign = (lagnaSign + i) % 12;
    const inHouse = planets.filter((b) => Math.floor(b.longitude / 30) === sign);
    if (style === "north") {
      const pts = NORTH[i];
      return { number: i + 1, sign, shape: { kind: "poly", pts }, label: centroid(pts), bodies: inHouse };
    }
    const [col, row] = SOUTH_CELL[sign];
    const w = S / 4;
    return {
      number: i + 1, sign,
      shape: { kind: "rect", x: col * w, y: row * w, w, h: w },
      label: [col * w + w / 2, row * w + w / 2], bodies: inHouse,
    };
  });
}

/**
 * The birth chart, drawn here from the planets' longitudes: every house can be touched or
 * focused to read its sign, lord, meaning and planets. The same houses as the report's chart
 * (whole signs from the Lagna).
 */
export function BirthChart({
  bodies,
  style,
  signsOnly = false,
  name = "Birth chart",
}: {
  bodies: readonly SkyBody[];
  style: "north" | "south";
  /** A divisional chart: planets by sign only (no degrees, nakshatras or house meanings). */
  signsOnly?: boolean;
  name?: string;
}) {
  const list = houses(bodies, style);
  const [active, setActive] = useState(1);
  const house = list[active - 1];
  const lagna = bodies.find((b) => b.name === "Lagna");

  return (
    <div className="@container">
    <div className="grid items-start gap-6 @2xl:grid-cols-[minmax(0,1fr)_minmax(15rem,18rem)]">
      <svg viewBox={`-6 -6 ${S + 12} ${S + 12}`} className="chart-reveal w-full" role="group" aria-label={`${name}, ${style === "north" ? "North" : "South"} Indian style. Choose a house to read it.`}>
        <defs>
          <filter id="chart-glow" x="-20%" y="-20%" width="140%" height="140%">
            <feGaussianBlur stdDeviation="6" result="b" />
            <feMerge><feMergeNode in="b" /><feMergeNode in="SourceGraphic" /></feMerge>
          </filter>
        </defs>
        <rect x="0" y="0" width={S} height={S} fill="#121114" stroke="#ee9237" strokeOpacity="0.7" strokeWidth="3" rx="6" />
        {style === "south" && (
          <rect x={S / 4} y={S / 4} width={S / 2} height={S / 2} fill="#0e0d0f" stroke="#ee9237" strokeOpacity="0.35" strokeWidth="2" />
        )}
        {list.map((h, idx) => {
          const on = h.number === active;
          const name = `House ${h.number}: ${RASHIS[h.sign][1]}${h.bodies.length ? `, ${h.bodies.map((b) => b.name).join(", ")}` : ", empty"}`;
          const common = {
            role: "button",
            tabIndex: 0,
            "aria-label": name,
            "aria-pressed": on,
            onMouseEnter: () => setActive(h.number),
            onFocus: () => setActive(h.number),
            onClick: () => setActive(h.number),
            className: "chart-house cursor-pointer outline-none",
            style: { animationDelay: `${idx * 45}ms` } as React.CSSProperties,
          };
          const fill = on ? "rgb(212 175 55 / 0.20)" : "transparent";
          const stroke = on ? "#ffcc99" : "#ee9237";
          const [lx, ly] = h.label;
          // North: the sign number sits by the house's inner corner, as printed charts have it.
          const signLabel = h.shape.kind === "poly"
            ? (() => {
                const inner = h.shape.pts.length === 4 ? O : h.shape.pts.find((pt) => [P1, P2, P3, P4].includes(pt)) ?? O;
                const k = h.shape.pts.length === 4 ? 0.22 : 0.3;
                return { x: inner[0] + (lx - inner[0]) * k, y: inner[1] + (ly - inner[1]) * k + 10 };
              })()
            : null;
          return (
            <g key={h.number} {...common}>
              {h.shape.kind === "poly" ? (
                <polygon points={h.shape.pts.map((p) => p.join(",")).join(" ")} fill={fill} stroke={stroke} strokeOpacity={on ? 1 : 0.55} strokeWidth={on ? 4 : 2} filter={on ? "url(#chart-glow)" : undefined} className="transition-[fill] duration-300" />
              ) : (
                <rect x={h.shape.x} y={h.shape.y} width={h.shape.w} height={h.shape.h} fill={fill} stroke={stroke} strokeOpacity={on ? 1 : 0.55} strokeWidth={on ? 4 : 2} filter={on ? "url(#chart-glow)" : undefined} className="transition-[fill] duration-300" />
              )}
              {/* sign number (north) or name (south) */}
              {style === "north" && signLabel ? (
                <text x={signLabel.x} y={signLabel.y} textAnchor="middle" fontSize="30" fill="#f4cca4" fillOpacity={on ? 0.95 : 0.5}>{h.sign + 1}</text>
              ) : (
                <text x={lx} y={(h.shape.kind === "rect" ? h.shape.y : 0) + 40} textAnchor="middle" fontSize="26" className="font-deva" fill="#f4cca4" fillOpacity={on ? 0.95 : 0.5}>{RASHIS[h.sign][0]}</text>
              )}
              {h.number === 1 && style === "south" && h.shape.kind === "rect" && (
                <line x1={h.shape.x} y1={h.shape.y + 70} x2={h.shape.x + 70} y2={h.shape.y} stroke="#e8356d" strokeWidth="4" />
              )}
              {h.number === 1 && (
                <text x={lx} y={style === "north" ? ly - 70 : ly - 40} textAnchor="middle" fontSize="26" fontWeight="600" fill="#f29bb1">Lagna</text>
              )}
              {h.bodies.map((b, j) => {
                const per = h.shape.kind === "poly" && h.shape.pts.length === 3 ? 2 : 3;
                const row = Math.floor(j / per);
                const inRow = Math.min(per, h.bodies.length - row * per);
                const x = lx + (j % per - (inRow - 1) / 2) * 74;
                const y = ly - 10 + row * 64 - (Math.ceil(h.bodies.length / per) - 1) * 32;
                return (
                  <g key={b.name} className="chart-planet" style={{ animationDelay: `${600 + idx * 45 + j * 60}ms` }}>
                    <circle cx={x} cy={y} r="28" fill={on ? "#ee9237" : "#1b1a1f"} stroke="#ee9237" strokeWidth="2" />
                    <text x={x} y={y + 2} textAnchor="middle" dominantBaseline="middle" fontSize="24" className="font-deva" fill={on ? "#121114" : "#ffcc99"}>{GRAHA_SHORT[b.name]}</text>
                    {b.retrograde && <circle cx={x + 22} cy={y - 22} r="7" fill="#e8356d" />}
                  </g>
                );
              })}
            </g>
          );
        })}
      </svg>

      <div aria-live="polite" className="rounded-2xl border border-gold/30 bg-surface/[0.04] p-5 text-ivory">
        <p className="text-[14px] text-gold">House {house.number}{house.number === 1 && lagna && !signsOnly ? `, the Lagna at ${dms(lagna.degree)}` : house.number === 1 ? ", the Lagna" : ""}</p>
        <p className="mt-1 font-display text-[1.9rem] leading-tight font-bold">
          {RASHIS[house.sign][1]} <span className="font-deva text-[1.4rem] font-normal text-ivory/60">{RASHIS[house.sign][0]}</span>
        </p>
        {!signsOnly && <p className="mt-2 text-[15px] text-ivory/80">{HOUSE_MEANING[house.number - 1]}.</p>}
        <p className="mt-1 text-[14px] text-ivory/55">Lord of the sign: {LORD[house.sign]}</p>
        <ul className="mt-4 space-y-2">
          {house.bodies.length === 0 && <li className="text-[15px] text-ivory/55">No planet here. The house is read through its lord.</li>}
          {house.bodies.map((b) => (
            <li key={b.name} className="flex items-baseline justify-between gap-3 border-t border-gold/15 pt-2 text-[15px]">
              <span className="font-semibold text-gold">{b.name}{b.retrograde ? " (R)" : ""}</span>
              {!signsOnly && <span className="text-right text-ivory/80">{dms(b.degree)}, {b.nakshatra} {b.pada}</span>}
            </li>
          ))}
        </ul>
        <p className="mt-5 text-[13px] text-ivory/45">
          {signsOnly ? "Touch or tab through the houses. A divisional chart places each planet by sign only." : "Touch or tab through the houses. The full report reads every one."}
        </p>
      </div>
    </div>
    </div>
  );
}
