"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

import { useAdminGuard } from "@/components/studio";
import { ADMIN_WRITE } from "@/lib/admin";

interface Release {
  version: string;
  is_active: boolean;
  created_by: string;
  created_at: string;
  activated_at: string | null;
  rule_count: number;
  added: string[];
  changed: string[];
  removed: string[];
}

const when = (iso: string) =>
  new Date(iso).toLocaleString("en-IN", { dateStyle: "medium", timeStyle: "short" });

function Changes({ release }: { release: Release }) {
  const parts = [
    ["Added", release.added],
    ["Changed", release.changed],
    ["Removed", release.removed],
  ] as const;
  const any = parts.some(([, ids]) => ids.length);
  if (!any) return <span className="text-slate">First release ({release.rule_count} rules)</span>;
  return (
    <ul className="space-y-0.5">
      {parts.filter(([, ids]) => ids.length).map(([label, ids]) => (
        <li key={label}>
          {label}:{" "}
          {ids.map((id, i) => (
            <span key={id}>
              {i > 0 && ", "}
              <Link href={`/admin/rule?id=${encodeURIComponent(id)}`} className="underline decoration-rule underline-offset-4">{id}</Link>
            </span>
          ))}
        </li>
      ))}
    </ul>
  );
}

export function Releases() {
  const email = useAdminGuard();
  const [releases, setReleases] = useState<Release[] | null>(null);
  const [confirming, setConfirming] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [reloads, setReloads] = useState(0);

  useEffect(() => {
    if (!email) return;
    let active = true;
    void fetch("/api/admin/releases", { cache: "no-store" })
      .then((r) => r.json())
      .then((data: Release[]) => active && setReleases(data));
    return () => {
      active = false;
    };
  }, [email, reloads]);

  async function activate(version: string) {
    setError(null);
    const response = await fetch(`/api/admin/releases/${version}/activate`, { method: "POST", headers: ADMIN_WRITE });
    setConfirming(null);
    if (response.ok) {
      setNotice(`Release ${version} is now in use. New reports use its rules.`);
      setReloads((n) => n + 1);
    } else {
      const data = (await response.json().catch(() => ({}))) as { error?: { message?: string } };
      setError(data.error?.message ?? "The release could not be activated.");
    }
  }

  if (!email) return <p className="text-slate">Checking your sign-in</p>;
  return (
    <div className="max-w-4xl space-y-6">
      <div>
        <Link href="/admin" className="text-slate underline underline-offset-4">All rules</Link>
        <h2 className="mt-3 font-display text-3xl font-bold">Releases</h2>
        <p className="mt-1 max-w-2xl text-slate">
          Each published change creates a release: the complete set of rules and texts. Exactly one is in use;
          every report records which. Switching to an earlier release undoes the changes after it.
        </p>
      </div>
      {notice && <p role="status" className="font-semibold">{notice}</p>}
      {releases?.filter((r) => r.is_active).map((r) => (
        <p key={r.version} className="rounded-sm border border-turmeric bg-turmeric/10 px-4 py-3">
          In use: release <span className="font-mono">{r.version}</span>
          {r.activated_at ? `, since ${when(r.activated_at)}` : ""}.
        </p>
      ))}
      {error && <p role="alert" className="text-kumkum">{error}</p>}
      {releases === null ? (
        <p className="text-slate">Loading releases</p>
      ) : releases.length === 0 ? (
        <p className="text-slate">No releases yet. Run make rules-import to store the repository&rsquo;s rules as the first one.</p>
      ) : (
        <table className="w-full text-left text-[15px]">
          <caption className="sr-only">Releases, newest first</caption>
          <thead>
            <tr className="border-b border-rule text-slate">
              <th className="py-2 pr-4 font-medium">Release</th>
              <th className="py-2 pr-4 font-medium">Created</th>
              <th className="py-2 pr-4 font-medium">What changed</th>
              <th className="py-2 font-medium"><span className="sr-only">Status</span></th>
            </tr>
          </thead>
          <tbody>
            {releases.map((r) => (
              <tr key={r.version} className={`border-b border-rule/60 align-top ${r.is_active ? "bg-turmeric/10" : ""}`}>
                <td className="py-3 pr-4 font-mono text-sm">{r.version}</td>
                <td className="py-3 pr-4 text-slate">{when(r.created_at)}<br />by {r.created_by}</td>
                <td className="py-3 pr-4"><Changes release={r} /></td>
                <td className="py-3">
                  {r.is_active ? (
                    <span className="font-semibold">In use</span>
                  ) : confirming === r.version ? (
                    <div className="space-y-2">
                      <p>Reports will use this release from now on.</p>
                      <div className="flex gap-3">
                        <button type="button" className="rounded-sm bg-ink px-3 py-1.5 font-semibold text-paper hover:bg-turmeric-deep"
                          onClick={() => activate(r.version)}>Use release {r.version}</button>
                        <button type="button" className="text-slate underline underline-offset-4" onClick={() => setConfirming(null)}>Cancel</button>
                      </div>
                    </div>
                  ) : (
                    <button type="button" className="rounded-sm border border-ink/30 px-3 py-1.5 text-ink hover:border-ink"
                      onClick={() => setConfirming(r.version)}>Switch to this release</button>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  );
}
