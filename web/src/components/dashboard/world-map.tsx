"use client";

import { geoEqualEarth, geoPath } from "d3-geo";
import type { Feature, Geometry } from "geojson";
import { numericToAlpha2 } from "i18n-iso-countries";
import { useEffect, useMemo, useState } from "react";
import { feature } from "topojson-client";
import type { GeometryCollection, Topology } from "topojson-specification";

import type { components } from "@/lib/api/schema";

type Country = components["schemas"]["Country"];
type City = components["schemas"]["City"];
type Shape = { code: string | undefined; d: string };
type Projected = { shapes: Shape[]; project: (lonLat: [number, number]) => [number, number] | null };
type Hovered = { title: string; visitors: number; visits: number };

const WIDTH = 960;
const HEIGHT = 440;
/** Five steps of one hue (saffron), light to dark on a light card and dim to bright on a dark
 * one: more visitors always reads as more ink. Countries with none stay the card's muted grey. */
const STEPS = 5;
const RAMP =
  "[--m1:oklch(0.93_0.04_62)] [--m2:oklch(0.86_0.08_60)] [--m3:oklch(0.77_0.12_58)] [--m4:oklch(0.67_0.15_55)] [--m5:oklch(0.55_0.15_50)] " +
  "dark:[--m1:oklch(0.36_0.05_60)] dark:[--m2:oklch(0.46_0.08_60)] dark:[--m3:oklch(0.58_0.11_60)] dark:[--m4:oklch(0.7_0.14_62)] dark:[--m5:oklch(0.83_0.15_65)]";

/** Land with no visitors: a quiet grey that still shows the coastlines on either card. */
const NONE = "color-mix(in oklch, var(--muted-foreground) 22%, var(--card))";

/** The step (1..5) for a count, on a log scale so one big country does not wash out the rest. */
function step(value: number, max: number): number {
  if (value <= 0) return 0;
  if (max <= 1) return STEPS;
  return Math.max(1, Math.ceil((STEPS * Math.log(value + 1)) / Math.log(max + 1)));
}

let shapesOnce: Promise<Projected> | null = null;
/** The country outlines (Natural Earth, 1:110m), loaded once, projected to Equal Earth. */
function loadShapes(): Promise<Projected> {
  shapesOnce ??= import("world-atlas/countries-110m.json").then((mod) => {
    const topo = (mod.default ?? mod) as unknown as Topology<{ countries: GeometryCollection }>;
    const all = feature(topo, topo.objects.countries) as unknown as { features: Feature<Geometry>[] };
    const land = all.features.filter((f) => f.id !== "010"); // Antarctica: no visitors, much space
    const projection = geoEqualEarth().fitSize([WIDTH, HEIGHT], { type: "FeatureCollection", features: land });
    const path = geoPath(projection);
    return {
      shapes: land.map((f) => ({ code: numericToAlpha2(String(f.id)), d: path(f) ?? "" })),
      project: (lonLat: [number, number]) => projection(lonLat),
    };
  });
  return shapesOnce;
}

/** Where visitors are: each country shaded by its number of visitors, with a tooltip. Clicking a
 * country filters the dashboard to it. The ranked list beside it carries the same numbers. */
export function WorldMap({
  countries,
  cities = [],
  onPick,
  onPickCity,
}: {
  countries: Country[];
  cities?: City[];
  onPick?: (name: string) => void;
  onPickCity?: (name: string) => void;
}) {
  const [map, setMap] = useState<Projected | null>(null);
  const [hover, setHover] = useState<{ item: Hovered | null; x: number; y: number; flip: boolean } | null>(null);
  useEffect(() => {
    let live = true;
    void loadShapes().then((m) => live && setMap(m));
    return () => {
      live = false;
    };
  }, []);
  const byCode = useMemo(() => new Map(countries.map((c) => [c.code, c])), [countries]);
  const max = Math.max(0, ...countries.map((c) => c.visitors));
  const cityMax = Math.max(1, ...cities.map((c) => c.visitors));

  function track(e: React.MouseEvent<SVGElement>, item: Hovered | null) {
    const box = e.currentTarget.ownerSVGElement?.getBoundingClientRect();
    if (!box) return;
    const x = e.clientX - box.left;
    setHover({ item, x, y: e.clientY - box.top, flip: x > box.width - 190 });
  }

  if (!map) return <div className="aspect-[960/440] w-full animate-pulse rounded-lg bg-muted" />;
  return (
    <div className={`relative ${RAMP}`}>
      <svg
        viewBox={`0 0 ${WIDTH} ${HEIGHT}`}
        className="h-auto w-full"
        role="img"
        aria-label={`World map of visitors by country: ${countries.slice(0, 5).map((c) => `${c.name} ${c.visitors}`).join(", ") || "none yet"}`}
        onMouseLeave={() => setHover(null)}
      >
        {map.shapes.map((s, i) => {
          const c = s.code ? byCode.get(s.code) : undefined;
          const k = c ? step(c.visitors, max) : 0;
          return (
            <path
              key={`${s.code ?? "x"}-${i}`}
              d={s.d}
              fill={k ? `var(--m${k})` : NONE}
              stroke="var(--card)"
              strokeWidth={0.6}
              className={c && onPick ? "cursor-pointer hover:opacity-80" : undefined}
              onMouseMove={(e) => track(e, c ? { title: c.name, visitors: c.visitors, visits: c.visits } : null)}
              onClick={() => c && onPick?.(c.name)}
            />
          );
        })}
        {cities.map((c) => {
          const at = map.project([c.longitude, c.latitude]);
          if (!at) return null;
          return (
            <circle
              key={c.name}
              cx={at[0]}
              cy={at[1]}
              r={2.5 + 7 * Math.sqrt(c.visitors / cityMax)}
              fill="var(--foreground)"
              fillOpacity={0.75}
              stroke="var(--card)"
              strokeWidth={1.5}
              className={onPickCity ? "cursor-pointer hover:fill-opacity-100" : undefined}
              onMouseMove={(e) => track(e, { title: c.name, visitors: c.visitors, visits: c.visits })}
              onClick={() => onPickCity?.(c.name)}
            />
          );
        })}
      </svg>
      {hover?.item && (
        <div
          className="pointer-events-none absolute z-10 rounded-md border bg-popover px-2.5 py-1.5 text-xs text-popover-foreground shadow-md"
          style={hover.flip ? { right: `calc(100% - ${hover.x - 12}px)`, top: hover.y + 12 } : { left: hover.x + 12, top: hover.y + 12 }}
        >
          <p className="font-medium">{hover.item.title}</p>
          <p className="tabular-nums text-muted-foreground">
            {hover.item.visitors.toLocaleString("en-IN")} visitor{hover.item.visitors === 1 ? "" : "s"},{" "}
            {hover.item.visits.toLocaleString("en-IN")} visit{hover.item.visits === 1 ? "" : "s"}
          </p>
        </div>
      )}
      <div className="mt-3 flex items-center gap-2 text-xs text-muted-foreground" aria-hidden>
        <span>Fewer</span>
        {Array.from({ length: STEPS }, (_, i) => (
          <span key={i} className="h-2.5 w-6 rounded-sm" style={{ background: `var(--m${i + 1})` }} />
        ))}
        <span>More visitors</span>
        <span className="ml-3 inline-block h-2.5 w-6 rounded-sm" style={{ background: NONE }} />
        <span>None</span>
        {cities.length > 0 && (
          <>
            <span className="ml-3 inline-block size-2.5 rounded-full bg-foreground/75" />
            <span>City (size: visitors)</span>
          </>
        )}
      </div>
    </div>
  );
}
