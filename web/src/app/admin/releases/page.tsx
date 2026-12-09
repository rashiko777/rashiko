import type { Metadata } from "next";

import { Releases } from "@/components/studio-releases";

export const metadata: Metadata = { title: "Releases", robots: { index: false, follow: false } };

export default function AdminReleasesPage() {
  return (
    <div className="mx-auto w-full max-w-6xl px-6 pt-8 pb-10">
      <h1 className="font-display text-4xl font-extrabold tracking-tight">Rule Studio</h1>
      <div className="mt-6">
        <Releases />
      </div>
    </div>
  );
}
