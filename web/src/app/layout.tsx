import type { Metadata } from "next";
import { ViewTransition } from "react";
import { Cinzel, Cormorant_Garamond, Hind, Tiro_Devanagari_Hindi } from "next/font/google";

import { Analytics } from "@/components/analytics";
import { SiteFooter, SiteHeader } from "@/components/site-chrome";

import "./globals.css";

// Cormorant Garamond for headings, Cinzel for the RASHIKO wordmark only, Hind for text, and Tiro
// Devanagari for Devanagari (rashi names, graha letters). All self-hosted by Next.js: no request
// to Google at runtime. Only the Latin files are preloaded; Tiro is fetched by the browser on the
// pages that show Devanagari, so the rest download about 170 KB less.
const cormorant = Cormorant_Garamond({
  variable: "--font-cormorant",
  weight: ["600", "700"],
  subsets: ["latin"],
});
const tiro = Tiro_Devanagari_Hindi({ variable: "--font-tiro", weight: ["400"], subsets: ["devanagari"], preload: false });
const cinzel = Cinzel({ variable: "--font-cinzel", weight: ["600"], subsets: ["latin"] });
const hind = Hind({
  variable: "--font-hind",
  weight: ["400", "500", "600"],
  subsets: ["latin"],
});

export const metadata: Metadata = {
  title: { default: "Rashiko: your Janma Kundli, calculated precisely", template: "%s | Rashiko" },
  description:
    "Your Vedic birth chart (Janma Kundli) as a clear PDF: charts, planets, houses, dashas and " +
    "ashtakavarga, calculated with professional-grade astronomy.",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="en" className={`${cormorant.variable} ${cinzel.variable} ${hind.variable} ${tiro.variable} h-full`}>
      <body className="flex min-h-full flex-col">
        <SiteHeader />
        <main className="flex-1">
          {/* Moving between pages: the old page fades down, the new one rises in (the header stays). */}
          <ViewTransition default="page">{children}</ViewTransition>
        </main>
        <SiteFooter />
        <Analytics />
      </body>
    </html>
  );
}
