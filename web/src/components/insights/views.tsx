"use client";

import { CircleAlert, CircleCheck, CircleMinus } from "lucide-react";
import { useState } from "react";

import { BirthChart } from "@/components/birth-chart";
import { useMyChart } from "@/lib/me";
import { cn } from "@/lib/utils";

import { BirthGate, type Insight, Section } from "./birth-gate";

const ORD = (n: number) => `${n}${n % 10 === 1 && n !== 11 ? "st" : n % 10 === 2 && n !== 12 ? "nd" : n % 10 === 3 && n !== 13 ? "rd" : "th"}`;

/* ------------------------------------------------------------------ dasha */

function DashaView({ d }: { d: Insight["dasha"] }) {
  const levels = ["Mahadasha (main period)", "Antardasha (sub-period)", "Pratyantar dasha (within it)"];
  return (
    <div className="grid gap-12">
      <Section title="Running now" lead="Vimshottari dasha divides life into periods ruled by the nine planets, starting from the Moon's nakshatra at birth. Each main period holds nine sub-periods.">
        <dl className="on-dark night-sky grid gap-6 rounded-2xl p-6 text-ivory sm:grid-cols-3">
          {d.running.map((lord, i) => (
            <div key={levels[i]} className="border-l border-gold/40 pl-4">
              <dt className="text-[13px] text-ivory/60">{levels[i]}</dt>
              <dd className="mt-1 font-display text-[1.8rem] leading-tight font-bold">{lord}</dd>
              <dd className="text-[14px] text-ivory/70">until {d.until[i]}</dd>
            </div>
          ))}
        </dl>
      </Section>
      <Section title="Every period of your life" lead="Each main period read for your chart: where its planet stands and which houses it rules. Open any period for its sub-periods.">
        <div className="grid gap-3">
          {d.periods.map((p) => (
            <details key={p.title} open={p.running} className={cn("group rounded-xl border bg-card", p.running ? "border-primary ring-1 ring-primary" : "border-border")}>
              <summary className="flex cursor-pointer list-none flex-wrap items-baseline justify-between gap-x-4 gap-y-1 px-5 py-4 [&::-webkit-details-marker]:hidden">
                <span className="font-display text-[1.35rem] font-bold">
                  {p.title}
                  {p.running && <span className="ml-3 rounded-full bg-primary/15 px-2.5 py-0.5 align-middle font-sans text-[12px] font-semibold text-primary-text">Running now</span>}
                </span>
                <span className="text-[14px] text-muted-foreground">{p.dates}</span>
              </summary>
              <div className="grid gap-4 border-t border-border px-5 py-5">
                <p className="text-[15px] font-medium">{p.placement}</p>
                {p.unfolds ? <p className="max-w-3xl text-[16px] leading-relaxed">{p.unfolds}</p> : null}
                {p.paragraphs.map((para, i) => <p key={i} className="max-w-3xl text-[16px] leading-relaxed text-muted-foreground">{para}</p>)}
                <h3 className="mt-2 text-[15px] font-semibold">Sub-periods</h3>
                <p className="max-w-3xl text-[14px] leading-relaxed text-muted-foreground">“For you” is judged from your own chart, by where the sub-period’s planet stands from your rising sign and from the main period’s planet (Brihat Parashara Hora Shastra, chapters 52 to 60). “In general” is what the two planets bring to anyone; where they differ, go by the first.</p>
                <ul className="grid gap-2">
                  {p.subs.map((s) => (
                    <li key={s.title} className={cn("rounded-lg px-4 py-3", s.running ? "bg-primary/10" : "bg-muted/50")}>
                      <div className="flex flex-wrap items-baseline justify-between gap-x-3">
                        <span className="font-semibold">{s.title}{s.running ? " (now)" : ""}</span>
                        <span className="text-[13px] text-muted-foreground">{s.dates}</span>
                      </div>
                      <p className="mt-1 text-[14px] leading-relaxed"><strong>For you: {s.outlook.toLowerCase()}.</strong> {s.judged}</p>
                      <p className="mt-1 text-[14px] leading-relaxed text-muted-foreground"><strong>In general:</strong> {s.text}</p>
                      {s.care && <p className="mt-1 text-[14px] leading-relaxed text-muted-foreground">{s.care}</p>}
                    </li>
                  ))}
                </ul>
              </div>
            </details>
          ))}
        </div>
      </Section>
    </div>
  );
}

export function DashaInsight() {
  return <BirthGate kind="dasha" action="Show my dasha periods">{(d) => <DashaView d={d} />}</BirthGate>;
}

/* ------------------------------------------------------------------ yogas */

function Reading({ r }: { r: Insight["yogas"]["yogas"][number] }) {
  return (
    <article className="rounded-xl border border-border bg-card p-5">
      <h3 className="font-display text-[1.4rem] font-bold">{r.name}</h3>
      {r.paragraphs.map((p, i) => <p key={i} className="mt-2 text-[16px] leading-relaxed text-muted-foreground">{p}</p>)}
      {r.source && <p className="mt-3 text-[13px] text-muted-foreground/80">Source: {r.source}</p>}
    </article>
  );
}

function ManglikBox({ m }: { m: Insight["manglik"]["manglik"] }) {
  return (
    <div className="rounded-xl border border-border bg-card p-5">
      <p className="text-[17px] font-semibold">{m.verdict}</p>
      <dl className="mt-4 grid gap-x-6 gap-y-2 sm:grid-cols-[max-content_1fr]">
        {m.rows.slice(0, -1).map(([k, v]) => (
          <div key={k} className="contents">
            <dt className="text-[14px] font-medium">{k}</dt>
            <dd className="text-[14px] text-muted-foreground">{v}</dd>
          </div>
        ))}
      </dl>
      <p className="mt-4 text-[13px] leading-relaxed text-muted-foreground">{m.definition}</p>
    </div>
  );
}

export function ManglikInsight() {
  return (
    <BirthGate kind="manglik" action="Check for Mangal dosha">
      {(r) => (
        <div className="grid gap-8">
          <ManglikBox m={r.manglik} />
          <div className="max-w-3xl space-y-3 text-[16px] leading-relaxed text-muted-foreground">
            <p>
              Mangal dosha is only one part of matching two charts. Astrologers compare both charts together: a similar
              placement in the partner&rsquo;s chart is traditionally held to balance it, and the full guna milan weighs
              eight qualities of the Moon.
            </p>
            <p>
              <a href="/milan" className="font-semibold text-primary-text underline underline-offset-4">Match two charts with the free guna milan</a>,
              which checks Mangal dosha on both sides.
            </p>
          </div>
        </div>
      )}
    </BirthGate>
  );
}

function YogasView({ y }: { y: Insight["yogas"] }) {
  return (
    <div className="grid gap-12">
      <Section title={`Yogas in your chart (${y.yogas.length})`} lead="Yogas are combinations of planets that classical texts single out for their results. Each one here holds in your chart.">
        {y.yogas.length ? <div className="grid gap-4 md:grid-cols-2">{y.yogas.map((r) => <Reading key={r.name} r={r} />)}</div>
          : <p className="text-muted-foreground">None of the yogas we check holds in this chart. That is common, and says nothing bad.</p>}
      </Section>
      <Section title={`Doshas (${y.doshas.length})`} lead="Doshas are combinations read as challenges. They are described calmly: most have classical exceptions, and none decides a life on its own.">
        {y.doshas.length ? <div className="grid gap-4 md:grid-cols-2">{y.doshas.map((r) => <Reading key={r.name} r={r} />)}</div>
          : <p className="text-muted-foreground">No dosha we check holds in this chart.</p>}
      </Section>
      <Section title="Manglik (Mangal dosha) check">
        <ManglikBox m={y.manglik} />
      </Section>
    </div>
  );
}

export function YogasInsight() {
  return <BirthGate kind="yogas" action="Show my yogas">{(y) => <YogasView y={y} />}</BirthGate>;
}

/* ------------------------------------------------------------------ transits */

function TransitsView({ t }: { t: Insight["transits"] }) {
  return (
    <div className="grid gap-12">
      <Section
        title={`The planets today, ${t.date}, for you`}
        lead="Each planet's current sign counted from your Moon sign (how transits are classically read) and from your Lagna. The classical table marks some houses as good for each planet."
      >
        <ul className="grid gap-3 md:grid-cols-2">
          {t.planets.map((p) => {
            const Icon = p.favourable ? CircleCheck : CircleMinus;
            return (
              <li key={p.planet} className="rounded-xl border border-border bg-card p-5">
                <div className="flex flex-wrap items-baseline justify-between gap-2">
                  <span className="font-display text-[1.35rem] font-bold">{p.planet}{p.retrograde ? " (R)" : ""}</span>
                  <span className="text-[14px] text-muted-foreground">in {p.sign}</span>
                </div>
                <p className="mt-1 text-[14px]">
                  {ORD(p.from_moon)} from your Moon, {ORD(p.from_lagna)} from your Lagna
                </p>
                <p className={cn("mt-2 inline-flex items-center gap-1.5 text-[13px] font-semibold", p.favourable ? "text-[#2f8f5b] dark:text-[#5fd29a]" : "text-muted-foreground")}>
                  <Icon aria-hidden className="size-4" /> {p.favourable ? "A good house for it" : "Not one of its good houses"}
                </p>
                <p className="mt-2 text-[15px] leading-relaxed text-muted-foreground">{p.text}</p>
              </li>
            );
          })}
        </ul>
      </Section>
      <Section title="Sade Sati" lead="Saturn's seven and a half years over the sign before, on and after your Moon sign.">
        <div className="flex gap-3 rounded-xl border border-border bg-card p-5">
          <CircleAlert aria-hidden className="mt-0.5 size-5 shrink-0 text-primary-text" />
          <div>
            <p className="text-[17px] font-semibold">{t.sade_sati.value}</p>
            {t.sade_sati.note && <p className="mt-1 text-[15px] text-muted-foreground">{t.sade_sati.note}</p>}
          </div>
        </div>
      </Section>
      <Section title="The slow planets in the year ahead" lead="Saturn, Jupiter, Rahu and Ketu stay in a sign for a year or more, so they set the longer weather.">
        <div className="grid gap-3">
          {t.slow.map((r) => (
            <article key={`${r.title}-${r.dates}`} className={cn("rounded-xl border bg-card p-5", r.running ? "border-primary" : "border-border")}>
              <div className="flex flex-wrap items-baseline justify-between gap-2">
                <h3 className="font-display text-[1.3rem] font-bold">{r.title}</h3>
                <span className="text-[14px] text-muted-foreground">{r.dates}</span>
              </div>
              <p className="mt-1 text-[14px] font-medium">{r.where}</p>
              <p className="mt-2 text-[15px] leading-relaxed text-muted-foreground">{r.text}</p>
            </article>
          ))}
        </div>
      </Section>
    </div>
  );
}

export function TransitsInsight() {
  return <BirthGate kind="transits" action="Show my transits">{(t) => <TransitsView t={t} />}</BirthGate>;
}

/* ------------------------------------------------------------------ divisional charts */

function VargasView({ v }: { v: Insight["divisional-charts"] }) {
  const me = useMyChart();
  const [style, setStyle] = useState<"north" | "south">(me?.chartStyle ?? "north");
  const [division, setDivision] = useState(v.charts[0]?.division ?? 1);
  const chart = v.charts.find((c) => c.division === division) ?? v.charts[0];
  return (
    <div className="grid grid-cols-[minmax(0,1fr)] gap-8 lg:grid-cols-[16rem_minmax(0,1fr)]">
      <nav aria-label="Divisional charts" className="lg:sticky lg:top-24 lg:self-start">
        <ul className="flex gap-2 overflow-x-auto pb-2 lg:grid lg:overflow-visible lg:pb-0">
          {v.charts.map((c) => (
            <li key={c.division}>
              <button type="button" aria-current={c.division === division}
                onClick={() => setDivision(c.division)}
                className={cn("w-full rounded-lg px-3 py-2 text-left text-[14px] whitespace-nowrap lg:whitespace-normal", c.division === division ? "bg-primary text-primary-foreground" : "hover:bg-muted")}>
                <span className="font-semibold">D{c.division}</span> {c.title.split(":")[0].replace(/\s*\(.*\)/, "")}
              </button>
            </li>
          ))}
        </ul>
      </nav>
      {chart && (
        <section aria-labelledby="varga-title" className="on-dark night-sky self-start rounded-3xl p-5 text-ivory sm:p-8">
          <div className="flex flex-wrap items-start justify-between gap-4">
            <div>
              <h2 id="varga-title" className="font-display text-[1.8rem] leading-tight font-bold text-ivory">{chart.title}</h2>
              {chart.note && <p className="mt-2 max-w-2xl text-[14px] text-ivory/70">{chart.note}</p>}
            </div>
            <div role="tablist" aria-label="Chart style" className="inline-flex rounded-full border border-gold/30 bg-surface/50 p-1">
              {(["north", "south"] as const).map((s) => (
                <button key={s} type="button" role="tab" aria-selected={style === s} onClick={() => setStyle(s)}
                  className={cn("rounded-full px-4 py-1.5 text-[14px] font-semibold", style === s ? "bg-gold text-ink" : "text-ivory/75 hover:text-ivory")}>
                  {s === "north" ? "North Indian" : "South Indian"}
                </button>
              ))}
            </div>
          </div>
          <div className="mt-6">
            <BirthChart key={`${chart.division}-${style}`} bodies={chart.bodies} style={style} signsOnly name={`D${chart.division} chart`} />
          </div>
        </section>
      )}
    </div>
  );
}

export function VargasInsight() {
  return <BirthGate kind="divisional-charts" action="Show my divisional charts">{(v) => <VargasView v={v} />}</BirthGate>;
}
