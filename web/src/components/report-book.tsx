import Image from "next/image";

import { LotusMark } from "@/components/art";

/** Real pages from a sample Detailed Horoscope (a fictional person), fanned out either side of
 * its cover. */
const PAGES = [
  { src: "/samples/janma-1.png", alt: "Page 2: your chart at a glance, and what is inside", caption: "Your chart at a glance" },
  { src: "/samples/janma-5.png", alt: "Page 109: the divisional charts D4 and D5 with their placement tables", caption: "Eighteen divisional charts" },
  null, // the cover
  { src: "/samples/janma-11.png", alt: "Page 81: the Mercury mahadasha, running now, with its sub-periods", caption: "Your periods, to the day" },
  { src: "/samples/janma-22.png", alt: "Page 9: a reading of the Sun in your chart", caption: "Readings in plain words" },
] as const;

const PAGE = "block h-auto w-full rounded-[3px] shadow-[0_24px_50px_-18px_rgb(16_26_48/0.45),0_0_0_1px_rgb(16_26_48/0.06)]";

function Cover() {
  return (
    <div
      role="img"
      aria-label="The cover: Rashiko, Detailed Horoscope"
      className={`${PAGE} relative flex aspect-[909/1286] flex-col items-center overflow-hidden bg-[#14121a] px-[8%] pt-[10%] text-center text-[#f6ead8]`}
    >
      <div className="absolute inset-[4%] rounded-[2px] border border-[#e9b26a]/45" aria-hidden />
      <LotusMark className="w-[17%] text-[#f3a347]" size={64} />
      <p className="mt-[3%] font-display text-[clamp(0.7rem,1.5vw,1.05rem)] tracking-[0.2em]">RASHIKO</p>
      <p className="mt-[9%] font-display text-[clamp(1rem,2.4vw,1.8rem)] leading-[1.05] font-bold">Detailed<br />Horoscope</p>
      <p className="mt-[5%] hidden text-[clamp(0.5rem,0.9vw,0.75rem)] text-[#f6ead8]/70 sm:block">Ananya Rao<br />15 March 1990, Mumbai</p>
      <svg viewBox="0 40 200 80" preserveAspectRatio="xMidYMax slice" className="absolute inset-x-0 bottom-0 h-[20%] w-full" aria-hidden>
        <defs>
          <radialGradient id="cover-sun" cx="0.5" cy="1" r="0.75">
            <stop offset="0" stopColor="#ffd9a0" />
            <stop offset="0.35" stopColor="#f3a347" stopOpacity="0.85" />
            <stop offset="1" stopColor="#f3a347" stopOpacity="0" />
          </radialGradient>
        </defs>
        <rect x="0" y="20" width="200" height="100" fill="url(#cover-sun)" />
        <circle cx="100" cy="86" r="17" fill="#ffe2b5" />
        <path d="M0 92 L34 70 L58 84 L92 60 L122 82 L150 66 L200 90 V120 H0Z" fill="#2b2230" />
        <path d="M0 104 L44 88 L82 100 L120 86 L160 98 L200 92 V120 H0Z" fill="#1c1720" />
      </svg>
    </div>
  );
}

export function ReportBook({ captions = true }: { captions?: boolean }) {
  return (
    <figure className="mx-auto w-full max-w-4xl overflow-x-clip">
      <div className="book relative mx-auto flex h-[250px] items-end justify-center sm:h-[400px] lg:h-[430px]">
        {PAGES.map((p, i) => (
          <div
            key={p?.src ?? "cover"}
            className="book-page group absolute bottom-0 w-[38%] max-w-[300px] sm:w-[30%]"
            style={{ "--i": i - 2, "--abs": Math.abs(i - 2), zIndex: 5 - Math.abs(i - 2) } as React.CSSProperties}
          >
            {p ? (
              <Image src={p.src} alt={p.alt} width={909} height={1286} sizes="(min-width: 640px) 300px, 38vw" className={`${PAGE} bg-surface`} />
            ) : (
              <Cover />
            )}
          </div>
        ))}
      </div>
      {captions && (
        <figcaption className="mx-auto mt-8 grid max-w-3xl grid-cols-2 gap-x-6 gap-y-2 text-center text-[14px] text-slate sm:grid-cols-4">
          {PAGES.filter((p) => p !== null).map((p) => (
            <span key={p.caption}>{p.caption}</span>
          ))}
        </figcaption>
      )}
      <p className="mt-3 text-center text-[13px] text-slate/80">Pages from a sample Detailed Horoscope, made for a fictional person.</p>
    </figure>
  );
}
