import type { Metadata } from "next";

import { OrdersList } from "@/components/support";

export const metadata: Metadata = { title: "Orders" };

export default function AdminOrdersPage() {
  return (
    <div className="grid gap-6">
      <h1 className="text-2xl font-semibold tracking-tight">Orders</h1>
      <div>
        <OrdersList />
      </div>
    </div>
  );
}
