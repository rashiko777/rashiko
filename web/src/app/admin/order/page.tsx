import type { Metadata } from "next";
import { Suspense } from "react";

import { OrderPage } from "@/components/support";

export const metadata: Metadata = { title: "Order", robots: { index: false, follow: false } };

export default function AdminOrderPage() {
  return (
    <div className="mx-auto w-full max-w-6xl px-6 pt-8 pb-10">
      <h1 className="font-display text-4xl font-extrabold tracking-tight">Admin</h1>
      <div className="mt-6">
        <Suspense fallback={<p className="text-slate">Loading the order</p>}>
          <OrderPage />
        </Suspense>
      </div>
    </div>
  );
}
