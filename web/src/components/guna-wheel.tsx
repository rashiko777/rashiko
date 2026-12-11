"use client";

import type { components } from "@/lib/api/schema";

type Koota = components["schemas"]["KootaOut"];

const C = 200;
const R = 126;
const GAP = 1.6; // degrees between kootas

const rad = (deg: number) => ((deg - 90) * Math.PI) / 180; // 0 degrees at the top, clockwise
const round = (v: number) => Math.round(v * 100) / 100;
function arc(from: number, to: number, r = R): string {
  const [x1, y1] = [C + r * Math.cos(rad(from)), C + r * Math.sin(rad(from))];
  const [x2, y2] = [C + r * Math.cos(rad(to)), C + r * Math.sin(rad(to))];
  return `M${round(x1)} ${round(y1)} A${r} ${r} 0 ${to - from > 180 ? 1 : 0} 1 ${round(x2)} ${round(y2)}`;
}

export const points = (n: number) => (Number.isInteger(n) ? String(n) : n.toFixed(1));

/**
 * The 36 gunas as a wheel: each koota takes its share of the circle (Varna 1 ... Nadi 8) and
 * fills with the points the couple earn in it. Choose a koota to read its working.
 */
export function GunaWheel({
  kootas, total, maximum, selected, onSelect,
}: {
  kootas: Koota[];
  total: number;
  maximum: number;
  selected: string | null;
  onSelect: (name: string | null) => void;
}) {
  const segments = kootas.map((k, i) => {
    const start = (kootas.slice(0, i).reduce((sum, x) => sum + x.maximum, 0) / maximum) * 360;
    const span = (k.maximum / maximum) * 360;
    return { k, from: start + GAP / 2, to: start + span - GAP / 2 };
  });

  return (
    <svg viewBox="-12 -12 424 424" className="guna-wheel w-full max-w-[22rem]" role="group" aria-label={`${points(total)} of ${maximum} gunas`}>
      <circle cx={C} cy={C} r={R + 30} fill="none" stroke="#ee9237" strokeOpacity="0.25" />
      <circle cx={C} cy={C} r={R - 30} fill="none" stroke="#ee9237" strokeOpacity="0.25" />
      {segments.map(({ k, from, to }, i) => {
        const on = selected === k.name;
        const filled = from + (to - from) * (k.points / k.maximum);
        const mid = (from + to) / 2;
        const lx = C + (R + 52) * Math.cos(rad(mid));
        const ly = C + (R + 52) * Math.sin(rad(mid));
        return (
          <g
            key={k.name}
            role="button"
            tabIndex={0}
            aria-pressed={on}
            aria-label={`${k.name}: ${points(k.points)} of ${k.maximum}`}
            onMouseEnter={() => onSelect(k.name)}
            onFocus={() => onSelect(k.name)}
            onClick={() => onSelect(on ? null : k.name)}
            onKeyDown={(e) => {
              if (e.key === "Enter" || e.key === " ") {
                e.preventDefault();
                onSelect(on ? null : k.name);
              }
            }}
            className="cursor-pointer outline-none"
          >
            <path d={arc(from, to)} fill="none" stroke={on ? "#2d1f3f" : "#20152f"} strokeWidth="48" />
            {k.points > 0 && (
              <path
                d={arc(from, Math.max(filled, from + 0.5))}
                pathLength={1}
                fill="none"
                stroke={k.points === k.maximum ? "#fdaf61" : "#ec8420"}
                strokeWidth={on ? 48 : 40}
                className="guna-fill"
                style={{ animationDelay: `${300 + i * 110}ms` }}
              />
            )}
            {k.points === 0 && <path d={arc(from, to, R)} fill="none" stroke="#e8356d" strokeOpacity="0.55" strokeWidth="3" strokeDasharray="3 5" />}
            <text x={round(lx)} y={round(ly)} textAnchor="middle" dominantBaseline="middle" fontSize="15" fill={on ? "#ffcc99" : "#f4cca4"} fillOpacity={on ? 1 : 0.7}>
              {k.name.replace(" Maitri", "")}
            </text>
          </g>
        );
      })}
      <text x={C} y={C - 6} textAnchor="middle" className="font-display" fontSize="64" fontWeight="700" fill="#ee9237">{points(total)}</text>
      <text x={C} y={C + 28} textAnchor="middle" fontSize="16" fill="#f4cca4" fillOpacity="0.7">of {maximum} gunas</text>
    </svg>
  );
}
