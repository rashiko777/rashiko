import type { Metadata } from "next";

import { AdminHome } from "@/components/admin-home";

export const metadata: Metadata = { title: "Rule Studio", robots: { index: false, follow: false } };

export default function AdminPage() {
  return (
    <div className="mx-auto w-full max-w-6xl px-6 pt-8 pb-10">
      <h1 className="mb-6 font-display text-4xl font-extrabold tracking-tight">Rule Studio</h1>
      <AdminHome />
    </div>
  );
}
