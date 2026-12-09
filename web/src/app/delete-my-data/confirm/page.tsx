import type { Metadata } from "next";

import { DeletionConfirm } from "@/components/deletion";

export const metadata: Metadata = { title: "Confirm deletion", robots: { index: false } };

export default function ConfirmDeletionPage() {
  return (
    <div className="mx-auto w-full max-w-6xl px-6 pt-8 pb-10">
      <h1 className="mb-6 font-display text-4xl font-extrabold tracking-tight">Confirm deletion</h1>
      <DeletionConfirm />
    </div>
  );
}
