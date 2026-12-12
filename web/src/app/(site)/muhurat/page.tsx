import type { Metadata } from "next";

import { MuhuratView } from "@/components/muhurat-view";

export const metadata: Metadata = {
  title: "Today's muhurat: Choghadiya, Hora, Abhijit and Rahu Kaal",
  description:
    "The day's Choghadiya and planetary horas, Brahma muhurta, Abhijit muhurta and the times to avoid (Rahu Kaal, Yamaganda, Gulika) for any city and date.",
};

export default function MuhuratPage() {
  return (
    <div className="mx-auto w-full max-w-6xl px-5 pt-8 pb-16 sm:px-8">
      <h1 className="font-display text-4xl font-bold tracking-tight sm:text-5xl">Muhurat for the day</h1>
      <p className="mt-4 mb-10 max-w-2xl text-lg leading-relaxed text-slate">
        The good and the difficult times of the day: Choghadiya, the planetary horas, Brahma muhurta, Abhijit and
        Rahu Kaal. Shown for your town once you choose it; any city and any date.
      </p>
      <MuhuratView />
      <p className="mt-12 max-w-3xl text-sm leading-relaxed text-slate">
        Every period is a fixed share of the time between sunrise and sunset, or sunset and the next sunrise, with
        sunrise taken when the top of the Sun appears, as printed panchangs give it. Published panchangs can differ by
        a minute or two. For a major event such as a wedding, families traditionally also consult an astrologer, who
        weighs the tithi, nakshatra and both charts.
      </p>
    </div>
  );
}
