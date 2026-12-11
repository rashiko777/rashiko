"use client";

import { useRouter } from "next/navigation";
import { useEffect, useMemo, useState, useSyncExternalStore } from "react";

import { parseSignInFragment } from "@/lib/admin";

function subscribe(onChange: () => void) {
  window.addEventListener("hashchange", onChange);
  return () => window.removeEventListener("hashchange", onChange);
}

export function AdminSignIn() {
  const router = useRouter();
  const hash = useSyncExternalStore(subscribe, () => window.location.hash, () => undefined);
  const link = useMemo(() => (hash ? parseSignInFragment(hash) : null), [hash]);
  const [email, setEmail] = useState("");
  const [limited, setLimited] = useState("");
  const [state, setState] = useState<"idle" | "sending" | "sent" | "signing" | "failed">("idle");

  // Arriving from the emailed link: exchange it for a session, then open the Studio.
  useEffect(() => {
    if (!link) return;
    let active = true;
    void fetch("/api/admin/session", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ link_id: link.linkId, token: link.token }),
    }).then((response) => {
      if (!active) return;
      if (response.ok) router.replace("/dashboard");
      else setState("failed");
    });
    return () => {
      active = false;
    };
  }, [link, router]);

  async function request(event: React.FormEvent) {
    event.preventDefault();
    setState("sending");
    const response = await fetch("/api/admin/sign-in-link", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ email }),
    });
    if (response.status === 429) {
      setLimited(((await response.json()) as { error: { message: string } }).error.message);
      setState("idle");
      return;
    }
    setLimited("");
    setState("sent");
  }

  if (link && state !== "failed") return <p className="text-slate">Signing you in</p>;
  return (
    <div className="max-w-md space-y-5">
      {state === "failed" && (
        <p role="alert" className="text-kumkum">That sign-in link is invalid, already used or expired. Request a new one.</p>
      )}
      {limited && <p role="alert" className="text-kumkum">{limited}</p>}
      {state === "sent" ? (
        <p role="status" className="text-lg">If this address may sign in, a link is on its way. It works for 15 minutes.</p>
      ) : (
        <form onSubmit={request} className="grid gap-4">
          <div>
            <label htmlFor="email" className="label">Email address</label>
            <input id="email" type="email" required className="field" value={email} autoComplete="email"
              onChange={(e) => setEmail(e.target.value)} />
          </div>
          <div>
            <button type="submit" disabled={state === "sending"}
              className="rounded-sm bg-gold px-6 py-3 font-semibold text-void hover:bg-[#f7ab60] disabled:opacity-60">
              Email me a sign-in link
            </button>
          </div>
        </form>
      )}
    </div>
  );
}
