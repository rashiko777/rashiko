import type { Metadata } from "next";
import Link from "next/link";

import { Prose } from "@/components/prose";
import { SITE } from "@/lib/site";

export const metadata: Metadata = { title: "Privacy policy" };

function FreePrivacy() {
  return (
    <Prose title="Privacy policy" updated={SITE.freeUpdated}>
      <p>
        This policy explains what {SITE.brand} collects, why, how it is protected and how it is
        deleted. {SITE.brand} is a free, non-commercial project.
      </p>

      <h2>What we collect</h2>
      <ul>
        <li>For the report: the name to print, gender if you choose to give it, date and time of birth, and the birth place you select (with its coordinates and time zone).</li>
        <li>Nothing else: no email address, no phone number, no account and no payment details.</li>
      </ul>
      <p>We do not use advertising or tracking cookies, and we do not sell or share your data.</p>

      <h2>How we use it</h2>
      <p>Only to calculate your chart and prepare the report you download.</p>

      <h2>How it is protected</h2>
      <ul>
        <li>Your name and birth details are encrypted before they are stored, with keys kept separately from the data.</li>
        <li>The report is stored encrypted, so that you can download it again from your report&apos;s page.</li>
        <li>Only someone with your report&apos;s page address can see the report; we do not show it anywhere else.</li>
        <li>Our logs record order numbers, never names or birth details.</li>
        <li>Place search runs on our own servers; what you type is not sent to third parties.</li>
      </ul>

      <h2>How long we keep it</h2>
      <p>
        {SITE.freeRetentionDays} days after the report is made, then everything is deleted
        automatically. You can delete it sooner yourself from your report&apos;s page, and the{" "}
        <Link href="/delete-my-data">delete my data</Link> page explains how.
      </p>

      <h2>Your rights</h2>
      <p>
        For any privacy question, write to <a href={`mailto:${SITE.contactEmail}`}>{SITE.contactEmail}</a>.
        Because we keep no contact details, quote the order reference shown on your report&apos;s page.
      </p>

      <h2>Service providers</h2>
      <p>
        The site and its database run on DigitalOcean&apos;s servers, which store the encrypted data on
        our behalf and only to provide that service.
      </p>

      <h2>Changes</h2>
      <p>If this policy changes, the date at the top changes too.</p>
    </Prose>
  );
}

export default function PrivacyPage() {
  if (SITE.free) return <FreePrivacy />;
  return (
    <Prose title="Privacy policy" updated={SITE.lastUpdated}>
      <p>
        This policy explains what {SITE.brand} collects, why, how it is protected and how you can
        have it deleted. {SITE.brand} is operated by {SITE.legalName}, {SITE.address}.
      </p>

      <h2>What we collect</h2>
      <ul>
        <li>For the report: the name to print, gender if you choose to give it, date and time of birth, and the birth place you select (with its coordinates and time zone).</li>
        <li>For delivery: your email address.</li>
        <li>For payment: Razorpay processes your payment. We receive only a payment reference, the amount and whether it succeeded; never card, UPI or bank details.</li>
      </ul>
      <p>We do not use advertising or tracking cookies, and we do not sell or share your data for marketing.</p>

      <h2>How we use it</h2>
      <p>Only to calculate and prepare your report, email it to you, handle payment and refunds, and answer your questions.</p>

      <h2>How it is protected</h2>
      <ul>
        <li>Your name, birth details and email address are encrypted before they are stored, with keys kept separately from the data.</li>
        <li>Reports are stored encrypted and only to be able to resend them.</li>
        <li>Our logs record order numbers, never names, birth details or email addresses.</li>
        <li>Place search runs on our own servers; what you type is not sent to third parties.</li>
      </ul>

      <h2>How long we keep it</h2>
      <ul>
        <li>Paid orders: {SITE.retentionDays} days after the order, then deleted automatically.</li>
        <li>Orders that are never paid expire after {SITE.unpaidExpiryHours} hours and are deleted {SITE.expiredRetentionDays} days later.</li>
        <li>Payment records (amount, date and payment reference, without your personal details) are kept as long as tax law requires.</li>
      </ul>

      <h2>Your rights</h2>
      <p>
        You can have all your data deleted at any time on the <Link href="/delete-my-data">delete my data</Link> page.
        To access or correct your data, or for any privacy question, write to{" "}
        <a href={`mailto:${SITE.contactEmail}`}>{SITE.contactEmail}</a>. Our grievance officer under India&apos;s
        Digital Personal Data Protection Act, 2023 is {SITE.grievanceOfficer}, reachable at the same address.
      </p>

      <h2>Service providers</h2>
      <p>
        We use Razorpay for payments, an email delivery service to send reports, and a hosting
        provider for our servers. They process data only on our instructions and only to provide
        their service.
      </p>

      <h2>Changes</h2>
      <p>If this policy changes, the date at the top changes too. Significant changes apply only to orders placed afterwards.</p>
    </Prose>
  );
}
