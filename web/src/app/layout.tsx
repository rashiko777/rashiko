import type { Metadata } from "next";
import { Cormorant_Garamond, Figtree, Tiro_Devanagari_Hindi } from "next/font/google";

import { Analytics } from "@/components/analytics";

import { ThemeProvider } from "@/components/theme";
import { TooltipProvider } from "@/components/ui/tooltip";
import { SITE } from "@/lib/site";
import { cn } from "@/lib/utils";

import "./globals.css";

// Figtree for text and the interface, Cormorant Garamond for headings and the RASHIKO
// wordmark, and Tiro Devanagari for Devanagari (rashi names, graha letters). All self-hosted
// by Next.js: no request to Google at runtime. Tiro is not preloaded: the browser fetches it only
// on pages that show Devanagari.
const figtree = Figtree({ variable: "--font-figtree", subsets: ["latin"] });
const cormorant = Cormorant_Garamond({
  variable: "--font-cormorant",
  weight: ["600", "700"],
  subsets: ["latin"],
});
const tiro = Tiro_Devanagari_Hindi({ variable: "--font-tiro", weight: ["400"], subsets: ["devanagari"], preload: false });

export const metadata: Metadata = {
  metadataBase: new URL(SITE.url),
  title: { default: "Rashiko: your Janma Kundli, calculated precisely", template: "%s | Rashiko" },
  description:
    "Your Vedic birth chart (Janma Kundli) as a clear PDF: charts, planets, houses, dashas and " +
    "ashtakavarga, calculated with professional-grade astronomy.",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    // suppressHydrationWarning: the theme script sets the "dark" class before React loads.
    <html lang="en" suppressHydrationWarning className={cn("h-full", figtree.variable, cormorant.variable, tiro.variable)}>
      <body className="flex min-h-full flex-col font-sans antialiased">
        <ThemeProvider>
          <TooltipProvider delayDuration={200}>{children}</TooltipProvider>
        </ThemeProvider>
        <Analytics />
      </body>
    </html>
  );
}
