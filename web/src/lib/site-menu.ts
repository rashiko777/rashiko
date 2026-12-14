/**
 * The site's menu: six sections, each item with the one line that says what it is (the menu
 * plan of December 2026). Items marked ``soon`` are planned but not built yet: they stay out of
 * the menu until their page exists, so the menu never leads nowhere. The search box and the
 * breadcrumbs read the same list.
 */

export interface MenuItem {
  label: string;
  href: string;
  note: string;
  /** Extra words the search box finds it by. */
  words?: string;
  soon?: true;
}

export interface MenuSection {
  label: string;
  href: string;
  /** Paths (and their sub-paths) that belong to this section, for the current-page mark. */
  paths: string[];
  items: MenuItem[];
}

export const MENU: MenuSection[] = [
  {
    label: "Free Kundali",
    href: "/preview",
    paths: ["/preview", "/kundli", "/manglik", "/insights/yogas", "/insights/dasha", "/insights/divisional-charts"],
    items: [
      { label: "Generate Free Kundli", href: "/preview", note: "Create your Janma Kundali", words: "kundli birth chart janam kundali" },
      { label: "North Indian Chart", href: "/kundli/north-indian-chart", note: "View North Indian birth chart", words: "diamond chart kundli" },
      { label: "South Indian Chart", href: "/kundli/south-indian-chart", note: "View South Indian birth chart", words: "square chart kundli" },
      { label: "Planetary Positions", href: "/kundli/planetary-positions", note: "Graha positions, degrees and Nakshatras", words: "planets degrees longitude graha retrograde" },
      { label: "Lagna & Rashi", href: "/kundli/lagna-and-rashi", note: "Ascendant and Moon sign", words: "ascendant lagna moon sign rashi sun sign" },
      { label: "Nakshatra Finder", href: "/kundli/nakshatra-finder", note: "Discover your birth Nakshatra", words: "birth star nakshatra pada name letter" },
      { label: "Manglik Dosha", href: "/manglik", note: "Check Manglik status", words: "manglik mangal dosha kuja mars" },
      { label: "Sade Sati Calculator", href: "/kundli/sade-sati", note: "Check Saturn's Sade Sati", words: "sade sati shani saturn dhaiya panoti" },
      { label: "Yogas & Doshas", href: "/insights/yogas", note: "The combinations in your chart, explained", words: "yoga raja dhana dosha kaal sarp" },
      { label: "Your Dasha Periods", href: "/insights/dasha", note: "Your Mahadasha and Antardasha, free", words: "dasha mahadasha antardasha vimshottari" },
      { label: "Your Divisional Charts", href: "/insights/divisional-charts", note: "D2 to D60 charts, free", words: "varga navamsa d9 d10" },
    ],
  },
  {
    label: "Horoscope",
    href: "/rashiphal",
    paths: ["/rashiphal", "/horoscope", "/insights/transits"],
    items: [
      { label: "Today's Horoscope", href: "/rashiphal", note: "Today's predictions for all 12 Rashis", words: "rashiphal daily today" },
      { label: "Tomorrow's Horoscope", href: "/rashiphal/tomorrow", note: "Tomorrow's predictions for all 12 Rashis", words: "rashiphal kal tomorrow" },
      { label: "Weekly Horoscope", href: "/rashiphal/weekly", note: "Weekly predictions for all 12 Rashis" },
      { label: "Monthly Horoscope", href: "/rashiphal/monthly", note: "Monthly predictions for all 12 Rashis" },
      { label: "Yearly Horoscope", href: "/rashiphal/yearly", note: "Annual predictions for all 12 Rashis" },
      { label: "Personal Horoscope", href: "/horoscope/personal", note: "Predictions based on individual birth details", soon: true },
      { label: "Planetary Transits (Gochar)", href: "/insights/transits", note: "Current planetary movements and their effects", words: "transit gochar gochara saturn jupiter" },
      { label: "Nakshatra Predictions", href: "/rashiphal/nakshatra", note: "Predictions based on 27 Nakshatras" },
      { label: "Western Horoscope", href: "/horoscope", note: "By Sun sign, from your birth date", words: "zodiac sun sign western" },
    ],
  },
  {
    label: "Panchang",
    href: "/panchang",
    paths: ["/panchang", "/muhurat", "/festivals"],
    items: [
      { label: "Today's Panchang", href: "/panchang", note: "Complete daily Panchang", words: "panchang panchangam today" },
      { label: "Monthly Panchang", href: "/panchang/monthly", note: "Monthly calendar" },
      { label: "Hindu Calendar", href: "/panchang/hindu-calendar", note: "Hindu dates and months" },
      { label: "Tithi", href: "/panchang/tithi", note: "Lunar days", words: "tithi lunar day ekadashi purnima amavasya" },
      { label: "Nakshatra", href: "/panchang/nakshatra", note: "Daily Nakshatra", words: "nakshatra today star" },
      { label: "Rahu Kaal", href: "/panchang/rahu-kaal", note: "Inauspicious period", words: "rahu kaal kalam yamaganda gulika" },
      { label: "Choghadiya", href: "/panchang/choghadiya", note: "Auspicious time periods", words: "choghadiya chogadiya amrit shubh labh char" },
      { label: "Shubh Muhurat", href: "/muhurat", note: "Auspicious timings", words: "muhurat muhurta abhijit brahma hora" },
      { label: "Festivals", href: "/festivals", note: "Hindu festivals and observances", words: "festival diwali holi rakhi navratri dussehra" },
      { label: "Sunrise & Sunset", href: "/panchang/sunrise-sunset", note: "Location-based timings", words: "sunrise sunset suryoday suryast" },
    ],
  },
  {
    label: "Kundli Milan",
    href: "/milan",
    paths: ["/milan"],
    items: [
      { label: "Free Kundli Matching", href: "/milan", note: "Match two birth charts", words: "match matching marriage compatibility" },
      { label: "Ashtakoota Milan", href: "/milan/ashtakoota", note: "Eight Koota analysis", words: "ashtakoota koota kuta eight" },
      { label: "Guna Milan", href: "/milan/guna-milan", note: "36 Guna score", words: "guna milan 36 points score" },
      { label: "Manglik Compatibility", href: "/milan/manglik", note: "Manglik comparison", words: "manglik mangal dosha matching" },
      { label: "Nadi Dosha", href: "/milan/nadi-dosha", note: "Nadi compatibility", words: "nadi dosha" },
      { label: "Bhakoot Dosha", href: "/milan/bhakoot-dosha", note: "Bhakoot assessment", words: "bhakoot bhakut rashi koota dosha" },
      { label: "Detailed Compatibility Report", href: "/order?product=kundli-milan", note: "Comprehensive matching analysis", words: "report pdf milan matching" },
    ],
  },
  {
    label: "Reports",
    href: "/reports",
    paths: ["/reports", "/order"],
    items: [
      { label: "Janma Kundali", href: "/reports/janma-kundli", note: "Complete D1 birth chart", words: "report pdf detailed horoscope" },
      { label: "Comprehensive Vedic Horoscope", href: "/reports/comprehensive-horoscope", note: "Detailed life analysis", words: "report pdf full complete remedies upaya" },
      { label: "Brihat Kundali", href: "/reports/brihat-kundli", note: "Extended divisional chart analysis", words: "report pdf varshaphal" },
      { label: "Career & Business Report", href: "/reports/career-report", note: "Career and professional insights", words: "report job profession d10" },
      { label: "Marriage & Relationship Report", href: "/reports/marriage-report", note: "Marriage and relationship analysis", words: "report love spouse d9 manglik" },
      { label: "Wealth & Finance Report", href: "/reports/wealth-report", note: "Financial astrology", words: "report money dhana d2" },
      { label: "Dasha & Life Predictions", href: "/reports/dasha-report", note: "Planetary periods and predictions", words: "report dasha mahadasha antardasha vimshottari" },
      { label: "Divisional Charts", href: "/reports/divisional-charts-report", note: "D2 to D60 chart analysis", words: "report varga navamsa d9 d10" },
    ],
  },
  {
    label: "Learn",
    href: "/learn",
    paths: ["/learn"],
    items: [
      { label: "Vedic Astrology Basics", href: "/learn/vedic-astrology-basics", note: "Introduction to Jyotish", soon: true },
      { label: "9 Planets (Navagraha)", href: "/learn/navagraha", note: "Planetary significations", soon: true },
      { label: "12 Zodiac Signs", href: "/learn/rashis", note: "Rashi characteristics", soon: true },
      { label: "12 Houses (Bhavas)", href: "/learn/bhavas", note: "House meanings", soon: true },
      { label: "27 Nakshatras", href: "/learn/nakshatras", note: "Nakshatra knowledge", soon: true },
      { label: "27 Yogas", href: "/learn/yogas", note: "Traditional Yoga explanations", soon: true },
      { label: "Doshas in Astrology", href: "/learn/doshas", note: "Manglik, Kaal Sarp and others", soon: true },
      { label: "Vimshottari Dasha", href: "/learn/vimshottari-dasha", note: "Understanding planetary periods", soon: true },
      { label: "Divisional Charts", href: "/learn/divisional-charts", note: "D1–D60 explained", soon: true },
      { label: "Astrology Glossary", href: "/learn/glossary", note: "Important Jyotish terminology", soon: true },
    ],
  },
];

/** The menu as shown: built pages only, and only sections with something in them. */
export const LIVE_MENU: MenuSection[] = MENU.map((s) => ({ ...s, items: s.items.filter((i) => !i.soon) })).filter(
  (s) => s.items.length > 0,
);

const bare = (href: string) => href.split(/[?#]/)[0];

/** The section a path belongs to (for the current-page mark and the breadcrumbs). */
export function sectionOf(path: string): MenuSection | undefined {
  return LIVE_MENU.find((s) => s.paths.some((p) => path === p || path.startsWith(`${p}/`)));
}

/** The menu item for a path, if the path is one. */
export function itemOf(path: string): MenuItem | undefined {
  for (const s of LIVE_MENU) {
    const hit = s.items.find((i) => bare(i.href) === path && !i.href.includes("?"));
    if (hit) return hit;
  }
  return undefined;
}
