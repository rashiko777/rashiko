import type { Metadata } from "next";
import Link from "next/link";

import { Prose } from "@/components/prose";
import { SITE } from "@/lib/site";

export const metadata: Metadata = {
  title: "How we check our results",
  description: "How Rashiko's birth charts are calculated and compared with Jagannatha Hora, and what is still being checked.",
};

const CHECKS = [
  ["Ayanamsa", "Identical"],
  ["Planet positions", "Within 0.01″"],
  ["Lagna", "Within 0.01″"],
  ["Sunrise and sunset", "Within 1 second"],
  ["Dasha start times", "Within 2 minutes"],
] as const;

export default function HowWeCheckPage() {
  return (
    <Prose title="How we check our results">
      <p>
        Planet positions come from the Swiss Ephemeris, the astronomy that professional astrology software uses. We then
        compare whole charts with Jagannatha Hora, the reference software many astrologers trust, using the same settings:
        the sidereal zodiac with the Lahiri ayanamsa, whole sign houses and the Vimshottari dasha.
      </p>
      <h2>How close we are</h2>
      <p>The largest difference from Jagannatha Hora in our test charts:</p>
      <table className="w-full max-w-md text-left">
        <tbody>
          {CHECKS.map(([what, value]) => (
            <tr key={what} className="border-b border-border">
              <th scope="row" className="py-2.5 pr-4 font-normal">{what}</th>
              <td className="py-2.5 text-right font-semibold">{value}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <p>These comparisons run again automatically every time we change the code.</p>
      <h2>What is still being checked</h2>
      <ul>
        <li>The annual charts (Varshaphal) and planetary strength (Shadbala) pages of the Brihat and Comprehensive reports.</li>
        <li>The points tables used in Kundli matching: a few of them differ between traditions.</li>
        <li>The remedies in the Comprehensive report, which a traditional astrologer is reviewing.</li>
      </ul>
      <p>Each report that contains one of these says so before you order it.</p>
      <h2>Where the readings come from</h2>
      <p>
        The readings follow the classical Parashari texts, first of all the Brihat Parashara Hora Shastra. They describe
        tendencies as tradition reads them; they are not predictions or advice.
      </p>
      <h2>Read it yourself</h2>
      <p>
        All of the calculation code is public at <a href={SITE.sourceUrl}>{SITE.sourceUrl.replace("https://", "")}</a>.
        Found a difference from your own software? <Link href="/contact">Tell us</Link>; it helps everyone.
      </p>
    </Prose>
  );
}
