import type { Metadata } from "next";

import { DeletionRequestForm } from "@/components/deletion";
import { SITE } from "@/lib/site";

export const metadata: Metadata = { title: "Delete my data" };

export default function DeleteMyDataPage() {
  return (
    <div className="mx-auto w-full max-w-6xl px-6 pt-8 pb-10">
      <h1 className="font-display text-4xl font-extrabold tracking-tight">Delete my data</h1>
      {SITE.free ? (
        <div className="mt-4 max-w-xl space-y-4 text-lg leading-relaxed text-slate">
          <p>
            We delete everything automatically {SITE.freeRetentionDays} days after a report is made.
            We keep no email address, so to delete it sooner, open your report&apos;s page (the
            address you were given when you made it) and choose &ldquo;Delete my details and this
            report now&rdquo;.
          </p>
          <p>Without that address nobody, including us, can connect a stored chart to you.</p>
        </div>
      ) : (
        <>
          <p className="mt-4 mb-10 max-w-xl text-lg leading-relaxed text-slate">
            We delete everything automatically a year after an order. To delete it now, enter the email
            address you ordered with and we will send you a confirmation link.
          </p>
          <DeletionRequestForm />
        </>
      )}
    </div>
  );
}
