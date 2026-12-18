import Link from "next/link";

import { SiteFooter, SiteHeader } from "@/components/site-chrome";

export default function NotFound() {
  return (
    <>
    <SiteHeader />
    <main className="flex-1">
    <section className="mx-auto w-full max-w-3xl px-5 py-24 sm:px-8 sm:py-32">
      <p className="text-[15px] text-primary-text">Page not found</p>
      <h1 className="mt-2 font-display text-4xl font-bold sm:text-5xl">Nothing is at this address</h1>
      <p className="mt-4 max-w-xl text-[17px] leading-relaxed text-slate">
        The link may be old or mistyped. These are the places most people are looking for.
      </p>
      <ul className="mt-8 flex flex-wrap gap-3">
        {[
          ["/preview", "Get my free Kundli"],
          ["/rashiphal", "Today’s rashiphal"],
          ["/panchang", "Panchang and Rahu Kaal"],
          ["/", "Home"],
        ].map(([href, label], i) => (
          <li key={href}>
            <Link
              href={href}
              className={
                i === 0
                  ? "inline-block rounded-[10px] bg-gold px-5 py-2.5 font-semibold text-void hover:bg-[#ffb627]"
                  : "inline-block rounded-md border border-rule px-5 py-2.5 font-semibold text-ivory hover:border-gold/60"
              }
            >
              {label}
            </Link>
          </li>
        ))}
      </ul>
    </section>
    </main>
    <SiteFooter />
    </>
  );
}
