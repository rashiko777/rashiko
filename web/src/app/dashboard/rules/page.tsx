import type { Metadata } from "next";

import { AdminHome } from "@/components/admin-home";

export const metadata: Metadata = { title: "Rule Studio" };

export default function AdminPage() {
  return (
    <div className="grid gap-6">
      <h1 className="text-2xl font-semibold tracking-tight">Rule studio</h1>
      <AdminHome />
    </div>
  );
}
