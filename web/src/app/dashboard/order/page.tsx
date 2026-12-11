import type { Metadata } from "next";
import { Suspense } from "react";

import { OrderPage } from "@/components/support";

export const metadata: Metadata = { title: "Order" };

export default function AdminOrderPage() {
  return (
    <div className="grid gap-6">
      <h1 className="text-2xl font-semibold tracking-tight">Order</h1>
      <div>
        <Suspense fallback={<p className="text-slate">Loading the order</p>}>
          <OrderPage />
        </Suspense>
      </div>
    </div>
  );
}
