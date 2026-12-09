import type { Metadata } from "next";

import { OrdersList } from "@/components/support";

export const metadata: Metadata = { title: "Orders", robots: { index: false, follow: false } };

export default function AdminOrdersPage() {
  return (
    <div className="mx-auto w-full max-w-6xl px-6 pt-8 pb-10">
      <h1 className="font-display text-4xl font-extrabold tracking-tight">Admin</h1>
      <div className="mt-6">
        <OrdersList />
      </div>
    </div>
  );
}
