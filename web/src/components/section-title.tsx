import type { ReactNode } from "react";

import { cn } from "@/lib/utils";

/** A section's heading: a small label, the title, its line in Hindi and a few words under it. */
export function SectionTitle({
  id, label, title, hindi, lead, align = "center",
}: {
  id?: string;
  label?: string;
  title: string;
  hindi?: string;
  lead?: ReactNode;
  align?: "center" | "left";
}) {
  return (
    <div className={align === "center" ? "mx-auto max-w-3xl text-center" : undefined}>
      {label && <p className="mb-2 text-[13px] font-bold tracking-[0.18em] uppercase text-primary-text">{label}</p>}
      <h2 id={id} className="font-display text-[2.2rem] leading-[1.1] font-semibold text-balance sm:text-[2.9rem]">{title}</h2>
      {hindi && <p lang="hi" className="mt-1.5 font-deva text-[1.15rem] leading-snug text-primary-text sm:text-[1.3rem]">{hindi}</p>}
      {lead && <p className={cn("mt-3 text-[17px] leading-relaxed text-muted-foreground", align === "center" && "mx-auto max-w-2xl")}>{lead}</p>}
    </div>
  );
}
