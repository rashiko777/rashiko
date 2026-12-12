"use client";

import { useRouter } from "next/navigation";
import { useEffect, useId, useMemo, useRef, useState } from "react";

import { GLYPH } from "@/components/horoscope";
import { RASHIS } from "@/components/sky-instrument";
import { signSlug, useMyChart } from "@/lib/me";

interface Entry {
  title: string;
  hint: string;
  href: string;
  /** Extra words it is found by. */
  words?: string;
  glyph?: string;
}

const SANSKRIT = ["Mesha", "Vrishabha", "Mithuna", "Karka", "Simha", "Kanya", "Tula", "Vrischika", "Dhanu", "Makara", "Kumbha", "Meena"];

const PAGES: Entry[] = [
  { title: "Free Janma Kundali", hint: "Your birth chart, signs and dasha", href: "/preview", words: "kundli birth chart janam kundali lagna nakshatra moon sign" },
  { title: "Today's rashiphal", hint: "Vedic, by Moon sign", href: "/rashiphal", words: "horoscope daily today" },
  { title: "Western horoscope", hint: "By Sun sign", href: "/horoscope", words: "zodiac daily sun sign" },
  { title: "Panchang and Rahu Kaal", hint: "Tithi, nakshatra, sunrise, muhurta", href: "/panchang", words: "rahu kaal muhurat sunrise sunset tithi yamaganda gulika abhijit" },
  { title: "Kundali Milan", hint: "Guna matching for marriage", href: "/milan", words: "match matching marriage guna koota compatibility" },
  { title: "Muhurat", hint: "Choghadiya, Hora, Abhijit, Brahma muhurta", href: "/muhurat", words: "muhurat muhurta choghadiya chogadiya hora auspicious time shubh labh amrit" },
  { title: "Festivals", hint: "This year's dates for your city", href: "/festivals", words: "festival diwali holi rakhi raksha bandhan janmashtami navratri dussehra ganesh chaturthi shivaratri karwa chauth calendar" },
  { title: "Manglik check", hint: "Mangal dosha in your chart", href: "/manglik", words: "manglik mangal dosha kuja mars marriage" },
  { title: "Your dasha periods", hint: "Mahadasha and antardasha", href: "/insights/dasha", words: "dasha mahadasha antardasha vimshottari period" },
  { title: "Yogas and doshas", hint: "In your chart", href: "/insights/yogas", words: "yoga raja dhana dosha kaal sarp" },
  { title: "Your transits", hint: "Gochara today, Sade Sati", href: "/insights/transits", words: "transit gochar gochara saturn jupiter sade sati" },
  { title: "Divisional charts", hint: "D1 to D60, Navamsa", href: "/insights/divisional-charts", words: "varga navamsa d9 d10 dasamsa divisional" },
  { title: "Detailed Horoscope report", hint: "About 110 pages", href: "/order?product=janma-kundli", words: "report pdf buy order" },
  { title: "Brihat Kundali report", hint: "Over 200 pages", href: "/order?product=brihat-kundli", words: "report pdf buy order varshaphal" },
  { title: "Compare the reports", hint: "What each one contains", href: "/#reports", words: "price pricing" },
  { title: "Delete my data", hint: "Erase an order and its report", href: "/delete-my-data", words: "privacy erase remove" },
  { title: "Privacy policy", hint: "How your details are handled", href: "/privacy" },
  { title: "Contact", hint: "Write to us", href: "/contact", words: "help support email" },
];

const SIGNS: Entry[] = RASHIS.flatMap(([deva, english], i) => {
  const slug = signSlug(english);
  return [
    { title: `${SANSKRIT[i]} rashiphal`, hint: `${english} Moon sign, today`, href: `/rashiphal/${slug}`, words: `${english} ${deva} vedic`, glyph: GLYPH[slug] },
    { title: `${english} horoscope`, hint: "Western Sun sign, today", href: `/horoscope/${slug}`, words: "western", glyph: GLYPH[slug] },
  ];
});

function score(entry: Entry, query: string): number {
  const q = query.trim().toLowerCase();
  if (!q) return 1;
  const title = entry.title.toLowerCase();
  const all = `${title} ${entry.hint} ${entry.words ?? ""}`.toLowerCase();
  if (title.startsWith(q)) return 3;
  if (title.split(/\s+/).some((w) => w.startsWith(q))) return 2;
  return q.split(/\s+/).every((w) => all.includes(w)) ? 1 : 0;
}

/**
 * Find anything on the site: a page, a sign's day, a tool. Opens with the search button, "/"
 * or Ctrl/Cmd+K; arrow keys and Enter to go.
 */
export function QuickFind() {
  const router = useRouter();
  const me = useMyChart();
  const [open, setOpen] = useState(false);
  const [query, setQuery] = useState("");
  const [active, setActive] = useState(0);
  const input = useRef<HTMLInputElement>(null);
  const dialog = useRef<HTMLDialogElement>(null);
  const listId = useId();

  const entries = useMemo(() => {
    const mine: Entry[] = me
      ? [{ title: `Today for your ${me.moonSign} Moon`, hint: "Your rashiphal", href: `/rashiphal/${signSlug(me.moonSign)}`, words: "my me mine", glyph: GLYPH[signSlug(me.moonSign)] }]
      : [];
    return [...mine, ...PAGES, ...SIGNS]
      .map((e, i) => ({ e, s: score(e, query), i }))
      .filter((x) => x.s > 0)
      .sort((a, b) => b.s - a.s || a.i - b.i)
      .slice(0, query ? 8 : 9)
      .map((x) => x.e);
  }, [query, me]);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      const typing = e.target instanceof HTMLElement && (e.target.isContentEditable || ["INPUT", "TEXTAREA", "SELECT"].includes(e.target.tagName));
      if ((e.key === "k" && (e.metaKey || e.ctrlKey)) || (e.key === "/" && !typing)) {
        e.preventDefault();
        setOpen(true);
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);

  useEffect(() => {
    const d = dialog.current;
    if (!d) return;
    if (open && !d.open) {
      d.showModal();
      input.current?.focus();
    } else if (!open && d.open) d.close();
  }, [open]);

  function go(entry: Entry | undefined) {
    if (!entry) return;
    setOpen(false);
    setQuery("");
    router.push(entry.href);
  }

  return (
    <>
      <button
        type="button"
        onClick={() => setOpen(true)}
        aria-label="Find on Rashiko"
        className="flex h-11 items-center gap-2 rounded-md border border-gold/30 px-3 text-[14px] text-ivory/70 transition hover:border-gold/70 hover:text-ivory"
      >
        <svg aria-hidden viewBox="0 0 20 20" width="16" height="16" fill="none" stroke="currentColor" strokeWidth="1.8">
          <circle cx="8.5" cy="8.5" r="5.5" />
          <path d="m13 13 4 4" />
        </svg>
        <span className="hidden xl:inline">Search</span>
        <kbd className="hidden rounded border border-gold/30 px-1.5 text-[12px] text-ivory/55 xl:inline">/</kbd>
      </button>
      <dialog
        ref={dialog}
        aria-label="Find on Rashiko"
        onClose={() => setOpen(false)}
        onClick={(e) => e.target === dialog.current && setOpen(false)}
        className="quick-find m-auto mt-[12vh] w-[min(36rem,calc(100vw-2rem))] rounded-2xl border border-gold/40 bg-surface/95 p-0 text-ivory shadow-[0_40px_120px_-20px_rgb(0_0_0/0.8)] backdrop:bg-surface/60 backdrop:backdrop-blur-sm"
      >
        <div className="flex items-center gap-3 border-b border-gold/20 px-4">
          <svg aria-hidden viewBox="0 0 20 20" width="18" height="18" fill="none" stroke="#ee9237" strokeWidth="1.8">
            <circle cx="8.5" cy="8.5" r="5.5" />
            <path d="m13 13 4 4" />
          </svg>
          <input
            ref={input}
            value={query}
            onChange={(e) => { setQuery(e.target.value); setActive(0); }}
            onKeyDown={(e) => {
              if (e.key === "ArrowDown") { e.preventDefault(); setActive((a) => Math.min(a + 1, entries.length - 1)); }
              else if (e.key === "ArrowUp") { e.preventDefault(); setActive((a) => Math.max(a - 1, 0)); }
              else if (e.key === "Enter") { e.preventDefault(); go(entries[active]); }
            }}
            role="combobox"
            aria-expanded="true"
            aria-controls={listId}
            aria-activedescendant={entries[active] ? `${listId}-${active}` : undefined}
            aria-label="Find a page, a sign or a tool"
            placeholder="Find a sign, panchang, milan, a report"
            className="h-14 w-full bg-transparent text-[17px] text-ivory placeholder:text-ivory/40 focus:outline-none"
          />
          <kbd className="rounded border border-gold/30 px-1.5 text-[12px] text-ivory/50">Esc</kbd>
        </div>
        <ul id={listId} role="listbox" className="max-h-[60vh] overflow-y-auto p-2">
          {entries.length === 0 && <li className="px-3 py-6 text-center text-ivory/55">Nothing found. Try a sign, &ldquo;panchang&rdquo; or &ldquo;milan&rdquo;.</li>}
          {entries.map((e, i) => (
            <li
              key={e.href}
              id={`${listId}-${i}`}
              role="option"
              aria-selected={i === active}
              onMouseMove={() => setActive(i)}
              onClick={() => go(e)}
              className={`flex cursor-pointer items-center gap-3 rounded-xl px-3 py-2.5 ${i === active ? "bg-gold/15" : ""}`}
            >
              <span aria-hidden className="zodiac-glyph flex h-9 w-9 shrink-0 items-center justify-center rounded-full border border-gold/30 text-gold">
                {e.glyph ? e.glyph + "︎" : "✦"}
              </span>
              <span className="min-w-0">
                <span className="block font-semibold">{e.title}</span>
                <span className="block truncate text-[14px] text-ivory/55">{e.hint}</span>
              </span>
            </li>
          ))}
        </ul>
      </dialog>
    </>
  );
}
