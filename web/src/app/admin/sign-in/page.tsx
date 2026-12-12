import type { Metadata } from "next";

import { AdminSignIn } from "@/components/admin-sign-in";

export const metadata: Metadata = { title: "Sign in to the dashboard", robots: { index: false, follow: false } };

export default function AdminSignInPage() {
  return (
    <div className="mx-auto w-full max-w-6xl px-6 pt-8 pb-10">
      <h1 className="mb-6 font-display text-4xl font-extrabold tracking-tight">Sign in to the dashboard</h1>
      <AdminSignIn />
    </div>
  );
}
