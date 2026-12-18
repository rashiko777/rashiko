"use client";

import Link from "next/link";
import { useMemo, useState, useSyncExternalStore } from "react";

import { parseDeletionFragment } from "@/lib/deletion-link";

export function DeletionRequestForm() {
  const [email, setEmail] = useState("");
  const [state, setState] = useState<"idle" | "sending" | "sent" | "error">("idle");
  const [message, setMessage] = useState("");

  async function submit(event: React.FormEvent) {
    event.preventDefault();
    setState("sending");
    try {
      const response = await fetch("/api/deletion-requests", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email }),
      });
      if (response.status === 202) {
        setMessage(((await response.json()) as { message: string }).message);
        setState("sent");
      } else if (response.status === 429) {
        setMessage(((await response.json()) as { error: { message: string } }).error.message);
        setState("error");
      } else {
        setMessage("Enter the email address you used when ordering.");
        setState("error");
      }
    } catch {
      setMessage("We could not reach Rashiko. Check your connection and try again.");
      setState("error");
    }
  }

  if (state === "sent") {
    return (
      <div role="status" className="max-w-xl rounded-sm border border-rule bg-paper-deep/60 p-5">
        <p className="font-semibold">Check your email</p>
        <p className="mt-2 text-slate">{message} The link works for 24 hours.</p>
      </div>
    );
  }
  return (
    <form onSubmit={submit} className="grid max-w-xl gap-5">
      <div>
        <label htmlFor="email" className="label">Email address used for your orders</label>
        <input id="email" type="email" required className="field" value={email} autoComplete="email"
          aria-invalid={state === "error" || undefined} onChange={(e) => setEmail(e.target.value)} />
      </div>
      {state === "error" && <p role="alert" className="text-kumkum">{message}</p>}
      <div>
        <button type="submit" disabled={state === "sending"}
          className="rounded-[10px] bg-gold px-6 py-3 font-semibold text-void hover:bg-[#ffb627] disabled:opacity-60">
          {state === "sending" ? "Sending" : "Email me a deletion link"}
        </button>
      </div>
    </form>
  );
}

function subscribe(onChange: () => void) {
  window.addEventListener("hashchange", onChange);
  return () => window.removeEventListener("hashchange", onChange);
}

export function DeletionConfirm() {
  const hash = useSyncExternalStore(subscribe, () => window.location.hash, () => undefined);
  const link = useMemo(() => (hash === undefined ? undefined : parseDeletionFragment(hash)), [hash]);
  const [state, setState] = useState<"idle" | "deleting" | "done" | "invalid" | "error">("idle");
  const [deleted, setDeleted] = useState(0);

  // Deletion needs a click: email scanners open links automatically and must not delete anything.
  async function confirm() {
    if (!link) return;
    setState("deleting");
    try {
      const response = await fetch(`/api/deletion-requests/${link.requestId}/confirm`, {
        method: "POST",
        headers: { "X-Deletion-Token": link.token },
      });
      if (response.ok) {
        setDeleted(((await response.json()) as { deleted_orders: number }).deleted_orders);
        setState("done");
      } else {
        setState(response.status === 404 ? "invalid" : "error");
      }
    } catch {
      setState("error");
    }
  }

  if (link === undefined) return <p className="text-slate">Loading</p>;
  if (link === null || state === "invalid") {
    return (
      <div className="max-w-xl space-y-3">
        <p className="text-lg">This deletion link is incomplete or has expired.</p>
        <p className="text-slate">
          Links work for 24 hours. <Link href="/delete-my-data" className="text-ink underline underline-offset-4">Request a new link</Link>.
        </p>
      </div>
    );
  }
  if (state === "done") {
    return (
      <div role="status" className="max-w-xl space-y-3">
        <p className="font-display text-2xl font-bold">Your data has been deleted</p>
        <p className="text-slate">
          We removed {deleted === 1 ? "1 order" : `${deleted} orders`} with their birth details, reports and
          email address. Payment records keep only the amount and date, as the law requires.
        </p>
      </div>
    );
  }
  return (
    <div className="max-w-xl space-y-5">
      <p className="text-lg leading-relaxed text-slate">
        This permanently deletes every order placed with your email address: birth details,
        reports and the address itself. It cannot be undone.
      </p>
      {state === "error" && <p role="alert" className="text-kumkum">Something went wrong. Please try again.</p>}
      <button type="button" onClick={confirm} disabled={state === "deleting"}
        className="rounded-sm bg-kumkum px-6 py-3 font-semibold text-ivory hover:bg-surface disabled:opacity-60">
        {state === "deleting" ? "Deleting" : "Delete my data"}
      </button>
    </div>
  );
}
