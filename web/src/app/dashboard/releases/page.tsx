import type { Metadata } from "next";

import { Releases } from "@/components/studio-releases";

export const metadata: Metadata = { title: "Releases" };

export default function AdminReleasesPage() {
  return (
    <div className="grid gap-6">
      <h1 className="text-2xl font-semibold tracking-tight">Releases</h1>
      <div>
        <Releases />
      </div>
    </div>
  );
}
