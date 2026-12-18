"use client";

import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { useEffect, useId, useState } from "react";

import { useAdminGuard } from "@/components/studio";
import { ADMIN_WRITE } from "@/lib/admin";
import {
  type BlockSpec,
  DOMAINS,
  type FieldSpec,
  groupParts,
  isGroup,
  newBlock,
  type RawNode,
  type RuleData,
} from "@/lib/rule-form";
import { blockSentence } from "@/lib/rule-text";

interface Preview {
  chart_id: string;
  note: string;
  holds: boolean;
  evidence: string[];
  expected: string | null;
}

const small = "rounded-sm border border-ink/30 px-3 py-1.5 text-[15px] text-ink hover:border-ink";
const quiet = "px-1 text-[15px] text-slate underline underline-offset-4 hover:text-ink";

function Checkboxes({ legend, options, value, onChange, labels }: {
  legend: string;
  options: (string | number)[];
  value: (string | number)[];
  onChange: (next: (string | number)[]) => void;
  labels?: Record<string, string>;
}) {
  const toggle = (option: string | number) =>
    onChange(value.includes(option) ? value.filter((v) => v !== option) : options.filter((o) => o === option || value.includes(o)));
  return (
    <fieldset>
      <legend className="label">{legend}</legend>
      <div className="flex flex-wrap gap-x-4 gap-y-1.5">
        {options.map((option) => (
          <label key={String(option)} className="flex items-center gap-1.5 text-[15px]">
            <input type="checkbox" checked={value.includes(option)} onChange={() => toggle(option)} className="accent-ink" />
            {labels?.[String(option)] ?? String(option)}
          </label>
        ))}
      </div>
    </fieldset>
  );
}

function FieldInput({ field, value, onChange }: { field: FieldSpec; value: unknown; onChange: (v: unknown) => void }) {
  const id = useId();
  switch (field.kind) {
    case "choice":
      return (
        <div>
          <label htmlFor={id} className="label">{field.label}</label>
          <select id={id} className="field" value={String(value)}
            onChange={(e) => onChange(field.options.find((o) => String(o) === e.target.value))}>
            {field.options.map((o) => <option key={String(o)} value={String(o)}>{String(o).replace("_", " ")}</option>)}
          </select>
        </div>
      );
    case "multi":
      return <Checkboxes legend={field.label} options={field.options} value={(value as (string | number)[]) ?? []} onChange={onChange} />;
    case "number":
      return (
        <div>
          <label htmlFor={id} className="label">{field.label}</label>
          <input id={id} type="number" className="field w-32" min={field.minimum ?? undefined} max={field.maximum ?? undefined}
            value={Number(value)} onChange={(e) => onChange(e.target.value === "" ? 0 : Number(e.target.value))} />
        </div>
      );
    case "flag":
      return (
        <label className="flex items-center gap-2 text-[15px]">
          <input type="checkbox" checked={Boolean(value)} onChange={(e) => onChange(e.target.checked)} className="accent-ink" />
          {field.label}
        </label>
      );
    case "groups": {
      const groups = (value as number[][]) ?? [];
      return (
        <fieldset className="space-y-2">
          <legend className="label">{field.label}</legend>
          {groups.map((group, i) => (
            <div key={i} className="flex flex-wrap items-end gap-3">
              <Checkboxes legend={`Group ${i + 1}`} options={field.options} value={group}
                onChange={(next) => onChange(groups.map((g, j) => (j === i ? next : g)))} />
              {groups.length > 1 && (
                <button type="button" className={quiet} onClick={() => onChange(groups.filter((_, j) => j !== i))}>Remove group {i + 1}</button>
              )}
            </div>
          ))}
          <button type="button" className={quiet} onClick={() => onChange([...groups, [field.options[0]]])}>Add a group</button>
        </fieldset>
      );
    }
  }
}

function AddCondition({ blocks, onAdd, label }: { blocks: BlockSpec[]; onAdd: (node: RawNode) => void; label: string }) {
  const id = useId();
  return (
    <div className="flex flex-wrap items-center gap-2">
      <label htmlFor={id} className="sr-only">{label}</label>
      <select id={id} className="field max-w-md py-1.5" value=""
        onChange={(e) => {
          const spec = blocks.find((b) => b.name === e.target.value);
          if (spec) onAdd(newBlock(spec));
        }}>
        <option value="">{label}</option>
        {blocks.map((b) => <option key={b.name} value={b.name}>{b.description}</option>)}
      </select>
    </div>
  );
}

function NodeEditor({ node, blocks, onChange, onRemove }: {
  node: RawNode;
  blocks: BlockSpec[];
  onChange: (node: RawNode) => void;
  onRemove?: () => void;
}) {
  if (isGroup(node)) {
    const op = "all" in node ? "all" : "any";
    const parts = groupParts(node);
    const setParts = (next: RawNode[]) => onChange(op === "all" ? { all: next } : { any: next });
    return (
      <fieldset className="space-y-3 rounded-sm border border-rule bg-paper p-4">
        <legend className="px-1">
          <select aria-label="How the conditions combine" className="rounded-sm border border-rule bg-surface px-2 py-1 text-[15px] font-semibold"
            value={op} onChange={(e) => onChange(e.target.value === "all" ? { all: parts } : { any: parts })}>
            <option value="all">All of these</option>
            <option value="any">At least one of these</option>
          </select>
        </legend>
        {parts.map((part, i) => (
          <NodeEditor key={i} node={part} blocks={blocks}
            onChange={(next) => setParts(parts.map((p, j) => (j === i ? next : p)))}
            onRemove={parts.length > 1 ? () => setParts(parts.filter((_, j) => j !== i)) : undefined} />
        ))}
        <div className="flex flex-wrap items-center gap-3">
          <AddCondition blocks={blocks} label="Add a condition" onAdd={(n) => setParts([...parts, n])} />
          <button type="button" className={quiet} onClick={() => setParts([...parts, { any: [newBlock(blocks[0])] }])}>Add a group</button>
          {onRemove && <button type="button" className={quiet} onClick={onRemove}>Remove this group</button>}
        </div>
      </fieldset>
    );
  }
  if ("not" in node) {
    const inner = (node as { not: RawNode }).not;
    return (
      <div className="space-y-2 rounded-sm border border-kumkum/30 p-3">
        <p className="text-[15px] font-semibold">It is <em>not</em> the case that:</p>
        <NodeEditor node={inner} blocks={blocks} onChange={(next) => onChange({ not: next })} />
        <div className="flex gap-3">
          <button type="button" className={quiet} onClick={() => onChange(inner)}>Remove the &ldquo;not&rdquo;</button>
          {onRemove && <button type="button" className={quiet} onClick={onRemove}>Remove</button>}
        </div>
      </div>
    );
  }
  const spec = blocks.find((b) => b.name === node.block);
  if (!spec) return <p className="text-kumkum">Unknown condition {node.block}</p>;
  const params = node as Record<string, unknown>;
  return (
    <div className="space-y-3 rounded-sm border border-rule bg-surface p-4" data-testid="condition">
      <p className="text-[15px] text-slate">{spec.description}</p>
      <div className="grid gap-3 md:grid-cols-2">
        {spec.fields.map((field) => (
          <div key={field.name} className={field.kind === "multi" || field.kind === "groups" ? "md:col-span-2" : ""}>
            <FieldInput field={field} value={params[field.name]} onChange={(v) => onChange({ ...node, [field.name]: v } as RawNode)} />
          </div>
        ))}
      </div>
      <p className="text-[15px]">Reads as: <span className="font-semibold">{blockSentence(spec.name, params, spec.description)}</span></p>
      <div className="flex flex-wrap gap-3">
        <button type="button" className={quiet} onClick={() => onChange({ not: node })}>Turn into &ldquo;not&rdquo;</button>
        {onRemove && <button type="button" className={quiet} onClick={onRemove}>Remove</button>}
      </div>
    </div>
  );
}

function Text({ label, value, onChange, long }: { label: string; value: string | undefined; onChange: (v: string) => void; long?: boolean }) {
  const id = useId();
  return (
    <div>
      <label htmlFor={id} className="label">{label}</label>
      {long ? (
        <textarea id={id} rows={2} className="field" value={value ?? ""} onChange={(e) => onChange(e.target.value)} />
      ) : (
        <input id={id} className="field" value={value ?? ""} onChange={(e) => onChange(e.target.value)} />
      )}
    </div>
  );
}

/** Empty optional strings are left out, as in a rule file. */
function tidy(rule: RuleData, isNew = false): RuleData {
  const source = Object.fromEntries(Object.entries(rule.source).filter(([, v]) => v !== "" && v !== undefined)) as RuleData["source"];
  const result: RuleData = { ...rule, source, ...(isNew ? { text: rule.id } : {}) };
  if (!rule.variant) delete result.variant;
  return result;
}

function template(blocks: BlockSpec[]): RuleData {
  return {
    id: "",
    version: 1,
    name: "",
    kind: "yoga",
    source: { text: "Brihat Parashara Hora Shastra", chapter: "" },
    school: "parashara",
    when: { all: [newBlock(blocks.find((b) => b.name === "planet_in_house") ?? blocks[0])] },
    effect: { domains: ["personality"], polarity: "positive", strength: "medium" },
    text: "",
    examples: { fires_on: [], not_on: [] },
  };
}

export function RuleEditor({ mode = "edit" }: { mode?: "edit" | "new" }) {
  const isNew = mode === "new";
  const email = useAdminGuard();
  const router = useRouter();
  const id = useSearchParams().get("id") ?? "";
  const [rule, setRule] = useState<RuleData | null>(null);
  const [text, setText] = useState("");
  const [blocks, setBlocks] = useState<BlockSpec[]>([]);
  const [charts, setCharts] = useState<{ chart_id: string; note: string }[]>([]);
  const [problems, setProblems] = useState<string[] | null>(null);
  const [preview, setPreview] = useState<Preview[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    if (!email || !isNew) return;
    let active = true;
    void Promise.all([
      fetch("/api/admin/blocks", { cache: "no-store" }).then((r) => r.json()),
      fetch("/api/admin/examples", { cache: "no-store" }).then((r) => r.json()),
    ]).then(([specs, examples]) => {
      if (!active) return;
      setBlocks(specs as BlockSpec[]);
      setCharts((examples as { id: string; note: string }[]).map((e) => ({ chart_id: e.id, note: e.note })));
      setRule(template(specs as BlockSpec[]));
    });
    return () => {
      active = false;
    };
  }, [email, isNew]);

  useEffect(() => {
    if (!email || isNew) return;
    let active = true;
    void Promise.all([
      fetch(`/api/admin/rules/${encodeURIComponent(id)}`, { cache: "no-store" }).then((r) => (r.ok ? r.json() : null)),
      fetch("/api/admin/blocks", { cache: "no-store" }).then((r) => r.json()),
    ]).then(([detail, specs]) => {
      if (!active) return;
      if (!detail) return setError("This rule does not exist.");
      if (!detail.editable) return setError("Rules are not in the database yet: run make rules-import.");
      if (detail.change?.status === "in_review") return setError("This rule's change is waiting for review. Send it back to draft before editing.");
      setRule((detail.change?.form ?? detail.form) as RuleData);
      setCharts(detail.preview as Preview[]);
      setBlocks(specs as BlockSpec[]);
    });
    return () => {
      active = false;
    };
  }, [email, id, isNew]);

  // Live check: validate and preview on the example charts shortly after each edit.
  useEffect(() => {
    if (!rule) return;
    let active = true;
    const timer = setTimeout(() => {
      void fetch(isNew ? "/api/admin/new-rule/check" : `/api/admin/rules/${encodeURIComponent(id)}/check`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ rule: tidy(rule, isNew) }),
      })
        .then((r) => r.json())
        .then((result: { problems: string[]; preview: Preview[] | null }) => {
          if (!active) return;
          setProblems(result.problems);
          setPreview(result.preview);
        });
    }, 300);
    return () => {
      active = false;
      clearTimeout(timer);
    };
  }, [rule, id, isNew]);

  if (!email) return <p className="text-slate">Checking your sign-in</p>;
  if (error) return <p role="alert">{error} <Link href={isNew ? "/dashboard/rules" : `/dashboard/rule?id=${encodeURIComponent(id)}`} className="underline">Back</Link></p>;
  if (!rule) return <p className="text-slate">Loading the rule</p>;

  const set = (patch: Partial<RuleData>) => setRule({ ...rule, ...patch });
  const chartIds = charts.map((c) => c.chart_id);
  const notes = Object.fromEntries(charts.map((c) => [c.chart_id, c.note ? `${c.chart_id}: ${c.note}` : c.chart_id]));

  const back = isNew ? "/dashboard/rules" : `/dashboard/rule?id=${encodeURIComponent(id)}`;

  async function save() {
    setSaving(true);
    const response = isNew
      ? await fetch("/api/admin/rules", {
          method: "POST",
          headers: { ...ADMIN_WRITE, "Content-Type": "application/json" },
          body: JSON.stringify({ rule: tidy(rule!, true), text }),
        })
      : await fetch(`/api/admin/rules/${encodeURIComponent(id)}/change/rule`, {
          method: "PUT",
          headers: { ...ADMIN_WRITE, "Content-Type": "application/json" },
          body: JSON.stringify({ rule: tidy(rule!) }),
        });
    setSaving(false);
    if (response.ok) return router.push(`/dashboard/rule?id=${encodeURIComponent(rule!.id)}&saved=rule`);
    const data = (await response.json().catch(() => ({}))) as { error?: { message?: string } };
    setProblems([data.error?.message ?? "The rule could not be saved."]);
  }

  return (
    <div className="max-w-4xl space-y-8">
      <div>
        <Link href={back} className="text-slate underline underline-offset-4">{isNew ? "All rules" : "Back to the rule"}</Link>
        <h2 className="mt-3 font-display text-3xl font-bold">{isNew ? "New rule" : `Edit ${rule.name}`}</h2>
        <p className="mt-1 text-slate">{isNew ? "A new rule" : "Changes are"} saved as a draft. Nothing reaches reports until another admin approves it.</p>
      </div>

      <section className="grid gap-4 md:grid-cols-2">
        <h3 className="text-lg font-semibold md:col-span-2">About the rule</h3>
        {isNew && (
          <>
            <div>
              <Text label="Id (lowercase letters, numbers and hyphens; cannot change later)" value={rule.id}
                onChange={(v) => set({ id: v.toLowerCase().replace(/[^a-z0-9-]/g, "-") })} />
            </div>
            <div>
              <label htmlFor="kind" className="label">Kind</label>
              <select id="kind" className="field" value={rule.kind} onChange={(e) => set({ kind: e.target.value })}>
                <option value="yoga">Yoga</option>
                <option value="dosha">Dosha</option>
                <option value="placement">Placement</option>
              </select>
            </div>
          </>
        )}
        <div className="md:col-span-2"><Text label="Name" value={rule.name} onChange={(v) => set({ name: v })} /></div>
        <div className="md:col-span-2"><Text label="Definition used (where schools differ)" value={rule.variant} long onChange={(v) => set({ variant: v })} /></div>
        <Text label="Source text" value={rule.source.text} onChange={(v) => set({ source: { ...rule.source, text: v } })} />
        <Text label="Chapter" value={rule.source.chapter} onChange={(v) => set({ source: { ...rule.source, chapter: v } })} />
        <Text label="Verse" value={rule.source.verse} onChange={(v) => set({ source: { ...rule.source, verse: v } })} />
        <Text label="Source note" value={rule.source.note} onChange={(v) => set({ source: { ...rule.source, note: v } })} />
        <div className="md:col-span-2">
          <Checkboxes legend="Life areas" options={DOMAINS} value={rule.effect.domains}
            onChange={(v) => set({ effect: { ...rule.effect, domains: v as string[] } })} />
        </div>
        <div>
          <label htmlFor="polarity" className="label">Reads as</label>
          <select id="polarity" className="field" value={rule.effect.polarity} onChange={(e) => set({ effect: { ...rule.effect, polarity: e.target.value } })}>
            {["positive", "negative", "mixed"].map((o) => <option key={o}>{o}</option>)}
          </select>
        </div>
        <div>
          <label htmlFor="strength" className="label">Strength</label>
          <select id="strength" className="field" value={rule.effect.strength} onChange={(e) => set({ effect: { ...rule.effect, strength: e.target.value } })}>
            {["weak", "medium", "strong"].map((o) => <option key={o}>{o}</option>)}
          </select>
        </div>
      </section>

      <section className="space-y-3">
        <h3 className="text-lg font-semibold">When it applies</h3>
        <NodeEditor node={rule.when} blocks={blocks} onChange={(when) => set({ when })} />
        {!isGroup(rule.when) && (
          <button type="button" className={small} onClick={() => set({ when: { all: [rule.when, newBlock(blocks[0])] } })}>
            Combine with another condition
          </button>
        )}
      </section>

      {isNew && (
        <section className="space-y-2">
          <h3 className="text-lg font-semibold">Text shown in reports</h3>
          <label htmlFor="new-text" className="label">Text</label>
          <textarea id="new-text" rows={6} className="field leading-relaxed" maxLength={4000} value={text}
            onChange={(e) => setText(e.target.value)} />
          <p className="text-sm text-slate">In our own words, calm and specific; it is reviewed before publishing.</p>
        </section>
      )}

      {rule.kind !== "placement" && (
        <section className="space-y-4">
          <h3 className="text-lg font-semibold">Example charts</h3>
          <p className="text-slate">Yogas and doshas need at least one chart where they must apply and one where they must not.</p>
          <Checkboxes legend="Must apply on" options={chartIds} labels={notes} value={rule.examples.fires_on}
            onChange={(v) => set({ examples: { ...rule.examples, fires_on: v as string[] } })} />
          <Checkboxes legend="Must not apply on" options={chartIds} labels={notes} value={rule.examples.not_on}
            onChange={(v) => set({ examples: { ...rule.examples, not_on: v as string[] } })} />
        </section>
      )}

      <section className="sticky bottom-0 space-y-3 border-t border-rule bg-paper py-4">
        {problems === null ? (
          <p className="text-slate">Checking</p>
        ) : problems.length ? (
          <div role="alert">
            <p className="font-semibold text-kumkum">Fix these before saving:</p>
            <ul className="mt-1 ml-5 list-disc text-kumkum">{problems.map((p) => <li key={p}>{p}</li>)}</ul>
          </div>
        ) : (
          <p role="status" className="font-semibold">All checks pass. Applies to {preview?.filter((p) => p.holds).length ?? 0} of {preview?.length ?? 0} example charts.</p>
        )}
        <div className="flex flex-wrap gap-3">
          <button type="button" disabled={saving || !problems || problems.length > 0 || (isNew && !text.trim())}
            className="rounded-[10px] bg-gold px-5 py-2.5 font-semibold text-void hover:bg-[#ffb627] disabled:opacity-60" onClick={save}>
            Save draft
          </button>
          <Link href={back} className="px-2 py-2.5 text-slate underline underline-offset-4">Cancel</Link>
        </div>
      </section>

      {preview && (
        <section>
          <h3 className="text-lg font-semibold">On the example charts</h3>
          <table className="mt-3 w-full text-left text-[15px]">
            <thead>
              <tr className="border-b border-rule text-slate">
                <th className="py-2 pr-4 font-medium">Example chart</th>
                <th className="py-2 pr-4 font-medium">Applies</th>
                <th className="py-2 font-medium">Why</th>
              </tr>
            </thead>
            <tbody>
              {preview.map((p) => {
                const must = rule.examples.fires_on.includes(p.chart_id) ? true : rule.examples.not_on.includes(p.chart_id) ? false : null;
                const wrong = must !== null && must !== p.holds;
                return (
                  <tr key={p.chart_id} className={`border-b border-rule/60 align-top ${wrong ? "bg-kumkum/5" : ""}`}>
                    <td className="py-2 pr-4">{p.chart_id}{must !== null && <span className="ml-2 text-sm text-slate">(must {must ? "" : "not "}apply)</span>}</td>
                    <td className={`py-2 pr-4 ${wrong ? "font-semibold text-kumkum" : p.holds ? "font-semibold" : "text-slate"}`}>{p.holds ? "Yes" : "No"}</td>
                    <td className="py-2 text-slate">{p.evidence.join("; ")}</td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </section>
      )}
    </div>
  );
}
