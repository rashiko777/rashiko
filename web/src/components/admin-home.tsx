"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";

import { RuleList, useAdminGuard } from "@/components/studio";
import { ADMIN_WRITE } from "@/lib/admin";

export function AdminHome() {
  const router = useRouter();
  const email = useAdminGuard();

  async function signOut() {
    await fetch("/api/admin/sign-out", { method: "POST", headers: ADMIN_WRITE });
    router.replace("/admin/sign-in");
  }

  if (!email) return <p className="text-slate">Checking your sign-in</p>;
  return (
    <div className="space-y-8">
      <div className="flex flex-wrap items-baseline justify-between gap-4">
        <p className="text-slate">Signed in as {email}</p>
        <div className="flex flex-wrap items-baseline gap-5">
          <Link href="/admin/rule/quick" className="rounded-sm bg-ink px-4 py-2 font-semibold text-paper hover:bg-turmeric-deep">Add a reading</Link>
          <Link href="/admin/rule/new" className="text-ink underline underline-offset-4">New rule (advanced)</Link>
          <Link href="/admin/analytics" className="text-ink underline underline-offset-4">Visitors and usage</Link>
          <Link href="/admin/orders" className="text-ink underline underline-offset-4">Orders</Link>
          <Link href="/admin/releases" className="text-ink underline underline-offset-4">Releases</Link>
          <button type="button" onClick={signOut} className="text-ink underline underline-offset-4">Sign out</button>
        </div>
      </div>
      <RuleList />
    </div>
  );
}
