import type { Metadata } from "next";

import { PanchangFocusPage } from "@/components/panchang-focus-page";
import { ToolPage } from "@/components/tool-page";

export const metadata: Metadata = {
  title: "Sunrise and sunset times for your city",
  description: "Today's sunrise and sunset for any city and date, the length of the day, and why the Vedic day begins at sunrise.",
  alternates: { canonical: "/panchang/sunrise-sunset" },
};

export default function Page() {
  return (
    <ToolPage
      path="/panchang/sunrise-sunset"
      title="Sunrise and sunset"
      lead={
        <>
          <p>The times of sunrise and sunset for your town, worked out for its latitude and longitude. In the Vedic calendar the day runs from one sunrise to the next, so sunrise decides the day&rsquo;s tithi, nakshatra and weekday, and the daytime between sunrise and sunset is what Rahu Kaal, Choghadiya and the muhurtas divide.</p>
          <p className="mt-3">Sunrise here is the moment the top edge of the Sun appears on a clear, flat horizon, with the bending of light by the air allowed for, as printed panchangs give it. Hills, buildings and haze can make the Sun appear a few minutes later.</p>
        </>
      }
    >
      <PanchangFocusPage focus="sunrise-sunset" />
    </ToolPage>
  );
}
