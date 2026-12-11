/**
 * The Moon as it looks tonight: a shaded sphere lit from the side the Sun is on, its phase from
 * the real angle between the Sun and the Moon (the same angle that gives the tithi).
 */
const R = 90;
const C = 100;

export function moonPhase(sun: number, moon: number) {
  const elongation = (((moon - sun) % 360) + 360) % 360;
  const lit = (1 - Math.cos((elongation * Math.PI) / 180)) / 2;
  return { elongation, lit, waxing: elongation < 180 };
}

/** The lit part of the disc: a half circle on the Sun's side, closed by the terminator ellipse. */
function litPath(elongation: number): string {
  const waxing = elongation < 180;
  const rx = Math.abs(Math.cos((elongation * Math.PI) / 180)) * R;
  const crescent = waxing ? elongation < 90 : elongation > 270;
  const round = (v: number) => Math.round(v * 100) / 100;
  // Right half when waxing (as seen from the northern hemisphere), left half when waning.
  const rim = `M${C} ${C - R} A${R} ${R} 0 0 ${waxing ? 1 : 0} ${C} ${C + R}`;
  const sweep = waxing ? (crescent ? 0 : 1) : crescent ? 1 : 0;
  return `${rim} A${round(rx)} ${R} 0 0 ${sweep} ${C} ${C - R}Z`;
}

function ordinal(n: number): string {
  const tail = n % 100 >= 11 && n % 100 <= 13 ? "th" : ({ 1: "st", 2: "nd", 3: "rd" } as Record<number, string>)[n % 10] ?? "th";
  return `${n}${tail}`;
}

export function MoonGlobe({ sun, moon, tithi, size = 180 }: { sun: number; moon: number; tithi: string; size?: number }) {
  const { elongation, lit, waxing } = moonPhase(sun, moon);
  const percent = Math.round(lit * 100);
  return (
    <figure className="moon-globe flex flex-col items-center gap-3">
      <svg viewBox="0 0 200 200" width={size} height={size} role="img" aria-label={`Tonight's Moon: ${tithi}, ${percent}% lit, ${waxing ? "waxing" : "waning"}`}>
        <defs>
          <radialGradient id="moon-dark" cx="50%" cy="45%" r="60%">
            <stop offset="0%" stopColor="#25242a" />
            <stop offset="100%" stopColor="#0f0f11" />
          </radialGradient>
          <radialGradient id="moon-glow" cx="50%" cy="50%" r="50%">
            <stop offset="60%" stopColor="#ee9237" stopOpacity={0.18 * lit + 0.04} />
            <stop offset="100%" stopColor="#ee9237" stopOpacity="0" />
          </radialGradient>
          <clipPath id="moon-disc">
            <circle cx={C} cy={C} r={R} />
          </clipPath>
          <clipPath id="moon-lit-part">
            <path d={litPath(elongation)} />
          </clipPath>
        </defs>
        <circle cx={C} cy={C} r={R + 10} fill="url(#moon-glow)" />
        <circle cx={C} cy={C} r={R} fill="url(#moon-dark)" />
        <g clipPath="url(#moon-disc)">
          {/* the real near side (from NASA data, see the credits), faintly where it is dark ... */}
          <image href="/textures/moon-disc.jpg" x={C - R} y={C - R} width={2 * R} height={2 * R} opacity="0.13" />
          {/* ... and in full where the Sun lights it */}
          <image href="/textures/moon-disc.jpg" x={C - R} y={C - R} width={2 * R} height={2 * R} clipPath="url(#moon-lit-part)" />
          <path d={litPath(elongation)} fill="#fff1dc" opacity="0.28" />
          {/* the curve of the sphere */}
          <circle cx={C} cy={C} r={R} fill="none" stroke="#000" strokeOpacity="0.3" strokeWidth="18" />
        </g>
        <circle cx={C} cy={C} r={R} fill="none" stroke="#ee9237" strokeOpacity="0.35" strokeWidth="1" />
      </svg>
      <figcaption className="text-center">
        <span className="block font-display text-[1.35rem] leading-tight font-bold">{tithi}</span>
        <span className="text-[14px] text-slate">
          {percent}% lit, {waxing ? "waxing (Shukla paksha)" : "waning (Krishna paksha)"}
        </span>
        <span className="mt-1 block max-w-[17rem] text-[13px] leading-snug text-slate">
          The Moon is {Math.round(elongation)}° past the Sun. Every 12° is one tithi, so this is the{" "}
          {ordinal(Math.floor(elongation / 12) + 1)} of the month&rsquo;s 30.
        </span>
      </figcaption>
    </figure>
  );
}
