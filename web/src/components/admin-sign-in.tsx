"use client";

import { useRouter } from "next/navigation";
import { useEffect, useMemo, useState, useSyncExternalStore } from "react";

import { Button } from "@/components/ui/button";
import { adminMe, parseSignInFragment } from "@/lib/admin";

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

  // A device that is already signed in (a trusted one) goes straight to the dashboard.
  useEffect(() => {
    let active = true;
    void adminMe().then((me) => {
      if (active && me && !link) router.replace("/dashboard");
    });
    return () => {
      active = false;
    };
  }, [link, router]);

  // Arriving from a sign-in or invite link: the visitor chooses how long this device stays signed in.
  async function signInWith(trust: boolean) {
    if (!link) return;
    setState("signing");
    const response = await fetch("/api/admin/session", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ link_id: link.linkId, token: link.token, trust }),
    });
    if (response.ok) router.replace("/dashboard");
    else setState("failed");
  }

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

  if (link && state !== "failed")
    return (
      <div className="grid max-w-lg gap-5">
        <p className="text-[17px] text-ink">Is this your own computer or phone?</p>
        <div className="grid gap-3 sm:grid-cols-2">
          <Button size="lg" disabled={state === "signing"} onClick={() => void signInWith(true)}>
            Yes, trust this device
          </Button>
          <Button size="lg" variant="outline" disabled={state === "signing"} onClick={() => void signInWith(false)}>
            No, sign in for 12 hours
          </Button>
        </div>
        <p className="text-[14px] leading-relaxed text-slate">
          A trusted device stays signed in for 90 days. You can sign it out at any time under Settings, People and
          devices. On a shared or public computer, choose 12 hours.
        </p>
      </div>
    );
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
              className="rounded-[10px] bg-gold px-6 py-3 font-semibold text-void hover:bg-[#ffb627] disabled:opacity-60">
              Email me a sign-in link
            </button>
          </div>
        </form>
      )}
    </div>
  );
}
