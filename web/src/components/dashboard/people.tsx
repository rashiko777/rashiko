"use client";

import { Check, Copy, Laptop, ShieldCheck, Trash2, UserPlus } from "lucide-react";
import { useCallback, useEffect, useState } from "react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Separator } from "@/components/ui/separator";
import { ADMIN_WRITE, adminMe } from "@/lib/admin";
import type { components } from "@/lib/api/schema";

type Person = components["schemas"]["Person"];
type Invite = components["schemas"]["Invite"];

const when = (iso: string) =>
  new Date(iso).toLocaleString("en-IN", { day: "numeric", month: "short", year: "numeric", hour: "numeric", minute: "2-digit" });
const day = (iso: string) => new Date(iso).toLocaleDateString("en-IN", { day: "numeric", month: "short", year: "numeric" });

/** Who can open the dashboard, and the devices they are signed in on. Owners add and remove people. */
export function PeoplePanel() {
  const [people, setPeople] = useState<Person[] | null>(null);
  const [owner, setOwner] = useState(false);
  const [email, setEmail] = useState("");
  const [invite, setInvite] = useState<(Invite & { email: string }) | null>(null);
  const [copied, setCopied] = useState(false);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const load = useCallback(async () => {
    const [me, response] = await Promise.all([adminMe(), fetch("/api/admin/people", { cache: "no-store" })]);
    setOwner(!!me?.owner);
    if (response.ok) setPeople((await response.json()) as Person[]);
  }, []);

  useEffect(() => {
    let active = true;
    void Promise.all([adminMe(), fetch("/api/admin/people", { cache: "no-store" })]).then(async ([me, response]) => {
      if (!active) return;
      setOwner(!!me?.owner);
      if (response.ok) setPeople((await response.json()) as Person[]);
    });
    return () => {
      active = false;
    };
  }, []);

  async function add(event: React.FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError("");
    const response = await fetch("/api/admin/people", {
      method: "POST",
      headers: { "Content-Type": "application/json", ...ADMIN_WRITE },
      body: JSON.stringify({ email }),
    });
    setBusy(false);
    if (!response.ok) {
      setError(response.status === 422 ? "Enter a valid email address." : "Could not add them. Try again.");
      return;
    }
    setInvite({ ...((await response.json()) as Invite), email });
    setCopied(false);
    setEmail("");
    await load();
  }

  async function remove(person: Person) {
    if (!person.id) return;
    await fetch(`/api/admin/people/${person.id}`, { method: "DELETE", headers: ADMIN_WRITE });
    await load();
  }

  async function signOut(sessionId: string) {
    await fetch(`/api/admin/devices/${sessionId}`, { method: "DELETE", headers: ADMIN_WRITE });
    await load();
  }

  async function copy() {
    if (!invite) return;
    await navigator.clipboard.writeText(invite.url);
    setCopied(true);
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle>People and devices</CardTitle>
        <CardDescription>
          {owner
            ? "Everyone who can open this dashboard, and the devices they are signed in on. Removing someone signs them out everywhere."
            : "The devices you are signed in on."}
        </CardDescription>
      </CardHeader>
      <CardContent className="grid gap-6">
        {owner && (
          <form onSubmit={add} className="grid gap-2">
            <Label htmlFor="invite-email">Add someone</Label>
            <div className="flex flex-wrap gap-2">
              <Input
                id="invite-email"
                type="email"
                required
                placeholder="their.email@example.com"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className="max-w-sm"
              />
              <Button type="submit" disabled={busy}>
                <UserPlus /> Make an invite link
              </Button>
            </div>
            {error && <p role="alert" className="text-sm text-destructive">{error}</p>}
            <p className="text-sm text-muted-foreground">
              You get a sign-in link to send them yourself (on WhatsApp, say). It works once, within 7 days. Send it only to
              them: whoever opens it gets in.
            </p>
          </form>
        )}

        {invite && (
          <div role="status" className="grid gap-2 rounded-lg border border-primary/50 bg-primary/5 p-4">
            <p className="text-sm font-medium">Invite link for {invite.email}, valid until {when(invite.expires_at)}</p>
            <div className="flex flex-wrap gap-2">
              <Input readOnly value={invite.url} aria-label="Invite link" className="max-w-xl font-mono text-xs" onFocus={(e) => e.target.select()} />
              <Button type="button" variant="outline" onClick={() => void copy()}>
                {copied ? <Check /> : <Copy />} {copied ? "Copied" : "Copy link"}
              </Button>
            </div>
            <p className="text-xs text-muted-foreground">This link is shown only now. If it is lost, make a new one.</p>
          </div>
        )}

        {people === null ? (
          <p className="text-sm text-muted-foreground">Loading</p>
        ) : (
          <ul className="grid gap-4">
            {people.map((person, i) => (
              <li key={person.email} className="grid gap-3">
                {i > 0 && <Separator />}
                <div className="flex flex-wrap items-center gap-2">
                  <span className="font-medium">{person.email}</span>
                  {person.owner ? (
                    <Badge variant="secondary"><ShieldCheck /> Owner</Badge>
                  ) : (
                    <Badge variant="outline">Admin since {person.added_at ? day(person.added_at) : "—"}</Badge>
                  )}
                  {owner && !person.owner && (
                    <Button variant="ghost" size="sm" className="ml-auto text-destructive" onClick={() => void remove(person)}>
                      <Trash2 /> Remove
                    </Button>
                  )}
                </div>
                {person.devices.length === 0 ? (
                  <p className="text-sm text-muted-foreground">Not signed in on any device.</p>
                ) : (
                  <ul className="grid gap-2">
                    {person.devices.map((d) => (
                      <li key={d.session_id} className="flex flex-wrap items-center gap-3 rounded-md bg-muted/50 px-3 py-2 text-sm">
                        <Laptop className="size-4 text-muted-foreground" aria-hidden />
                        <span className="font-medium">{d.device ?? "A browser"}</span>
                        {d.current && <Badge>This device</Badge>}
                        <span className="text-muted-foreground">
                          {d.trusted ? "Trusted" : "12-hour sign-in"}, signed in {when(d.signed_in_at)}, until {day(d.expires_at)}
                        </span>
                        {!d.current && (
                          <Button variant="ghost" size="sm" className="ml-auto" onClick={() => void signOut(d.session_id)}>
                            Sign out
                          </Button>
                        )}
                      </li>
                    ))}
                  </ul>
                )}
              </li>
            ))}
          </ul>
        )}
      </CardContent>
    </Card>
  );
}
