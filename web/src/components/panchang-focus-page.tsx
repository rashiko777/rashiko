import { Suspense } from "react";

import { PanchangView, type PanchangFocus } from "@/components/panchang-view";
import { getPanchang } from "@/lib/server-api";

async function Today({ focus }: { focus: PanchangFocus }) {
  return <PanchangView initial={await getPanchang()} focus={focus} />;
}

/** Today's panchang with one part of it first (for the Tithi, Nakshatra, Rahu Kaal and Sunrise
 * pages); any city and date. */
export function PanchangFocusPage({ focus }: { focus: PanchangFocus }) {
  return (
    <Suspense fallback={<p className="text-slate">Calculating today&rsquo;s panchang</p>}>
      <Today focus={focus} />
    </Suspense>
  );
}
