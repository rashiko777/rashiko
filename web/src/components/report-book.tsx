import Image from "next/image";

/** Real pages from a sample Janma Kundli (a fictional person), fanned out like a book. */
const PAGES = [
  { src: "/samples/janma-1.png", alt: "Page 1: birth details, panchanga and the Manglik check", caption: "Birth details and panchanga" },
  { src: "/samples/janma-5.png", alt: "Page 5: divisional charts D5, D6 and D7 with their placement tables", caption: "Eighteen divisional charts" },
  { src: "/samples/janma-11.png", alt: "Page 11: the Vimshottari dasha table, with the running period highlighted", caption: "Your periods, to the day" },
  { src: "/samples/janma-22.png", alt: "Page 22: a reading of the Sun in the 5th house", caption: "Readings in plain words" },
] as const;

export function ReportBook() {
  return (
    <figure className="mx-auto max-w-6xl overflow-x-clip">
      <div className="book relative mx-auto flex h-[260px] items-end justify-center sm:h-[420px] lg:h-[480px]">
        {PAGES.map((p, i) => (
          <div key={p.src} className="book-page group absolute bottom-0 w-[44%] max-w-[330px] sm:w-[34%]" style={{ "--i": i - 1.5, "--abs": Math.abs(i - 1.5) } as React.CSSProperties}>
            <Image
              src={p.src}
              alt={p.alt}
              width={909}
              height={1286}
              sizes="(min-width: 640px) 330px, 44vw"
              className="block h-auto w-full rounded-[3px] bg-surface shadow-[0_24px_50px_-18px_rgb(16_26_48/0.45),0_0_0_1px_rgb(16_26_48/0.06)]"
            />
          </div>
        ))}
      </div>
      <figcaption className="mx-auto mt-10 grid max-w-4xl grid-cols-2 gap-x-6 gap-y-3 text-center text-[15px] text-slate sm:grid-cols-4">
        {PAGES.map((p) => (
          <span key={p.caption}>{p.caption}</span>
        ))}
      </figcaption>
      <p className="mt-3 text-center text-[13px] text-slate/80">Pages from a sample Janma Kundli, made for a fictional person.</p>
    </figure>
  );
}
