"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useId, useState } from "react";

import { useAdminGuard } from "@/components/studio";
import { ADMIN_WRITE } from "@/lib/admin";
import { composeReading, type QuickParts, TONES } from "@/lib/quick-reading";
import type { RuleData } from "@/lib/rule-form";

interface Choice {
  name: string;
  label: string;
  options: (string | number)[];
  option_labels: string[] | null;
}

interface Pattern {
  name: string;
  title: string;
  sentence: (string | Choice)[];
}

interface Area {
  domain: string;
  title: string;
}

interface Draft {
  id: string | null;
  name: string | null;
  when: RuleData["when"] | null;
  exists: boolean;
  problem: string | null;
}

const firstChoices = (pattern: Pattern): Record<string, string | number> =>
  Object.fromEntries(
    pattern.sentence.filter((p): p is Choice => typeof p !== "string").map((c, i) => [c.name, c.options[Math.min(i, c.options.length - 1)]]),
  );

function Box({ label, hint, value, onChange, rows = 3 }: { label: string; hint?: string; value: string; onChange: (v: string) => void; rows?: number }) {
  const id = useId();
  return (
    <div>
      <label htmlFor={id} className="label">{label}</label>
      {hint && <p className="mb-1 text-sm text-slate">{hint}</p>}
      <textarea id={id} rows={rows} className="field leading-relaxed" maxLength={1500} value={value} onChange={(e) => onChange(e.target.value)} />
    </div>
  );
}

/** The simple way to add a reading: one sentence, one report section, the text in four boxes. */
export function QuickReading() {
  const email = useAdminGuard();
  const router = useRouter();
  const [patterns, setPatterns] = useState<Pattern[]>([]);
  const [areas, setAreas] = useState<Area[]>([]);
  const [pattern, setPattern] = useState<Pattern | null>(null);
  const [choices, setChoices] = useState<Record<string, string | number>>({});
  const [draft, setDraft] = useState<Draft | null>(null);
  const [domain, setDomain] = useState("personality");
  const [tone, setTone] = useState("mixed");
  const [parts, setParts] = useState<QuickParts>({ opening: "", work: "", relationships: "", wellbeing: "", wellbeingLabel: "Health and energy" });
  const [checked, setChecked] = useState<{ key: string; problems: string[]; applies: number; of: number } | null>(null);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    if (!email) return;
    void fetch("/api/admin/quick", { cache: "no-store" })
      .then((r) => r.json())
      .then((info: { patterns: Pattern[]; areas: Area[] }) => {
        setPatterns(info.patterns);
        setAreas(info.areas);
        setPattern(info.patterns[0]);
        setChoices(firstChoices(info.patterns[0]));
      });
  }, [email]);

  // The id, name and condition for the sentence as chosen.
  useEffect(() => {
    if (!pattern) return;
    let active = true;
    void fetch("/api/admin/quick/draft", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ pattern: pattern.name, choices }),
    })
      .then((r) => r.json())
      .then((d: Draft) => active && setDraft(d));
    return () => {
      active = false;
    };
  }, [pattern, choices]);

  const text = composeReading(parts);
  const rule: RuleData | null =
    draft?.id && draft.name && draft.when && !draft.exists
      ? {
          id: draft.id,
          version: 1,
          name: draft.name,
          kind: "placement",
          source: { text: "Brihat Parashara Hora Shastra", chapter: "chapter to be confirmed" },
          school: "parashara",
          when: draft.when,
          effect: { domains: [domain], polarity: tone, strength: "medium" },
          text: draft.id,
          examples: { fires_on: [], not_on: [] },
        }
      : null;

  // Check it (and count the example charts it applies to) shortly after each change.
  // The result is kept with the rule it was for, so a stale result is never shown.
  const ruleKey = JSON.stringify(rule);
  useEffect(() => {
    if (ruleKey === "null") return;
    let active = true;
    const timer = setTimeout(() => {
      void fetch("/api/admin/new-rule/check", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ rule: JSON.parse(ruleKey) }),
      })
        .then((r) => r.json())
        .then((result: { problems: string[]; preview: { holds: boolean }[] | null }) => {
          if (!active) return;
          setChecked({
            key: ruleKey,
            problems: result.problems,
            applies: result.preview?.filter((p) => p.holds).length ?? 0,
            of: result.preview?.length ?? 0,
          });
        });
    }, 300);
    return () => {
      active = false;
      clearTimeout(timer);
    };
  }, [ruleKey]);
  const check = checked?.key === ruleKey ? checked : null;

  if (!email) return <p className="text-slate">Checking your sign-in</p>;
  if (!pattern) return <p className="text-slate">Loading</p>;

  async function save() {
    if (!rule) return;
    setSaving(true);
    const response = await fetch("/api/admin/rules", {
      method: "POST",
      headers: { ...ADMIN_WRITE, "Content-Type": "application/json" },
      body: JSON.stringify({ rule, text }),
    });
    setSaving(false);
    if (response.ok) return router.push(`/dashboard/rule?id=${encodeURIComponent(rule.id)}&saved=rule`);
    const data = (await response.json().catch(() => ({}))) as { error?: { message?: string } };
    setChecked({ key: ruleKey, problems: [data.error?.message ?? "The reading could not be saved."], applies: 0, of: 0 });
  }

  const ready = rule && check && check.problems.length === 0 && parts.opening.trim();
  const area = areas.find((a) => a.domain === domain);

  return (
    <div className="max-w-3xl space-y-10">
      <div>
        <Link href="/dashboard/rules" className="text-slate underline underline-offset-4">All readings</Link>
        <h2 className="mt-3 font-display text-3xl font-bold">Add a reading</h2>
        <p className="mt-1 text-slate">
          Choose what the reading is about and write what it means. It is saved as a draft; another admin approves it before it
          reaches reports. For yogas and other combinations of several conditions, use the{" "}
          <Link href="/dashboard/rule/new" className="underline underline-offset-4">advanced editor</Link>.
        </p>
      </div>

      <section className="space-y-4">
        <h3 className="text-lg font-semibold">1. What is it about?</h3>
        <div>
          <label htmlFor="quick-pattern" className="label">Kind of reading</label>
          <select id="quick-pattern" className="field max-w-md" value={pattern.name}
            onChange={(e) => {
              const next = patterns.find((p) => p.name === e.target.value)!;
              setPattern(next);
              setChoices(firstChoices(next));
            }}>
            {patterns.map((p) => <option key={p.name} value={p.name}>{p.title}</option>)}
          </select>
        </div>
        <p className="flex flex-wrap items-center gap-2 rounded-sm border border-rule bg-surface p-4 text-lg" data-testid="quick-sentence">
          {pattern.sentence.map((part, i) =>
            typeof part === "string" ? (
              <span key={i}>{part}</span>
            ) : (
              <select key={part.name} aria-label={part.label} className="rounded-sm border border-ink/30 bg-paper px-2 py-1 font-semibold"
                value={String(choices[part.name])}
                onChange={(e) => {
                  const value = part.options.find((o) => String(o) === e.target.value)!;
                  setChoices({ ...choices, [part.name]: value });
                }}>
                {part.options.map((o, j) => <option key={String(o)} value={String(o)}>{part.option_labels?.[j] ?? String(o)}</option>)}
              </select>
            ),
          )}
        </p>
        {draft?.problem && <p role="alert" className="text-kumkum">{draft.problem[0].toUpperCase() + draft.problem.slice(1)}.</p>}
        {draft?.exists && draft.id && (
          <p role="status" className="rounded-sm border border-turmeric/50 bg-turmeric/10 p-3">
            A reading for <strong>{draft.name}</strong> already exists.{" "}
            <Link href={`/dashboard/rule?id=${encodeURIComponent(draft.id)}`} className="font-semibold underline underline-offset-4">Open it to edit its text</Link>.
          </p>
        )}
        {rule && <p className="text-slate">New reading: <strong className="text-ink">{rule.name}</strong></p>}
      </section>

      {rule && (
        <>
          <section className="grid gap-4 md:grid-cols-2">
            <h3 className="text-lg font-semibold md:col-span-2">2. Where it appears</h3>
            <div>
              <label htmlFor="quick-area" className="label">Report section</label>
              <select id="quick-area" className="field" value={domain} onChange={(e) => setDomain(e.target.value)}>
                {areas.map((a) => <option key={a.domain} value={a.domain}>{a.title}</option>)}
              </select>
            </div>
            <fieldset>
              <legend className="label">Tone</legend>
              <div className="flex flex-wrap gap-4 pt-2">
                {TONES.map((t) => (
                  <label key={t.value} className="flex items-center gap-1.5 text-[15px]">
                    <input type="radio" name="tone" checked={tone === t.value} onChange={() => setTone(t.value)} className="accent-ink" />
                    {t.label}
                  </label>
                ))}
              </div>
            </fieldset>
            <p className="text-sm text-slate md:col-span-2">
              It appears in the Life Report and Brihat Kundli under &ldquo;{area?.title}&rdquo;, for every chart where it applies.
            </p>
          </section>

          <section className="space-y-4">
            <h3 className="text-lg font-semibold">3. What it says</h3>
            <p className="text-slate">In our own words, calm and specific. Only the first box is required; each filled box becomes a paragraph with its heading in bold.</p>
            <Box label="What it means" hint="Two or three sentences on the placement as a whole." value={parts.opening} rows={4}
              onChange={(v) => setParts({ ...parts, opening: v })} />
            <Box label="Work and money" value={parts.work} onChange={(v) => setParts({ ...parts, work: v })} />
            <Box label="Relationships" value={parts.relationships} onChange={(v) => setParts({ ...parts, relationships: v })} />
            <div className="space-y-2">
              <select aria-label="Heading of the last paragraph" className="rounded-sm border border-rule bg-surface px-2 py-1 text-[15px] font-semibold"
                value={parts.wellbeingLabel} onChange={(e) => setParts({ ...parts, wellbeingLabel: e.target.value as QuickParts["wellbeingLabel"] })}>
                <option>Health and energy</option>
                <option>Mind and mood</option>
              </select>
              <Box label={parts.wellbeingLabel} value={parts.wellbeing} onChange={(v) => setParts({ ...parts, wellbeing: v })} />
            </div>
          </section>

          <section className="sticky bottom-0 space-y-3 border-t border-rule bg-paper py-4">
            {check === null ? (
              <p className="text-slate">Checking</p>
            ) : check.problems.length ? (
              <div role="alert">
                <p className="font-semibold text-kumkum">Fix these before saving:</p>
                <ul className="mt-1 ml-5 list-disc text-kumkum">{check.problems.map((p) => <li key={p}>{p}</li>)}</ul>
              </div>
            ) : (
              <p role="status" className="font-semibold">Applies to {check.applies} of the {check.of} example charts.</p>
            )}
            <div className="flex flex-wrap items-center gap-3">
              <button type="button" disabled={saving || !ready}
                className="rounded-[10px] bg-gold px-5 py-2.5 font-semibold text-void hover:bg-[#ffb627] disabled:opacity-60" onClick={save}>
                Save draft
              </button>
              {!parts.opening.trim() && <span className="text-sm text-slate">Write what it means first.</span>}
            </div>
          </section>
        </>
      )}
    </div>
  );
}
