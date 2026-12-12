import type { Metadata } from "next";
import Link from "next/link";

import { Prose } from "@/components/prose";
import { SITE } from "@/lib/site";

export const metadata: Metadata = { title: "Terms" };

function FreeTerms() {
  return (
    <Prose title="Terms of use" updated={SITE.freeUpdated}>
      <p>
        These terms apply when you make a report on {SITE.brand}, which is free while it is in beta. By
        making a report you accept them.
      </p>

      <h2>The service</h2>
      <p>
        We calculate a Vedic birth chart from the birth details you give and prepare a PDF report
        for you to download. It is free during the beta; if paid reports are introduced, the price is
        shown before you order and nothing already made is charged for. The service is offered as it is, may change or stop at any
        time, and some reports are marked as beta while parts of them are still being checked.
      </p>

      <h2>Your details</h2>
      <p>
        The chart depends on the exact date, time and place of birth you enter. Please check them
        carefully: a report made from incorrect details will be incorrect. Enter another person&apos;s
        details only with their agreement.
      </p>

      <h2>What a report is</h2>
      <p>
        Reports contain astronomical calculations made with classical Vedic (Parashari) methods
        and their traditional interpretation. They are offered for guidance and interest and are not
        medical, legal, financial or psychological advice. Do not rely on them for decisions of that kind.
      </p>

      <h2>Use of reports</h2>
      <p>Your report is yours to keep, print and share with an astrologer or family members.</p>

      <h2>Open source</h2>
      <p>
        The software behind {SITE.brand} is published under the GNU Affero General Public License v3
        at <a href={SITE.sourceUrl}>{SITE.sourceUrl.replace("https://", "")}</a>. That licence governs
        the software; these terms govern the use of this website.
      </p>

      <h2>Liability</h2>
      <p>
        During the beta the service is free and provided without any warranty. To the extent the law allows, we are not
        liable for any loss arising from its use or from decisions made on the basis of a report.
      </p>

      <h2>Contact</h2>
      <p>
        Write to <a href={`mailto:${SITE.contactEmail}`}>{SITE.contactEmail}</a>, quoting the order
        reference shown on your report&apos;s page.
      </p>
    </Prose>
  );
}

export default function TermsPage() {
  if (SITE.free) return <FreeTerms />;
  return (
    <Prose title="Terms of service" updated={SITE.lastUpdated}>
      <p>
        These terms apply when you order a report from {SITE.brand}, operated by {SITE.legalName}.
        By placing an order you accept them.
      </p>

      <h2>The service</h2>
      <p>
        We calculate a Vedic birth chart (Janma Kundali) from the birth details you give and email
        it to you as a PDF, usually within a few minutes of payment.
      </p>

      <h2>Your details</h2>
      <p>
        The chart depends on the exact date, time and place of birth you enter. Please check them
        before paying: a report made from incorrect details is not a fault in the service.
      </p>

      <h2>What a report is</h2>
      <p>
        Reports contain astronomical calculations made with classical Vedic (Parashari) methods
        and, where a report says so, their traditional interpretation. They are offered for guidance and interest and are not medical,
        legal, financial or psychological advice. Do not rely on them for decisions of that kind.
      </p>

      <h2>Payment</h2>
      <p>Prices are shown in Indian rupees [tax treatment to be confirmed]. Payment is processed by Razorpay.</p>

      <h2>Refunds</h2>
      <p>See our <Link href="/refunds">refund policy</Link>.</p>

      <h2>Use of reports</h2>
      <p>Your report is for your personal use. You may print it and share it with an astrologer or family members.</p>

      <h2>Liability</h2>
      <p>
        Our total liability for any order is limited to the amount you paid for it. We are not
        liable for decisions made on the basis of a report.
      </p>

      <h2>Law and disputes</h2>
      <p>
        These terms are governed by the laws of India. Courts in {SITE.governingCity} have
        jurisdiction. Contact us first at <a href={`mailto:${SITE.contactEmail}`}>{SITE.contactEmail}</a>; most
        problems are resolved quickly.
      </p>
    </Prose>
  );
}
