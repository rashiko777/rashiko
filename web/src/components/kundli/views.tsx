"use client";

import { BirthChart } from "@/components/birth-chart";
import { BirthGate, type Insight, Section } from "@/components/insights/birth-gate";
import { dms } from "@/components/sky-instrument";
import reference from "@/lib/reference.json";
import { cn } from "@/lib/utils";

type Chart = Insight["chart"];
type Body = Chart["bodies"][number];

const ORD = (n: number) => `${n}${n % 10 === 1 && n !== 11 ? "st" : n % 10 === 2 && n !== 12 ? "nd" : n % 10 === 3 && n !== 13 ? "rd" : "th"}`;
const NAKSHATRA = new Map(reference.nakshatras.map((n) => [n.name, n]));
const signIndex = (b: Body) => Math.floor(b.longitude / 30);

function detail(chart: Chart, label: string) {
  return chart.details.find((d) => d.label === label);
}

/* ------------------------------------------------------------------ the chart, either style */

export function ChartStyleView({ style }: { style: "north" | "south" }) {
  return (
    <BirthGate kind="chart" action="Show my chart">
      {(c) => (
        <div className="grid gap-10 lg:grid-cols-[minmax(0,1fr)_minmax(0,22rem)] lg:items-start">
          <div className="max-w-2xl">
            <BirthChart bodies={c.bodies} style={style} name={`Birth chart (Rasi, D1), ${style === "north" ? "North" : "South"} Indian style`} />
          </div>
          <div className="grid gap-3 text-[15px] leading-relaxed">
            <p><strong>Lagna</strong> {c.subject.lagna}, <strong>Moon</strong> in {c.subject.moon_sign}, <strong>Sun</strong> in {c.sun_sign}.</p>
            <p className="text-slate">Choose any house in the chart to see the planets in it, their degrees and what that house covers.</p>
            <PositionsTable bodies={c.bodies} compact />
          </div>
        </div>
      )}
    </BirthGate>
  );
}

/* ------------------------------------------------------------------ planetary positions */

function PositionsTable({ bodies, compact = false }: { bodies: readonly Body[]; compact?: boolean }) {
  const lagna = bodies.find((b) => b.name === "Lagna");
  return (
    <div className="overflow-x-auto rounded-xl border border-border bg-card">
      <table className="w-full min-w-[20rem] text-left text-[14px]">
        <thead className="border-b border-border text-[13px] text-slate">
          <tr>
            <th scope="col" className="px-3 py-2.5 font-medium">Graha</th>
            <th scope="col" className="px-3 py-2.5 font-medium">Sign</th>
            <th scope="col" className="px-3 py-2.5 font-medium">Degree</th>
            {!compact && <th scope="col" className="px-3 py-2.5 font-medium">Nakshatra, pada</th>}
            {!compact && <th scope="col" className="px-3 py-2.5 font-medium">Nakshatra lord</th>}
            <th scope="col" className="px-3 py-2.5 font-medium">House</th>
          </tr>
        </thead>
        <tbody>
          {bodies.map((b) => (
            <tr key={b.name} className="border-b border-border/60 last:border-0">
              <th scope="row" className="px-3 py-2 font-semibold whitespace-nowrap">
                {b.name}
                {b.retrograde && <span className="ml-1 text-kumkum" title="Retrograde (moving backwards as seen from the Earth)">℞</span>}
              </th>
              <td className="px-3 py-2">{b.sign}</td>
              <td className="px-3 py-2 whitespace-nowrap tabular-nums">{dms(b.degree)}</td>
              {!compact && <td className="px-3 py-2">{b.nakshatra}, {b.pada}</td>}
              {!compact && <td className="px-3 py-2">{NAKSHATRA.get(b.nakshatra)?.lord ?? ""}</td>}
              <td className="px-3 py-2 tabular-nums">{lagna ? ((signIndex(b) - signIndex(lagna) + 12) % 12) + 1 : ""}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export function PositionsView() {
  return (
    <BirthGate kind="chart" action="Show the planetary positions">
      {(c) => (
        <div className="grid gap-6">
          <PositionsTable bodies={c.bodies} />
          <p className="max-w-3xl text-[14px] leading-relaxed text-slate">
            Sidereal positions (Lahiri ayanamsa) for the moment of birth. The degree is within the sign. The house is
            counted from the Lagna&rsquo;s sign as the 1st (whole-sign houses, as the classical texts count them).
            ℞ marks a planet that is retrograde: seen from the Earth it is moving backwards through the zodiac. Rahu
            and Ketu, the Moon&rsquo;s nodes, always move backwards.
          </p>
        </div>
      )}
    </BirthGate>
  );
}

/* ------------------------------------------------------------------ Lagna and Rashi */

function Readings({ chart, topic }: { chart: Chart; topic: "lagna" | "moon-sign" | "moon-nakshatra" }) {
  const readings = chart.personality.filter((r) => r.topic === topic);
  return (
    <>
      {readings.map((r) => (
        <article key={r.heading} className="grid gap-2">
          <h3 className="font-display text-xl font-bold">{r.heading}</h3>
          {r.paragraphs.map((p, i) => <p key={i} className="max-w-3xl leading-relaxed">{p}</p>)}
        </article>
      ))}
    </>
  );
}

export function LagnaRashiView() {
  return (
    <BirthGate kind="chart" action="Show my Lagna and Rashi">
      {(c) => {
        const cards = [
          { title: "Lagna (ascendant)", value: c.subject.lagna, note: "The sign rising in the east at birth: the body, the self, how you meet the world. It changes about every two hours, so it needs the birth time." },
          { title: "Rashi (Moon sign)", value: c.subject.moon_sign, note: "The sign the Moon was in: the mind and feelings. Indian horoscopes (rashiphal) are read by it. It changes about every two and a half days." },
          { title: "Sun sign (Vedic)", value: c.sun_sign, note: "The sign the Sun was in, in the sidereal zodiac. Western Sun signs use the tropical zodiac, so they are usually one sign later." },
        ];
        return (
          <div className="grid gap-12">
            <dl className="on-dark night-sky grid gap-6 rounded-2xl p-6 text-ivory md:grid-cols-3">
              {cards.map((card) => (
                <div key={card.title} className="border-l border-gold/40 pl-4">
                  <dt className="text-[13px] text-ivory/60">{card.title}</dt>
                  <dd className="mt-1 font-display text-[1.8rem] leading-tight font-bold">{card.value}</dd>
                  <dd className="mt-1 text-[14px] leading-snug text-ivory/70">{card.note}</dd>
                </div>
              ))}
            </dl>
            <Section title={`Your Lagna: ${c.subject.lagna}`}>
              <Readings chart={c} topic="lagna" />
            </Section>
            <Section title={`Your Moon sign: ${c.subject.moon_sign}`}>
              <Readings chart={c} topic="moon-sign" />
            </Section>
          </div>
        );
      }}
    </BirthGate>
  );
}

/* ------------------------------------------------------------------ nakshatra finder */

export function NakshatraFinderView() {
  return (
    <BirthGate kind="chart" action="Find my nakshatra">
      {(c) => {
        const moon = c.bodies.find((b) => b.name === "Moon");
        const n = moon ? NAKSHATRA.get(moon.nakshatra) : undefined;
        const facts = [
          ["Nakshatra", moon ? `${moon.nakshatra} (number ${n?.number ?? ""} of 27)` : ""],
          ["Pada (quarter)", moon ? `${ORD(moon.pada)} pada` : ""],
          ["Ruling planet", n?.lord ?? ""],
          ["Deity", n?.deity ?? ""],
          ["Symbol", n?.symbol ?? ""],
          ["Nature", n?.nature ?? ""],
          ["Gana", n?.gana ?? ""],
          ["Nadi", n?.nadi ?? ""],
          ["Yoni (animal)", n?.yoni ?? ""],
          ["Name letters", detail(c, "Name letters (naam akshar)")?.value ?? ""],
        ] as const;
        return (
          <div className="grid gap-12">
            <div className="on-dark night-sky rounded-2xl p-6 text-ivory">
              <p className="text-[13px] text-ivory/60">Your birth nakshatra (janma nakshatra)</p>
              <p className="mt-1 font-display text-[2.4rem] leading-tight font-bold">{moon?.nakshatra}, pada {moon?.pada}</p>
              <p className="mt-1 text-ivory/75">The Moon at {moon ? dms(moon.degree) : ""} {moon?.sign} at the moment of birth.</p>
            </div>
            <dl className="grid gap-x-8 gap-y-4 sm:grid-cols-2">
              {facts.map(([k, v]) => (
                <div key={k} className="border-b border-border pb-3">
                  <dt className="text-[13px] text-slate">{k}</dt>
                  <dd className="mt-0.5 text-[16px] font-semibold first-letter:uppercase">{v}</dd>
                </div>
              ))}
            </dl>
            <Section title="What it says about you">
              <Readings chart={c} topic="moon-nakshatra" />
            </Section>
          </div>
        );
      }}
    </BirthGate>
  );
}

/** All 27, for reference (shown on the nakshatra pages without any birth details). */
export function NakshatraTable({ highlight }: { highlight?: string }) {
  return (
    <div className="overflow-x-auto rounded-xl border border-border bg-card">
      <table className="w-full min-w-[40rem] text-left text-[14px]">
        <thead className="border-b border-border text-[13px] text-slate">
          <tr>
            {["#", "Nakshatra", "From", "Lord", "Deity", "Gana", "Nadi"].map((h) => (
              <th key={h} scope="col" className="px-3 py-2.5 font-medium">{h}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {reference.nakshatras.map((n) => {
            const at = n.from;
            const sign = ["Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo", "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces"][Math.floor(at / 30)];
            return (
              <tr key={n.name} className={cn("border-b border-border/60 last:border-0", n.name === highlight && "bg-gold/10")}>
                <td className="px-3 py-2 tabular-nums text-slate">{n.number}</td>
                <th scope="row" className="px-3 py-2 font-semibold">{n.name}</th>
                <td className="px-3 py-2 whitespace-nowrap tabular-nums">{dms(at % 30)} {sign}</td>
                <td className="px-3 py-2">{n.lord}</td>
                <td className="px-3 py-2 first-letter:uppercase">{n.deity.replace(/^the /, "")}</td>
                <td className="px-3 py-2">{n.gana}</td>
                <td className="px-3 py-2">{n.nadi}</td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}

/* ------------------------------------------------------------------ Sade Sati */

const WHEN_BADGE = {
  past: "bg-muted text-muted-foreground",
  now: "bg-primary/15 text-primary-text",
  future: "bg-gold/15 text-turmeric-deep",
} as const;
const WHEN_WORD = { past: "Past", now: "Running now", future: "Coming" } as const;

export function SadeSatiView() {
  return (
    <BirthGate kind="sade-sati" action="Check my Sade Sati">
      {(s) => {
        const sadeSati = s.periods.filter((p) => p.kind === "Sade Sati");
        return (
          <div className="grid gap-12">
            <div className="on-dark night-sky grid gap-2 rounded-2xl p-6 text-ivory">
              <p className="text-[13px] text-ivory/60">Sade Sati now</p>
              <p className="font-display text-[2rem] leading-tight font-bold">{s.now.value}</p>
              {s.now.note && <p className="max-w-2xl text-ivory/75">{s.now.note}</p>}
              <p className="mt-2 max-w-2xl text-[15px] text-ivory/75">
                Your Moon sign is {s.subject.moon_sign}, so your Sade Sati runs while Saturn passes through {s.signs[0]},{" "}
                {s.signs[1]} and {s.signs[2]}. In your lifetime: {sadeSati.length} Sade Sati
                {sadeSati.length === 1 ? "" : "s"}.
              </p>
            </div>
            <Section
              title="Every Sade Sati and dhaiya of your life"
              lead="Each period from Saturn's first entry to its last exit. When Saturn turns retrograde it can step back into the previous sign, so a phase can come in two or three stays."
            >
              <ol className="grid gap-3">
                {s.periods.map((p) => (
                  <li key={`${p.kind}-${p.start}`}>
                    <details open={p.when === "now"} className={cn("group rounded-xl border bg-card", p.when === "now" ? "border-primary ring-1 ring-primary" : "border-border")}>
                      <summary className="flex cursor-pointer list-none flex-wrap items-baseline justify-between gap-x-4 gap-y-1 px-5 py-4 [&::-webkit-details-marker]:hidden">
                        <span className="font-display text-[1.25rem] font-bold">
                          {p.kind === "Sade Sati" ? "Sade Sati" : `Dhaiya: ${p.kind}`}
                          <span className={cn("ml-3 rounded-full px-2.5 py-0.5 align-middle font-sans text-[12px] font-semibold", WHEN_BADGE[p.when])}>{WHEN_WORD[p.when]}</span>
                        </span>
                        <span className="text-[14px] text-muted-foreground">
                          {p.start} to {p.end}, age {p.age_from} to {p.age_to}
                        </span>
                      </summary>
                      <div className="overflow-x-auto px-5 pb-4">
                        <table className="w-full min-w-[26rem] text-left text-[14px]">
                          <thead className="text-[13px] text-slate">
                            <tr>
                              <th scope="col" className="py-1.5 pr-3 font-medium">Phase</th>
                              <th scope="col" className="py-1.5 pr-3 font-medium">Saturn in</th>
                              <th scope="col" className="py-1.5 pr-3 font-medium">From</th>
                              <th scope="col" className="py-1.5 font-medium">To</th>
                            </tr>
                          </thead>
                          <tbody>
                            {p.stays.map((stay, i) => (
                              <tr key={i} className="border-t border-border/60">
                                <td className="py-1.5 pr-3">{stay.phase}</td>
                                <td className="py-1.5 pr-3">
                                  {stay.sign} <span className="text-slate">({ORD(stay.house_from_moon)} from the Moon{stay.retrograde_return ? ", back by retrograde" : ""})</span>
                                </td>
                                <td className="py-1.5 pr-3 whitespace-nowrap">{stay.start}</td>
                                <td className="py-1.5 whitespace-nowrap">{stay.end}</td>
                              </tr>
                            ))}
                          </tbody>
                        </table>
                      </div>
                    </details>
                  </li>
                ))}
              </ol>
            </Section>
          </div>
        );
      }}
    </BirthGate>
  );
}
