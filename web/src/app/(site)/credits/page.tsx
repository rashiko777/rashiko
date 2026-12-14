import type { Metadata } from "next";

import { Prose } from "@/components/prose";
import { SITE } from "@/lib/site";

export const metadata: Metadata = { title: "Credits" };

export default function CreditsPage() {
  return (
    <Prose title="Credits">
      <p>Rashiko is built on the work of others. Thank you.</p>
      <ul>
        <li>
          <strong>Swiss Ephemeris</strong> by Astrodienst AG: planetary positions, used under the GNU
          Affero General Public License v3 (AGPL-3.0).
        </li>
        <li><strong>GeoNames</strong> (geonames.org): place names, coordinates and time zones, under CC BY 4.0.</li>
        <li><strong>IANA Time Zone Database</strong>: historical time zones and clock changes.</li>
        <li>
          <a href="https://db-ip.com">IP Geolocation by DB-IP</a>: the approximate city and country of
          visits, for our own visit counts, under CC BY 4.0.
        </li>
        <li><strong>Geist</strong> typeface by Vercel, <strong>Cormorant Garamond</strong> by Christian Thalmann, <strong>Cinzel</strong> by Natanael Gama and <strong>Tiro Devanagari Hindi</strong> by Tiro Typeworks, and, in the PDF reports, <strong>Hind</strong> by the Indian Type Foundry, all under the SIL Open Font License.</li>
        <li>
          Planet, Earth and Moon surface images (the 3D sky and the panchang Moon) by <strong>Solar System Scope</strong> (solarsystemscope.com), based on NASA
          mission data, under CC BY 4.0; reduced in size for the site.
        </li>
        <li>
          <strong>Jagannatha Hora</strong> by P.V.R. Narasimha Rao: the reference software we compare
          our calculations with. Rashiko does not use or contain any of its code.
        </li>
      </ul>

      <h2>Source code</h2>
      <p>
        Rashiko&apos;s complete source code, including this website, is published at{" "}
        <a href={SITE.sourceUrl}>{SITE.sourceUrl.replace("https://", "")}</a> under the GNU Affero
        General Public License v3. You may use, study, change and share it under that licence.
      </p>
    </Prose>
  );
}
