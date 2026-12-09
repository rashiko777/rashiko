import Link from "next/link";
import { Suspense } from "react";

import { Tiers } from "@/components/tiers";
import { formatPrice } from "@/lib/api/client";
import { getProducts, getSky } from "@/lib/server-api";
import { SITE } from "@/lib/site";

const INSIDE = [
  ["Birth details and panchanga", "Tithi, weekday, nakshatra, yoga, karana, sunrise and sunset for your birth."],
  ["Rasi, Navamsa and Chandra Lagna charts", "Drawn in North Indian or South Indian style, or both."],
  ["Planet table", "Sign, degree, nakshatra and pada, house, dignity, retrograde and combustion."],
  ["Houses", "Where each house begins and ends, and which planets sit in it."],
  ["Divisional charts", "D2, D3, D7, D10, D12, D30 and D60, each drawn, with a summary table."],
  ["Vimshottari dasha", "Every mahadasha with dates, the antardashas you are in now and next."],
  ["Ashtakavarga", "Benefic points for each planet and sign, with the totals."],
  ["How it is calculated", "Every setting we use, and why another program's dates can differ by a few days."],
] as const;

const CHECKS = [
  ["Ayanamsa", "identical"],
  ["Planet positions", "within 0.01″"],
  ["Lagna", "within 0.01″"],
  ["Sunrise and sunset", "within 1 second"],
  ["Dasha start times", "within 2 minutes"],
] as const;

async function LiveSky() {
  const sky = await getSky();
  if (!sky) {
    return (
      <p className="max-w-sm text-slate">
        The live chart is unavailable at the moment. Your report is not affected.
      </p>
    );
  }
  return (
    <figure className="w-full max-w-[420px]">
      <div
        className="chart-draw sky-glow aspect-square w-full p-3 [&_svg]:h-full [&_svg]:w-full"
        // The SVG is produced by our own API from computed data, with all text escaped.
        dangerouslySetInnerHTML={{ __html: sky.svg }}
      />
      <figcaption className="mt-4 text-[15px] leading-relaxed text-slate">
        The sky over {sky.place} at {sky.local_time} today: Lagna in {sky.lagna}, Moon in{" "}
        {sky.moon_sign} ({sky.moon_nakshatra}), {sky.tithi}, {sky.vara}. Calculated a moment ago
        by the same engine that prepares your report.
      </figcaption>
    </figure>
  );
}

function SkyPlaceholder() {
  return <div className="aspect-square w-full max-w-[420px] border border-rule" aria-hidden />;
}

async function OrderButton() {
  const kundli = (await getProducts()).find((p) => p.id === "janma-kundli");
  const price = kundli ? ` for ${formatPrice(kundli.amount, kundli.currency)}` : "";
  return (
    <Link
      href="/order"
      className="inline-block rounded-sm bg-turmeric px-6 py-3 text-lg font-semibold text-ink hover:bg-turmeric-deep hover:text-paper"
    >
      {SITE.free ? "Get your Janma Kundli, free" : `Order your Janma Kundli${price}`}
    </Link>
  );
}

async function ReportTiers() {
  return <Tiers products={await getProducts()} />;
}

export default function Home() {
  return (
    <>
      <section className="mx-auto grid w-full max-w-6xl items-center gap-14 px-6 pt-10 pb-20 md:grid-cols-[1.1fr_1fr]">
        <div className="max-w-xl">
          <h1 className="font-display text-[2.6rem] leading-[1.12] font-extrabold tracking-tight sm:text-[3.4rem]">
            Your birth chart, calculated to the arc-second.
          </h1>
          <p className="mt-6 max-w-[34rem] text-lg leading-relaxed text-slate">
            Rashiko prepares your Janma Kundli with the astronomy professional astrologers rely on,
            and checks it against Jagannatha Hora.{" "}
            {SITE.free
              ? "It is free: you download a clear, printable PDF a minute or two after entering the birth details."
              : "You receive a clear, printable PDF by email, usually within a few minutes."}
          </p>
          <div className="mt-9 flex flex-wrap items-center gap-x-6 gap-y-3">
            <Suspense fallback={<span className="text-slate">Loading price</span>}>
              <OrderButton />
            </Suspense>
            <Link href="/preview" className="text-ink underline decoration-rule underline-offset-4 hover:decoration-turmeric">
              Or see your chart free first
            </Link>
          </div>
        </div>
        <Suspense fallback={<SkyPlaceholder />}>
          <LiveSky />
        </Suspense>
      </section>

      <section id="inside" className="border-t border-rule bg-paper-deep/60">
        <div className="mx-auto grid w-full max-w-6xl gap-10 px-6 py-16 md:grid-cols-[1fr_2fr]">
          <div>
            <h2 className="font-display text-3xl font-bold">What your Kundli contains</h2>
            <p className="mt-4 text-slate">About nine A4 pages, ready to print or share with your astrologer.</p>
          </div>
          <dl className="grid gap-x-10 gap-y-6 sm:grid-cols-2">
            {INSIDE.map(([term, detail]) => (
              <div key={term}>
                <dt className="font-semibold">{term}</dt>
                <dd className="mt-1 text-[15px] leading-relaxed text-slate">{detail}</dd>
              </div>
            ))}
          </dl>
        </div>
      </section>

      <section id="reports" className="mx-auto w-full max-w-6xl px-6 py-16">
        <h2 className="font-display text-3xl font-bold">Choose your report</h2>
        <p className="mt-3 mb-10 max-w-2xl text-slate">
          Start with a free look at your chart. Every report is calculated the same way and checked
          against Jagannatha Hora; the readings are added on top, never instead.
        </p>
        <Suspense fallback={<p className="text-slate">Loading reports</p>}>
          <ReportTiers />
        </Suspense>
      </section>

      <section className="mx-auto grid w-full max-w-6xl gap-10 px-6 py-16 md:grid-cols-[1fr_2fr]">
        <div>
          <h2 className="font-display text-3xl font-bold">Checked, not assumed</h2>
          <p className="mt-4 max-w-sm text-slate">
            We compare our results with Jagannatha Hora, the reference software many astrologers
            use. In our test charts the differences are:
          </p>
        </div>
        <table className="w-full max-w-xl self-start text-left">
          <caption className="sr-only">Differences from Jagannatha Hora in our test charts</caption>
          <tbody>
            {CHECKS.map(([what, result]) => (
              <tr key={what} className="border-b border-rule">
                <th scope="row" className="py-3 pr-6 font-medium">{what}</th>
                <td className="py-3 font-display text-lg text-ink">{result}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>

      <section className="mx-auto w-full max-w-6xl px-6 py-16">
        <h2 className="font-display text-3xl font-bold">How ordering works</h2>
        <ol className="mt-8 grid gap-8 sm:grid-cols-3">
          {[
            ["Enter the birth details", "Date, exact time and place of birth. We find the place's coordinates and time zone for you."],
            ...(SITE.free
              ? [
                  ["Wait a minute or two", "The chart is calculated and the report written while you watch the page."],
                  ["Download your PDF", "Save it and print it. No payment, no email address, no account."],
                ]
              : [
                  ["Pay securely", "UPI, card or netbanking through Razorpay. We never see your card details."],
                  ["Receive your PDF", "It arrives by email, usually within a few minutes of payment."],
                ]),
          ].map(([title, text], index) => (
            <li key={title}>
              <span className="font-display text-4xl font-extrabold text-turmeric" aria-hidden>
                {index + 1}
              </span>
              <h3 className="mt-2 text-lg font-semibold">{title}</h3>
              <p className="mt-1 text-[15px] leading-relaxed text-slate">{text}</p>
            </li>
          ))}
        </ol>
      </section>

      <section className="border-t border-rule">
        <div className="mx-auto w-full max-w-6xl px-6 py-16">
          <h2 className="font-display text-3xl font-bold">Your birth details stay private</h2>
          <p className="mt-4 max-w-2xl leading-relaxed text-slate">
            {SITE.free
              ? `Names and birth details are encrypted before they are stored and are used only to prepare your report. We ask for no email address. Everything is deleted automatically after ${SITE.freeRetentionDays} days, and you can`
              : "Names, birth details and email addresses are encrypted before they are stored and are used only to prepare and send your report. Everything is deleted automatically after a year, and you can"}{" "}
            <Link href="/delete-my-data" className="text-ink underline underline-offset-4">
              delete it yourself
            </Link>{" "}
            at any time.
          </p>
        </div>
      </section>
    </>
  );
}
