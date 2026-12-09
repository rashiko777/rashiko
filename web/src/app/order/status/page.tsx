import type { Metadata } from "next";

import { OrderStatus } from "@/components/order-status";

export const metadata: Metadata = { title: "Your order", robots: { index: false } };

export default function OrderStatusPage() {
  return (
    <div className="mx-auto w-full max-w-6xl px-6 pt-8 pb-10">
      <OrderStatus />
    </div>
  );
}
