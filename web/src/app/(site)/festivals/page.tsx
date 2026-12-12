import type { Metadata } from "next";

import { FestivalsView } from "@/components/festivals-view";

export const metadata: Metadata = {
  title: "Hindu festivals this year: dates for your city",
  description:
    "Diwali, Holi, Raksha Bandhan, Janmashtami, Navratri and more, with their tithis, calculated for your city from the Sun and the Moon.",
};

export default function FestivalsPage() {
  return (
    <div className="mx-auto w-full max-w-6xl px-5 pt-8 pb-16 sm:px-8">
      <h1 className="font-display text-4xl font-bold tracking-tight sm:text-5xl">Festivals</h1>
      <p className="mt-4 mb-10 max-w-2xl text-lg leading-relaxed text-slate">
        The year&rsquo;s main festivals with their tithis, worked out for your town from the positions of the Sun and
        the Moon, the way a panchang is made.
      </p>
      <FestivalsView />
      <p className="mt-12 max-w-3xl text-sm leading-relaxed text-slate">
        Lunar months run from new moon to new moon and are named by the Sun&rsquo;s sign when they begin. Each festival
        falls on the day its tithi covers the time of day its worship belongs to: sunrise for most, midday for Ram
        Navami and Ganesh Chaturthi, the evening for Diwali and Holika Dahan, midnight for Shivaratri. Raksha Bandhan
        and Holika Dahan also avoid Bhadra. Regional and family traditions sometimes keep a festival a day apart; the
        dates here follow the most widely used North Indian reckoning.
      </p>
    </div>
  );
}
