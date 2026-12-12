"use client";

import { useEffect, useRef, useState } from "react";

import type { SkyScene } from "@/components/sky-scene";
import { GRAHA_SHORT, SkyInstrument, dms, useAnimatedBodies, type SkyBody } from "@/components/sky-instrument";

function webgl(): boolean {
  try {
    const c = document.createElement("canvas");
    return !!(c.getContext("webgl2") ?? c.getContext("webgl"));
  } catch {
    return false;
  }
}

function fontOf(className: string): string {
  const probe = document.createElement("span");
  probe.className = className;
  probe.style.display = "none";
  document.body.appendChild(probe);
  const family = getComputedStyle(probe).fontFamily;
  probe.remove();
  return family;
}

/**
 * The sky in 3D: drag to turn it, tap a graha to read it. The drawn wheel shows first (and stays
 * on devices without WebGL); the 3D instrument (three.js) loads after the page and fades in.
 * Below it, a row of buttons for the grahas, for a finger or the keyboard.
 */
export function SkySphere({
  bodies,
  highlightSign,
  selected,
  onSelect,
  label,
  className = "",
  wide = false,
}: {
  bodies: readonly SkyBody[];
  highlightSign?: string | null;
  selected: string | null;
  onSelect: (name: string | null) => void;
  label: string;
  className?: string;
  /** A wide stage with soft edges (the home page's hero), instead of a square. */
  wide?: boolean;
}) {
  const host = useRef<HTMLDivElement>(null);
  const scene = useRef<SkyScene | null>(null);
  const [ready, setReady] = useState(false);
  const shown = useAnimatedBodies(bodies);
  const pick = useRef(onSelect);
  useEffect(() => {
    pick.current = onSelect;
  });

  useEffect(() => {
    if (!host.current || !webgl()) return;
    let gone = false;
    let made: SkyScene | null = null;
    const el = host.current;
    void import("@/components/sky-scene").then(async ({ createSkyScene }) => {
      if (gone) return;
      made = await createSkyScene(el, {
        onPick: (name) => pick.current(name),
        fonts: { deva: fontOf("font-deva"), sans: fontOf("font-sans") },
        zoom: wide ? 1.12 : 1,
      });
      if (gone) {
        made.dispose();
        return;
      }
      scene.current = made;
      setReady(true);
    });
    return () => {
      gone = true;
      made?.dispose();
      scene.current = null;
    };
  }, [wide]);

  useEffect(() => scene.current?.setBodies(shown), [shown, ready]);
  useEffect(() => scene.current?.setHighlight(highlightSign ?? null), [highlightSign, ready]);
  useEffect(() => scene.current?.setSelected(selected), [selected, ready]);

  const planets = shown.filter((b) => b.name !== "Lagna");

  return (
    <div className={`min-w-0 ${className}`}>
      <div className={wide ? "sky-stage relative aspect-[4/3] w-full" : "relative aspect-square w-full overflow-hidden"}>
        {!ready && (
          <div className={wide ? "mx-auto aspect-square h-full max-w-full" : undefined}>
            <SkyInstrument bodies={bodies} highlightSign={highlightSign} selected={selected} onSelect={onSelect} label={label} />
          </div>
        )}
        <div
          ref={host}
          aria-hidden
          className={`sky-3d absolute inset-0 transition-opacity duration-700 ${ready ? "opacity-100" : "pointer-events-none opacity-0"}`}
        />
      </div>
      {ready && (
        <div role="group" aria-label={label}>
          <p className="mt-1 text-center text-[12px] text-ivory/50">
            The sky as seen from Earth (at the centre): the band is the zodiac, each planet sits over the sign it is in now.
            Seen facing south, as an Indian chart is drawn, so signs rise in the east (left) and set in the west (right). Drag to turn it.
          </p>
          <ul className="no-scrollbar mt-3 flex snap-x gap-1.5 overflow-x-auto pb-1 sm:flex-wrap sm:justify-center">
            {planets.map((b) => {
              const active = selected === b.name;
              return (
                <li key={b.name} className="snap-start">
                  <button
                    type="button"
                    aria-label={`${b.name}${b.retrograde ? ", retrograde" : ""}: ${dms(b.degree)} ${b.sign}, ${b.nakshatra} pada ${b.pada}`}
                    aria-pressed={active}
                    onMouseEnter={() => onSelect(b.name)}
                    onFocus={() => onSelect(b.name)}
                    onClick={() => onSelect(b.name)}
                    className={`flex min-h-11 items-center gap-1.5 rounded-full border px-3 py-1.5 text-[13px] whitespace-nowrap transition-colors ${
                      active ? "border-gold bg-gold text-void" : "border-ivory/15 bg-ivory/[0.04] text-ivory/85 hover:border-gold/60"
                    }`}
                  >
                    <span aria-hidden className="font-deva text-[15px]">{GRAHA_SHORT[b.name]}</span>
                    {b.name}
                    {b.retrograde && <span aria-hidden className={active ? "text-void/70" : "text-kumkum"}>℞</span>}
                  </button>
                </li>
              );
            })}
          </ul>
        </div>
      )}
    </div>
  );
}
