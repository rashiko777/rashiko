import type { Metadata } from "next";

import { Prose } from "@/components/prose";
import { SITE } from "@/lib/site";

export const metadata: Metadata = { title: "Contact us" };

export default function ContactPage() {
  if (SITE.free) {
    return (
      <Prose title="Contact us" updated={SITE.freeUpdated}>
        <p>
          For questions about a report or your data, write to{" "}
          <a href={`mailto:${SITE.contactEmail}`}>{SITE.contactEmail}</a>. Please quote the order
          reference shown on your report&apos;s page. {SITE.brand} is a free, non-commercial project.
        </p>
        <p>
          Found a problem in the software? The source code is at{" "}
          <a href={SITE.sourceUrl}>{SITE.sourceUrl.replace("https://", "")}</a>.
        </p>
      </Prose>
    );
  }
  return (
    <Prose title="Contact us" updated={SITE.lastUpdated}>
      <p>
        For questions about an order, a refund or your data, write to{" "}
        <a href={`mailto:${SITE.contactEmail}`}>{SITE.contactEmail}</a>. Please quote the order reference
        shown after ordering. We reply within two working days.
      </p>

      <h2>Business details</h2>
      <p>
        {SITE.legalName}
        <br />
        {SITE.address}
      </p>

      <h2>Grievance officer</h2>
      <p>
        {SITE.grievanceOfficer}, reachable at <a href={`mailto:${SITE.contactEmail}`}>{SITE.contactEmail}</a>.
      </p>
    </Prose>
  );
}
