"use client";

import { useState } from "react";

import { ADMIN_WRITE } from "@/lib/admin";
import type { RuleData } from "@/lib/rule-form";
import type { ConditionNode } from "@/lib/rule-text";
import { wordDiff } from "@/lib/word-diff";

export interface TextChangeInfo {
  form: RuleData;
  condition: ConditionNode;
  rule_changed: boolean;
  version: number;
  status: "draft" | "in_review";
  text: string;
  author: string;
  note: string | null;
  updated_at: string;
  mine: boolean;
}

interface Props {
  ruleId: string;
  published: string;
  editable: boolean;
  change: TextChangeInfo | null;
  onChanged: (notice: string) => void;
}

/** Texts are stored wrapped like the Markdown files; edit them as flowing paragraphs. */
const unwrap = (t: string) => t.replace(/([^\n])\n(?!\n)/g, "$1 ").trim();
const same = (a: string, b: string) => a.replace(/\s+/g, " ").trim() === b.replace(/\s+/g, " ").trim();

const button = "rounded-sm px-5 py-2.5 font-semibold disabled:opacity-60";
const primary = `${button} bg-surface text-ivory hover:bg-turmeric-deep`;
const secondary = `${button} border border-ink/30 text-ink hover:border-ink`;

function SideBySide({ before, after }: { before: string; after: string }) {
  const parts = wordDiff(before, after);
  return (
    <div className="grid gap-4 md:grid-cols-2">
      <div>
        <h4 className="text-sm font-semibold text-slate">Published now</h4>
        <p data-testid="diff-before" className="mt-1 rounded-sm border border-rule bg-surface p-4 leading-relaxed">
          {parts.filter((p) => p.kind !== "added").map((p, i) =>
            p.kind === "removed" ? (
              <del key={i} className="bg-kumkum/10 text-kumkum decoration-kumkum/60">{p.text}</del>
            ) : (
              <span key={i}>{p.text}</span>
            ),
          )}
        </p>
      </div>
      <div>
        <h4 className="text-sm font-semibold text-slate">Proposed</h4>
        <p data-testid="diff-after" className="mt-1 rounded-sm border border-rule bg-surface p-4 leading-relaxed">
          {parts.filter((p) => p.kind !== "removed").map((p, i) =>
            p.kind === "added" ? (
              <ins key={i} className="bg-turmeric/25 no-underline">{p.text}</ins>
            ) : (
              <span key={i}>{p.text}</span>
            ),
          )}
        </p>
      </div>
    </div>
  );
}

/** The report text of one rule: read it, change it, send it for review, approve and publish. */
export function TextChange({ ruleId, published, editable, change, onChanged }: Props) {
  const [editing, setEditing] = useState(change?.status === "draft");
  const [text, setText] = useState(unwrap(change?.text ?? published));
  const [note, setNote] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const base = `/api/admin/rules/${encodeURIComponent(ruleId)}/change`;

  async function call(method: string, path: string, body?: unknown): Promise<boolean> {
    const response = await fetch(`${base}${path}`, {
      method,
      headers: { ...ADMIN_WRITE, "Content-Type": "application/json" },
      body: body === undefined ? undefined : JSON.stringify(body),
    });
    if (response.ok) return true;
    const data = (await response.json().catch(() => ({}))) as { error?: { message?: string }; detail?: string };
    setError(data.error?.message ?? (typeof data.detail === "string" ? data.detail : "That did not work. Reload the page and try again."));
    return false;
  }

  async function run(steps: () => Promise<boolean>, notice: string) {
    setBusy(true);
    setError(null);
    const ok = await steps();
    setBusy(false);
    if (ok) onChanged(notice);
  }

  const saveDraft = () => call("PUT", "/text", { text });
  const unsaved = !same(text, change?.text ?? published);

  const alert = error && <p role="alert" className="text-kumkum">{error}</p>;

  if (change?.status === "in_review") {
    return (
      <div className="space-y-4">
        <p className="text-slate">
          Waiting for review. Last edited by {change.author}
          {change.note ? <>, who noted: &ldquo;{change.note}&rdquo;</> : "."}
        </p>
        <SideBySide before={published} after={change.text} />
        {alert}
        <div className="flex flex-wrap items-center gap-3">
          {change.mine ? (
            <p className="text-slate">Another admin must approve this change before it is published.</p>
          ) : (
            <button type="button" disabled={busy} className={primary}
              onClick={() => run(() => call("POST", "/publish"), "Published. New reports use this change.")}>
              Approve and publish
            </button>
          )}
          <button type="button" disabled={busy} className={secondary}
            onClick={() => run(() => call("POST", "/send-back"), "Sent back to draft.")}>
            Send back to draft
          </button>
        </div>
      </div>
    );
  }

  if (!editing) {
    return (
      <div className="space-y-4">
        <p className="rounded-sm border border-rule bg-surface p-4 leading-relaxed">{published}</p>
        {editable ? (
          <button type="button" className={secondary} onClick={() => setEditing(true)}>Edit text</button>
        ) : (
          <p className="text-slate">To change texts here, the rules must first be stored in the database (make rules-import).</p>
        )}
      </div>
    );
  }

  return (
    <div className="space-y-5">
      <div>
        <label htmlFor="rule-text" className="label">New text</label>
        <textarea id="rule-text" rows={8} className="field leading-relaxed" value={text} maxLength={4000}
          onChange={(e) => setText(e.target.value)} />
        <p className="mt-1 text-sm text-slate">{text.trim().length} of 4000 characters{change ? ". Draft saved" : ""}{unsaved ? ", with unsaved edits" : ""}.</p>
      </div>
      <SideBySide before={published} after={text} />
      <div>
        <label htmlFor="review-note" className="label">Note for the reviewer (optional)</label>
        <input id="review-note" className="field" maxLength={500} value={note} placeholder="What changed and why"
          onChange={(e) => setNote(e.target.value)} />
      </div>
      {alert}
      <div className="flex flex-wrap gap-3">
        <button type="button" disabled={busy || !unsaved} className={secondary}
          onClick={() => run(saveDraft, "Draft saved.")}>
          Save draft
        </button>
        <button type="button" disabled={busy || (!change && !unsaved)} className={primary}
          onClick={() => run(async () => (!unsaved || (await saveDraft())) && call("POST", "/submit", { note: note || null }),
            "Sent for review. Another admin can now approve it.")}>
          Send for review
        </button>
        <button type="button" disabled={busy} className="px-2 text-slate underline underline-offset-4"
          onClick={() => change ? run(() => call("DELETE", ""), "Change discarded.") : (setEditing(false), setText(unwrap(published)))}>
          {change ? "Discard change" : "Cancel"}
        </button>
      </div>
    </div>
  );
}
