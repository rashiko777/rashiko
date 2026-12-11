"use client";

import { useRef, useState, type KeyboardEvent, type ReactNode } from "react";

type Tab = { id: string; label: string; panel: ReactNode };

/** Tabs over server-rendered panels (WAI-ARIA tabs: arrow keys move between them). The first tab
 * is selected by default. */
export function HoroscopeTabs({ tabs }: { tabs: Tab[] }) {
  const [active, setActive] = useState(0);
  const buttons = useRef<(HTMLButtonElement | null)[]>([]);

  function onKey(event: KeyboardEvent<HTMLDivElement>) {
    const step = event.key === "ArrowRight" ? 1 : event.key === "ArrowLeft" ? -1 : 0;
    if (!step) return;
    event.preventDefault();
    const next = (active + step + tabs.length) % tabs.length;
    setActive(next);
    buttons.current[next]?.focus();
  }

  return (
    <div>
      <div role="tablist" aria-label="Horoscope system" onKeyDown={onKey}
        className="inline-flex rounded-lg border border-gold-soft bg-surface/70 p-1">
        {tabs.map((tab, i) => (
          <button
            key={tab.id}
            ref={(el) => { buttons.current[i] = el; }}
            id={`tab-${tab.id}`}
            type="button"
            role="tab"
            aria-selected={i === active}
            aria-controls={`panel-${tab.id}`}
            tabIndex={i === active ? 0 : -1}
            onClick={() => setActive(i)}
            className={`rounded-md px-4 py-2 text-sm font-semibold sm:px-5 sm:text-base ${i === active ? "bg-surface text-ivory" : "text-ink hover:bg-paper-deep"}`}
          >
            {tab.label}
          </button>
        ))}
      </div>
      {tabs.map((tab, i) => (
        <div key={tab.id} id={`panel-${tab.id}`} role="tabpanel" aria-labelledby={`tab-${tab.id}`}
          hidden={i !== active} className="mt-6">
          {tab.panel}
        </div>
      ))}
    </div>
  );
}
