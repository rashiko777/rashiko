"use client";

import { useEffect, useId, useState } from "react";

import { api, type Place } from "@/lib/api/client";

interface Props {
  id?: string;
  value: Place | null;
  onChange: (place: Place | null) => void;
  invalid?: boolean;
  describedBy?: string;
  /** The box's classes, where it is not the usual form field. */
  className?: string;
}

/** Birth-place search: type a few letters, pick the town from the list (arrow keys work). */
export function PlaceSearch({ id = "place", value, onChange, invalid, describedBy, className = "field" }: Props) {
  const listId = useId();
  const [query, setQuery] = useState(value?.label ?? "");
  const [results, setResults] = useState<Place[]>([]);
  const [open, setOpen] = useState(false);
  const [active, setActive] = useState(-1);
  const [failed, setFailed] = useState(false);
  // A place set from outside (a chart handed over from the home page, remembered details) shows
  // in the box too, not only in the chart.
  const [shownId, setShownId] = useState(value?.geonames_id);
  if (value?.geonames_id !== shownId) {
    setShownId(value?.geonames_id);
    if (value) setQuery(value.label);
  }

  useEffect(() => {
    const q = query.trim();
    if (q.length < 2 || q === value?.label) {
      return;
    }
    const controller = new AbortController();
    const timer = setTimeout(async () => {
      const { data, error } = await api.GET("/api/places", {
        params: { query: { q, limit: 8 } },
        signal: controller.signal,
      });
      if (controller.signal.aborted) return;
      setFailed(Boolean(error));
      setResults(data ?? []);
      setActive(-1);
      setOpen(true);
    }, 250);
    return () => {
      controller.abort();
      clearTimeout(timer);
    };
  }, [query, value?.label]);

  function choose(place: Place) {
    onChange(place);
    setQuery(place.label);
    setOpen(false);
  }

  function onKeyDown(event: React.KeyboardEvent<HTMLInputElement>) {
    if (!open || results.length === 0) return;
    if (event.key === "ArrowDown") {
      event.preventDefault();
      setActive((i) => (i + 1) % results.length);
    } else if (event.key === "ArrowUp") {
      event.preventDefault();
      setActive((i) => (i <= 0 ? results.length - 1 : i - 1));
    } else if (event.key === "Enter" && active >= 0) {
      event.preventDefault();
      choose(results[active]);
    } else if (event.key === "Escape") {
      setOpen(false);
    }
  }

  const showList = open && query.trim().length >= 2;
  return (
    <div className="relative">
      <input
        id={id}
        type="text"
        role="combobox"
        aria-expanded={showList}
        aria-controls={listId}
        aria-autocomplete="list"
        aria-activedescendant={active >= 0 ? `${listId}-${active}` : undefined}
        aria-invalid={invalid || undefined}
        aria-describedby={describedBy}
        autoComplete="off"
        placeholder="Start typing the town or city"
        value={query}
        onChange={(event) => {
          setQuery(event.target.value);
          if (value) onChange(null);
        }}
        onKeyDown={onKeyDown}
        onBlur={() => setTimeout(() => setOpen(false), 150)}
        className={className}
      />
      {showList && (
        <ul
          id={listId}
          role="listbox"
          className="absolute z-10 mt-1 max-h-72 w-full overflow-auto rounded-[10px] border border-rule bg-paper text-base font-normal text-ink shadow-lg"
        >
          {failed && <li className="px-4 py-3 text-slate">Place search is unavailable. Please try again.</li>}
          {!failed && results.length === 0 && (
            <li className="px-4 py-3 text-slate">
              No town found. Try the nearest larger town or a different spelling.
            </li>
          )}
          {results.map((place, index) => (
            <li
              key={place.geonames_id}
              id={`${listId}-${index}`}
              role="option"
              aria-selected={index === active}
              onMouseDown={(event) => {
                event.preventDefault();
                choose(place);
              }}
              className={`cursor-pointer px-4 py-2.5 ${index === active ? "bg-paper-deep" : "hover:bg-paper-deep"}`}
            >
              {place.label}
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
