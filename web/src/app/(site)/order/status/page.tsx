import type { Metadata } from "next";

import { NextSteps } from "@/components/next-steps";
import { OrderStatus } from "@/components/order-status";

export const metadata: Metadata = { title: "Your order", robots: { index: false } };

export default function OrderStatusPage() {
  return (
    <div className="mx-auto w-full max-w-6xl px-6 pt-8 pb-10">
      <OrderStatus />
      <NextSteps from="report" title="While you are here" />
    </div>
  );
}
