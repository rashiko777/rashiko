/** Rule data as edited in the Rule Studio (same shape as a rule file; see the server's forms.py). */

export interface FieldSpec {
  name: string;
  label: string;
  kind: "choice" | "multi" | "number" | "flag" | "groups";
  options: (string | number)[];
  minimum: number | null;
  maximum: number | null;
  min_items: number;
  default: unknown;
  required: boolean;
}

export interface BlockSpec {
  name: string;
  description: string;
  fields: FieldSpec[];
}

export type RawNode =
  | { all: RawNode[] }
  | { any: RawNode[] }
  | { not: RawNode }
  | ({ block: string } & Record<string, unknown>);

export interface RuleData {
  id: string;
  version: number;
  name: string;
  kind: string;
  source: { text: string; chapter: string; verse?: string; note?: string; translator?: string; edition?: string };
  school: string;
  variant?: string;
  when: RawNode;
  effect: { domains: string[]; polarity: string; strength: string };
  text: string;
  examples: { fires_on: string[]; not_on: string[] };
}

export const DOMAINS = ["personality", "education", "career", "wealth", "relationships", "family", "wellbeing", "spirituality"];

/** A new condition of the given block with sensible starting values (first option, defaults). */
export function newBlock(spec: BlockSpec): RawNode {
  const node: Record<string, unknown> = { block: spec.name };
  for (const f of spec.fields) {
    if (f.default !== null && f.default !== undefined) node[f.name] = f.default;
    else if (f.kind === "choice") node[f.name] = f.options[0];
    else if (f.kind === "multi") node[f.name] = f.options.slice(0, Math.max(f.min_items, 1));
    else if (f.kind === "number") node[f.name] = f.minimum ?? 0;
    else if (f.kind === "flag") node[f.name] = false;
    else if (f.kind === "groups") node[f.name] = [[f.options[0]]];
  }
  return node as RawNode;
}

export function isGroup(node: RawNode): node is { all: RawNode[] } | { any: RawNode[] } {
  return "all" in node || "any" in node;
}

export function groupParts(node: { all: RawNode[] } | { any: RawNode[] }): RawNode[] {
  return "all" in node ? node.all : node.any;
}

const show = (v: unknown): string => (Array.isArray(v) ? v.join(", ") : v === undefined || v === null || v === "" ? "(none)" : String(v));

/** What differs between two versions of a rule, apart from its condition (shown separately). */
export function ruleDifferences(before: RuleData, after: RuleData): { label: string; before: string; after: string }[] {
  const rows: [string, unknown, unknown][] = [
    ["Name", before.name, after.name],
    ["Definition used", before.variant, after.variant],
    ["Source", before.source.text, after.source.text],
    ["Chapter", before.source.chapter, after.source.chapter],
    ["Verse", before.source.verse, after.source.verse],
    ["Source note", before.source.note, after.source.note],
    ["Life areas", before.effect.domains, after.effect.domains],
    ["Reads as", before.effect.polarity, after.effect.polarity],
    ["Strength", before.effect.strength, after.effect.strength],
    ["Must apply on", before.examples.fires_on, after.examples.fires_on],
    ["Must not apply on", before.examples.not_on, after.examples.not_on],
  ];
  return rows
    .map(([label, b, a]) => ({ label, before: show(b), after: show(a) }))
    .filter((row) => row.before !== row.after);
}

export function sameCondition(a: RawNode, b: RawNode): boolean {
  return JSON.stringify(a) === JSON.stringify(b);
}
