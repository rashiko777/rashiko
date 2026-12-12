"use client";

import Link from "next/link";

import { ArrowRight } from "@/components/art";
import { placeName, signSlug, useMyChart } from "@/lib/me";
import { SITE } from "@/lib/site";

export function Journey() {
  const me = useMyChart();
  const steps = [
    {
      title: me ? "Your Janma Kundali" : "Your free Janma Kundali",
      text: me
        ? `${me.moonSign} Moon, ${me.lagna} Lagna, born in ${me.moonNakshatra}. Open it again any time; it is remembered on this device.`
        : "Date, time and place of birth in; your Rasi chart, Moon sign, nakshatra, name letters, Manglik and Sade Sati out. Nothing to sign up for.",
      href: "/preview",
      action: me ? "Open my Kundali" : "Generate My Free Kundali",
    },
    {
      title: "Follow your day",
      text: me
        ? `The rashiphal for your ${me.moonSign} Moon and the panchang for ${placeName(me.place)}, worked out fresh every day.`
        : "Your Moon sign's rashiphal, and the panchang and Rahu Kaal for your city, worked out fresh every day.",
      href: me ? `/rashiphal/${signSlug(me.moonSign)}` : "/rashiphal",
      action: me ? `Today for ${me.moonSign} Moon` : "Today's rashiphal",
    },
    {
      title: "Read your whole Kundali",
      text: "The Detailed Horoscope: about 110 pages of charts, your dashas with dates and readings on every area of life, as a PDF to keep.",
      href: "/order?product=janma-kundli",
      action: SITE.free ? "Get the report, free" : "Get the report",
    },
  ];
  return (
    <ol className="mt-12 grid grid-cols-1 gap-6 md:grid-cols-3">
      {steps.map((step, index) => (
        <li key={step.title} className="relative flex flex-col rounded-2xl border border-gold-soft bg-surface/70 p-6">
          <span aria-hidden className="font-display text-5xl leading-none font-bold text-gold">{index + 1}</span>
          <h3 className="mt-3 font-display text-[1.7rem] leading-tight font-bold">{step.title}</h3>
          <p className="mt-2 flex-1 text-[15px] leading-relaxed text-slate">{step.text}</p>
          <Link href={step.href} className="mt-5 inline-flex items-center gap-2 self-start font-semibold text-ink underline decoration-gold underline-offset-[6px] hover:text-turmeric-deep">
            {step.action}
            <ArrowRight size={16} />
          </Link>
        </li>
      ))}
    </ol>
  );
}
