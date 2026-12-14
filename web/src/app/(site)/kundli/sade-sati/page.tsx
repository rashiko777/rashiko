import type { Metadata } from "next";

import { SadeSatiView } from "@/components/kundli/views";
import { ToolPage } from "@/components/tool-page";

export const metadata: Metadata = {
  title: "Sade Sati calculator: Saturn's seven and a half years, free",
  description: "Check whether Sade Sati is running for you, which phase it is in and when it ends, with every Sade Sati and dhaiya (Kantaka and Ashtama Shani) of your life.",
  alternates: { canonical: "/kundli/sade-sati" },
};

export default function Page() {
  return (
    <ToolPage
      path="/kundli/sade-sati"
      title="Sade Sati calculator"
      lead={
        <>
          <p>
            Sade Sati is the seven and a half years in which Saturn passes through the sign before your Moon sign, your
            Moon sign itself and the sign after it, about two and a half years in each: the rising, peak and setting
            phases. It comes about every thirty years, so two or three times in a life.
          </p>
          <p className="mt-3">
            The smaller periods, often called dhaiya, are Saturn in the 4th sign from the Moon (Kantaka Shani) and in the
            8th (Ashtama Shani). The classical texts read these as times that ask for patience and steady work, not as
            times of misfortune; how they go depends on the whole chart.
          </p>
        </>
      }
    >
      <SadeSatiView />
    </ToolPage>
  );
}
