"use client";

import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { useEffect, useState } from "react";

import { type TextChangeInfo, TextChange } from "@/components/studio-text";
import { adminMe } from "@/lib/admin";
import { type RuleData, ruleDifferences } from "@/lib/rule-form";
import { blockSentence, type ConditionNode } from "@/lib/rule-text";

interface RuleSummary {
  id: string;
  name: string;
  kind: "yoga" | "dosha" | "placement" | "period" | "transit";
  domains: string[];
  version: number;
  status: string;
}

interface RuleDetail {
  id: string;
  name: string;
  kind: string;
  variant: string | null;
  school: string;
  source: { text: string; chapter: string; verse?: string | null; note?: string | null };
  effect: { domains: string[]; polarity: string; strength: string };
  condition: ConditionNode;
  text: string;
  editable: boolean;
  is_new: boolean;
  form: RuleData;
  change: TextChangeInfo | null;
  versions: { version: number; status: string; author: string; note: string | null; created_at: string; text: string }[];
  preview: { chart_id: string; note: string; holds: boolean; evidence: string[]; expected: string | null }[];
}

const KINDS = [
  ["", "All"],
  ["yoga", "Yogas"],
  ["dosha", "Doshas"],
  ["placement", "Placements"],
  ["period", "Dasha periods"],
  ["transit", "Transits"],
] as const;

/** Sends signed-out visitors to the sign-in page; renders children once signed in. */
export function useAdminGuard(): string | null {
  const router = useRouter();
  const [email, setEmail] = useState<string | null>(null);
  useEffect(() => {
    let active = true;
    void adminMe().then((me) => {
      if (!active) return;
      if (me) setEmail(me.email);
      else router.replace("/admin/sign-in");
    });
    return () => {
      active = false;
    };
  }, [router]);
  return email;
}

export function RuleList() {
  const [kind, setKind] = useState("");
  const [q, setQ] = useState("");
  const [inReview, setInReview] = useState(false);
  const [rules, setRules] = useState<RuleSummary[] | null>(null);

  useEffect(() => {
    let active = true;
    const params = new URLSearchParams();
    if (kind) params.set("kind", kind);
    if (q.trim()) params.set("q", q.trim());
    if (inReview) params.set("in_review", "true");
    const timer = setTimeout(() => {
      void fetch(`/api/admin/rules?${params}`, { cache: "no-store" })
        .then((r) => (r.ok ? r.json() : []))
        .then((data: RuleSummary[]) => active && setRules(data));
    }, 150);
    return () => {
      active = false;
      clearTimeout(timer);
    };
  }, [kind, q, inReview]);

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-end gap-6">
        <div role="tablist" aria-label="Kind of rule" className="flex gap-1">
          {KINDS.map(([value, label]) => (
            <button key={value} type="button" role="tab" aria-selected={kind === value} onClick={() => setKind(value)}
              className={`rounded-sm px-3 py-1.5 text-[15px] ${kind === value ? "bg-surface text-ivory" : "text-slate hover:text-ink"}`}>
              {label}
            </button>
          ))}
        </div>
        <button type="button" aria-pressed={inReview} onClick={() => setInReview(!inReview)}
          className={`rounded-sm px-3 py-1.5 text-[15px] ${inReview ? "bg-turmeric text-ink" : "border border-rule text-slate hover:text-ink"}`}>
          Waiting for review
        </button>
        <div className="min-w-64 flex-1">
          <label htmlFor="rule-search" className="label">Search</label>
          <input id="rule-search" className="field" placeholder="For example: gajakesari, saturn, lagna" value={q} onChange={(e) => setQ(e.target.value)} />
        </div>
      </div>
      {rules === null ? (
        <p className="text-slate">Loading rules</p>
      ) : rules.length === 0 ? (
        <p className="text-slate">{inReview ? "No changes are waiting for review." : "No rules match. Try a different word."}</p>
      ) : (
        <table className="w-full text-left text-[15px]">
          <caption className="sr-only">Rules</caption>
          <thead>
            <tr className="border-b border-rule text-slate">
              <th className="py-2 pr-4 font-medium">Rule</th>
              <th className="py-2 pr-4 font-medium">Kind</th>
              <th className="py-2 pr-4 font-medium">Life areas</th>
              <th className="py-2 font-medium">Version</th>
            </tr>
          </thead>
          <tbody>
            {rules.map((r) => (
              <tr key={r.id} className="border-b border-rule/60">
                <td className="py-2 pr-4">
                  <Link href={`/dashboard/rule?id=${encodeURIComponent(r.id)}`} className="underline decoration-rule underline-offset-4 hover:decoration-turmeric">{r.name}</Link>
                </td>
                <td className="py-2 pr-4 capitalize text-slate">{r.kind}</td>
                <td className="py-2 pr-4 text-slate">{r.domains.join(", ")}</td>
                <td className="py-2 text-slate">{r.version} ({r.status.replace("_", " ")})</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  );
}

function Condition({ node }: { node: ConditionNode }) {
  if (node.op === "block") {
    return <li>{blockSentence(node.block, node.params, node.description)}</li>;
  }
  if (node.op === "not") {
    return (
      <li>
        It is <strong>not</strong> the case that:
        <ul className="mt-1 ml-5 list-disc">
          <Condition node={node.part} />
        </ul>
      </li>
    );
  }
  return (
    <li>
      {node.op === "all" ? "All of these:" : "At least one of these:"}
      <ul className="mt-1 ml-5 list-disc space-y-1">
        {node.parts.map((part, i) => (
          <Condition key={i} node={part} />
        ))}
      </ul>
    </li>
  );
}

function RuleComparison({ published, change }: { published: RuleDetail; change: TextChangeInfo }) {
  const differences = ruleDifferences(published.form, change.form);
  const conditionChanged = JSON.stringify(published.form.when) !== JSON.stringify(change.form.when);
  return (
    <div className="mt-3 space-y-4">
      <p className="text-slate">This change alters the rule. Published now and proposed:</p>
      {conditionChanged && (
        <div className="grid gap-4 md:grid-cols-2" data-testid="condition-comparison">
          <div className="rounded-sm border border-rule bg-surface p-4">
            <h4 className="text-sm font-semibold text-slate">Published now</h4>
            <ul className="mt-2 ml-5 list-disc space-y-1"><Condition node={published.condition} /></ul>
          </div>
          <div className="rounded-sm border border-turmeric bg-surface p-4">
            <h4 className="text-sm font-semibold text-slate">Proposed</h4>
            <ul className="mt-2 ml-5 list-disc space-y-1"><Condition node={change.condition} /></ul>
          </div>
        </div>
      )}
      {differences.length > 0 && (
        <table className="w-full text-left text-[15px]">
          <caption className="sr-only">Other changes to the rule</caption>
          <thead>
            <tr className="border-b border-rule text-slate">
              <th className="py-2 pr-4 font-medium">Changed</th>
              <th className="py-2 pr-4 font-medium">Published now</th>
              <th className="py-2 font-medium">Proposed</th>
            </tr>
          </thead>
          <tbody>
            {differences.map((d) => (
              <tr key={d.label} className="border-b border-rule/60 align-top">
                <td className="py-2 pr-4">{d.label}</td>
                <td className="py-2 pr-4 text-slate">{d.before}</td>
                <td className="py-2 font-semibold">{d.after}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  );
}

export function RuleView() {
  const params = useSearchParams();
  const id = params.get("id") ?? "";
  const savedRule = params.get("saved") === "rule";
  const [rule, setRule] = useState<RuleDetail | null | "missing">(null);
  const [reloads, setReloads] = useState(0);
  const [notice, setNotice] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    void fetch(`/api/admin/rules/${encodeURIComponent(id)}`, { cache: "no-store" }).then(async (r) => {
      if (!active) return;
      setRule(r.ok ? ((await r.json()) as RuleDetail) : "missing");
    });
    return () => {
      active = false;
    };
  }, [id, reloads]);

  if (rule === null) return <p className="text-slate">Loading the rule</p>;
  if (rule === "missing" && notice)  // a new rule's draft was just discarded, which removes the rule
    return <p role="status"><span className="font-semibold">Draft discarded: the new rule was removed.</span> <Link href="/dashboard/rules" className="underline">Back to all rules</Link></p>;
  if (rule === "missing") return <p>This rule does not exist. <Link href="/dashboard/rules" className="underline">Back to all rules</Link></p>;
  const fires = rule.preview.filter((p) => p.holds);
  return (
    <article className="max-w-3xl space-y-8">
      <div>
        <Link href="/dashboard/rules" className="text-slate underline underline-offset-4">All rules</Link>
        <h2 className="mt-3 font-display text-3xl font-bold">{rule.name}</h2>
        {rule.is_new && <p className="mt-1 font-semibold text-turmeric-deep">New rule: not in reports until another admin approves it.</p>}
        <p className="mt-1 text-slate">
          A {rule.kind} about {rule.effect.domains.join(", ")}; reads as {rule.effect.polarity}, {rule.effect.strength} strength.
        </p>
      </div>

      <section>
        <div className="flex flex-wrap items-baseline justify-between gap-3">
          <h3 className="text-lg font-semibold">When it applies</h3>
          {rule.editable && rule.kind !== "period" && rule.kind !== "transit" && rule.change?.status !== "in_review" && (
            <Link href={`/dashboard/rule/edit?id=${encodeURIComponent(rule.id)}`} className="text-ink underline underline-offset-4">
              {rule.change?.rule_changed ? "Edit the proposed rule" : "Edit rule"}
            </Link>
          )}
        </div>
        {savedRule && rule.change && !notice && (
          <p role="status" className="mt-2 font-semibold">Rule saved as a draft. Send it for review under the text below.</p>
        )}
        {rule.change?.rule_changed ? (
          <RuleComparison published={rule} change={rule.change} />
        ) : (
          <>
            {rule.variant && <p className="mt-1 text-slate">Definition used: {rule.variant}</p>}
            <ul className="mt-3 ml-5 list-disc space-y-1">
              <Condition node={rule.condition} />
            </ul>
          </>
        )}
      </section>

      <section>
        <h3 className="text-lg font-semibold">Source</h3>
        <p className="mt-1">{rule.source.text}, {rule.source.chapter}{rule.source.verse ? `, verse ${rule.source.verse}` : ""}</p>
        {rule.source.note && <p className="mt-1 text-slate">{rule.source.note}</p>}
      </section>

      <section className="space-y-3">
        <h3 className="text-lg font-semibold">Text shown in reports</h3>
        {notice && <p role="status" className="font-semibold text-ink">{notice}</p>}
        <TextChange
          key={`${rule.change?.version ?? "none"}-${rule.change?.status ?? ""}-${rule.change?.updated_at ?? ""}-${rule.text.length}`}
          ruleId={rule.id}
          published={rule.text}
          editable={rule.editable}
          change={rule.change}
          onChanged={(message) => {
            setNotice(message);
            setReloads((n) => n + 1);
          }}
        />
      </section>

      <section>
        <h3 className="text-lg font-semibold">On the example charts</h3>
        <p className="mt-1 text-slate">Applies to {fires.length} of {rule.preview.length} example charts.</p>
        <table className="mt-3 w-full text-left text-[15px]">
          <thead>
            <tr className="border-b border-rule text-slate">
              <th className="py-2 pr-4 font-medium">Example chart</th>
              <th className="py-2 pr-4 font-medium">Applies</th>
              <th className="py-2 font-medium">Why</th>
            </tr>
          </thead>
          <tbody>
            {rule.preview.map((p) => (
              <tr key={p.chart_id} className="border-b border-rule/60 align-top">
                <td className="py-2 pr-4">
                  {p.chart_id}
                  {p.expected && <span className="ml-2 text-sm text-slate">(must {p.expected === "fires" ? "" : "not "}apply)</span>}
                </td>
                <td className={`py-2 pr-4 ${p.holds ? "font-semibold" : "text-slate"}`}>{p.holds ? "Yes" : "No"}</td>
                <td className="py-2 text-slate">{p.evidence.join("; ")}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>

      {rule.versions.length > 0 && (
        <section>
          <h3 className="text-lg font-semibold">History</h3>
          <ul className="mt-2 space-y-1 text-slate">
            {rule.versions.map((v) => (
              <li key={v.version}>
                <details>
                  <summary className="cursor-pointer">
                    Version {v.version}, {v.status === "published" ? "in use" : "replaced"}, by {v.author}
                    {v.note ? `: ${v.note}` : ""}
                  </summary>
                  <p className="mt-2 mb-3 rounded-sm border border-rule bg-surface p-3 text-ink">{v.text}</p>
                </details>
              </li>
            ))}
          </ul>
        </section>
      )}
    </article>
  );
}
