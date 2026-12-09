import type { Metadata } from "next";
import { Hind, Martel } from "next/font/google";

import { SiteFooter, SiteHeader } from "@/components/site-chrome";

import "./globals.css";

// Both from the Indian Type Foundry, both with Devanagari: ready for Hindi pages later.
const martel = Martel({
  variable: "--font-martel",
  weight: ["400", "700", "800"],
  subsets: ["latin", "devanagari"],
});
const hind = Hind({
  variable: "--font-hind",
  weight: ["400", "500", "600"],
  subsets: ["latin", "devanagari"],
});

export const metadata: Metadata = {
  title: { default: "Rashiko: your Janma Kundli, calculated precisely", template: "%s | Rashiko" },
  description:
    "Your Vedic birth chart (Janma Kundli) as a clear PDF: charts, planets, houses, dashas and " +
    "ashtakavarga, calculated with professional-grade astronomy.",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="en" className={`${martel.variable} ${hind.variable} h-full`}>
      <body className="flex min-h-full flex-col">
        <SiteHeader />
        <main className="flex-1">{children}</main>
        <SiteFooter />
      </body>
    </html>
  );
}
