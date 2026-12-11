import type { Metadata } from "next";

import { Prose } from "@/components/prose";
import { SITE } from "@/lib/site";

export const metadata: Metadata = { title: "Refund policy" };

export default function RefundsPage() {
  if (SITE.free) {
    return (
      <Prose title="Refund policy" updated={SITE.freeUpdated}>
        <p>Every report on {SITE.brand} is free at the moment, so there is nothing to pay and nothing to refund.</p>
      </Prose>
    );
  }
  return (
    <Prose title="Refund policy" updated={SITE.lastUpdated}>
      <h2>Full refund</h2>
      <ul>
        <li>Your report was not delivered within 24 hours of a successful payment.</li>
        <li>You were charged more than once for the same order.</li>
        <li>The report contains a calculation error on our side.</li>
      </ul>

      <h2>No refund</h2>
      <p>
        Reports are prepared individually and delivered immediately, so we cannot refund a delivered
        report because of a change of mind, or because it was made from birth details entered
        incorrectly.
      </p>

      <h2>How to ask</h2>
      <p>
        Write to <a href={`mailto:${SITE.contactEmail}`}>{SITE.contactEmail}</a> within 7 days of your order with
        the order reference shown after ordering. Approved refunds are paid back to the original
        payment method through Razorpay, normally within 5–7 working days.
      </p>
    </Prose>
  );
}
