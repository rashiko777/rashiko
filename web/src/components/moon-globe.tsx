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

export function MoonGlobe({ sun, moon, tithi, size = 180 }: { sun: number; moon: number; tithi: string; size?: number }) {
  const { elongation, lit, waxing } = moonPhase(sun, moon);
  const percent = Math.round(lit * 100);
  return (
    <figure className="moon-globe flex flex-col items-center gap-3">
      <svg viewBox="0 0 200 200" width={size} height={size} role="img" aria-label={`Tonight's Moon: ${tithi}, ${percent}% lit, ${waxing ? "waxing" : "waning"}`}>
        <defs>
          <radialGradient id="moon-lit" cx={waxing ? "62%" : "38%"} cy="38%" r="70%">
            <stop offset="0%" stopColor="#f5ede1" />
            <stop offset="55%" stopColor="#f6cca2" />
            <stop offset="100%" stopColor="#cfa379" />
          </radialGradient>
          <radialGradient id="moon-dark" cx="50%" cy="45%" r="60%">
            <stop offset="0%" stopColor="#271c36" />
            <stop offset="100%" stopColor="#100a17" />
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
          <path d={litPath(elongation)} fill="url(#moon-lit)" />
          {/* maria: the dark "seas", seen only where the Moon is lit */}
          <g clipPath="url(#moon-lit-part)">
            {[[78, 70, 18], [112, 62, 12], [96, 104, 22], [128, 118, 10], [70, 128, 9], [118, 146, 7]].map(([x, y, r]) => (
              <circle key={`${x}-${y}`} cx={x} cy={y} r={r} fill="#6f6650" opacity="0.2" />
            ))}
          </g>
          {/* earthshine: the dark side faintly visible */}
          <circle cx={C} cy={C} r={R} fill="#f4cca4" opacity="0.04" />
          {/* the curve of the sphere */}
          <circle cx={C} cy={C} r={R} fill="none" stroke="#000" strokeOpacity="0.25" strokeWidth="16" />
        </g>
        <circle cx={C} cy={C} r={R} fill="none" stroke="#ee9237" strokeOpacity="0.35" strokeWidth="1" />
      </svg>
      <figcaption className="text-center">
        <span className="block font-display text-[1.35rem] leading-tight font-bold">{tithi}</span>
        <span className="text-[14px] text-slate">
          {percent}% lit, {waxing ? "waxing (Shukla paksha)" : "waning (Krishna paksha)"}
        </span>
      </figcaption>
    </figure>
  );
}
