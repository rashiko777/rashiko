/**
 * Line icons, the logo mark and the hero's celestial artwork. All inline SVG (no image files):
 * sharp at every size and nothing extra to download.
 */
import type { ReactNode, SVGProps } from "react";

type IconProps = SVGProps<SVGSVGElement> & { size?: number };

function Icon({ size = 28, children, ...rest }: IconProps & { children: ReactNode }) {
  return (
    <svg
      viewBox="0 0 32 32"
      width={size}
      height={size}
      fill="none"
      stroke="currentColor"
      strokeWidth={1.5}
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
      {...rest}
    >
      {children}
    </svg>
  );
}

/** A lotus: the Rashiko mark. */
export function LotusMark(props: IconProps) {
  return (
    <Icon {...props}>
      <path d="M16 6c-3 3.5-3.6 8-1.6 12.5L16 22l1.6-3.5C19.6 14 19 9.5 16 6Z" />
      <path d="M16 22c-2.6-1.8-4.4-4.8-4.6-8.6-2.5 1-4.4 3.4-4.8 6.4 2.4.9 5.6 2 9.4 2.2Z" />
      <path d="M16 22c2.6-1.8 4.4-4.8 4.6-8.6 2.5 1 4.4 3.4 4.8 6.4-2.4.9-5.6 2-9.4 2.2Z" />
      <path d="M16 22c-4 .2-8-.7-11-2.6.6 3.3 3.6 5.6 7.4 5.6H19.6c3.8 0 6.8-2.3 7.4-5.6-3 1.9-7 2.8-11 2.6Z" />
    </Icon>
  );
}

export function ChartIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <rect x="5" y="5" width="22" height="22" rx="1" />
      <path d="M5 5l22 22M27 5L5 27M16 5l11 11-11 11L5 16Z" />
    </Icon>
  );
}

export function LayersIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <path d="M16 5 4 11l12 6 12-6Z" />
      <path d="m4 16 12 6 12-6" />
      <path d="m4 21 12 6 12-6" />
    </Icon>
  );
}

export function DashaIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <circle cx="16" cy="16" r="11" />
      <circle cx="16" cy="16" r="5" />
      <path d="M16 5v6M27 16h-6" />
      <circle cx="16" cy="5" r="1.2" fill="currentColor" />
    </Icon>
  );
}

export function MatchIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <circle cx="12" cy="16" r="7" />
      <circle cx="20" cy="16" r="7" />
      <path d="M16 11.5c1.4 1.2 2.2 2.8 2.2 4.5s-.8 3.3-2.2 4.5" />
    </Icon>
  );
}

export function CareerIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <path d="M5 27h22" />
      <path d="M8 27v-6M13 27v-9M18 27v-12M23 27V9" />
      <path d="m7 15 6-5 4 3 8-7M21 6h4v4" />
    </Icon>
  );
}

export function SparkIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <path d="M16 4c.8 5.6 3.4 8.2 9 9-5.6.8-8.2 3.4-9 9-.8-5.6-3.4-8.2-9-9 5.6-.8 8.2-3.4 9-9Z" />
      <path d="M25 21c.3 2 1.2 2.9 3 3-1.8.3-2.7 1.2-3 3-.3-1.8-1.2-2.7-3-3 1.8-.1 2.7-1 3-3Z" />
    </Icon>
  );
}

export function TargetIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <circle cx="16" cy="16" r="11" />
      <circle cx="16" cy="16" r="6" />
      <circle cx="16" cy="16" r="1.5" fill="currentColor" />
      <path d="M16 2v5M16 25v5M2 16h5M25 16h5" />
    </Icon>
  );
}

export function ShieldIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <path d="M16 4 6 8v7c0 6.2 4.2 11 10 13 5.8-2 10-6.8 10-13V8Z" />
      <path d="m11.5 16 3.2 3.2 6-6.4" />
    </Icon>
  );
}

export function BookIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <path d="M16 9c-3-2.4-7-3-11-2v17c4-1 8-.4 11 2 3-2.4 7-3 11-2V7c-4-1-8-.4-11 2Z" />
      <path d="M16 9v17" />
    </Icon>
  );
}

export function PlayIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <circle cx="16" cy="16" r="12" />
      <path d="m13.5 11 7 5-7 5Z" fill="currentColor" />
    </Icon>
  );
}

export function ArrowRight(props: IconProps) {
  return (
    <Icon {...props}>
      <path d="M6 16h20M19 9l7 7-7 7" />
    </Icon>
  );
}

const SIGNS = ["♈", "♉", "♊", "♋", "♌", "♍", "♎", "♏", "♐", "♑", "♒", "♓"];

/** The zodiac wheel around the hero chart: twelve signs, degree ticks, two gold rings. */
export function ZodiacRing({ className }: { className?: string }) {
  const c = 250;
  return (
    <svg viewBox="0 0 500 500" className={`zodiac-ring ${className ?? ""}`} aria-hidden="true">
      <circle cx={c} cy={c} r={244} fill="none" stroke="#d4af37" strokeOpacity={0.55} strokeWidth={1.4} />
      <circle cx={c} cy={c} r={198} fill="none" stroke="#d4af37" strokeOpacity={0.4} strokeWidth={1} />
      {Array.from({ length: 72 }, (_, i) => {
        const a = (i * 5 * Math.PI) / 180;
        const long = i % 6 === 3; // sign boundaries, between the glyphs
        const r1 = 244, r2 = long ? 198 : 236;
        return (
          <line
            key={i}
            x1={c + r1 * Math.sin(a)} y1={c - r1 * Math.cos(a)}
            x2={c + r2 * Math.sin(a)} y2={c - r2 * Math.cos(a)}
            stroke="#d4af37" strokeOpacity={long ? 0.45 : 0.3} strokeWidth={1}
          />
        );
      })}
      {SIGNS.map((sign, i) => {
        const a = (i * 30 * Math.PI) / 180; // never at 45°, where the chart's corners are
        return (
          <text
            key={sign}
            x={c + 220 * Math.sin(a)} y={c - 220 * Math.cos(a)}
            textAnchor="middle" dominantBaseline="central"
            fontSize={24} fill="#e6c766"
          >
            {sign + "︎"}
          </text>
        );
      })}
    </svg>
  );
}

/** Hills and a temple on the horizon at the foot of the hero, with a lamp's glow. */
export function Horizon({ className }: { className?: string }) {
  return (
    <svg viewBox="0 0 1440 160" preserveAspectRatio="xMidYMax slice" className={className} aria-hidden="true">
      <defs>
        <radialGradient id="lamp" cx="0.5" cy="0.5" r="0.5">
          <stop offset="0" stopColor="#ffd77a" stopOpacity="0.9" />
          <stop offset="1" stopColor="#ffd77a" stopOpacity="0" />
        </radialGradient>
      </defs>
      <path d="M0 120 C180 90 320 105 480 96 S820 70 980 88 C1100 98 1170 82 1240 80 S1360 86 1440 90 V160 H0Z" fill="#172453" opacity="0.9" />
      {/* a Nagara temple on the right-hand hill: mandapa, curved shikhara, amalaka and flag */}
      <g fill="#0d1630">
        <path d="M1186 84 h112 v-6 h-112Z" />
        <path d="M1194 78 v-12 h30 v12Z" />
        <path d="M1192 66 c4 -10 12 -15 17 -15 s13 5 17 15Z" />
        <path d="M1232 78 v-22 c0 -18 6 -34 14 -46 c8 12 14 28 14 46 v22Z" />
        <ellipse cx="1246" cy="9" rx="7" ry="3" />
        <path d="M1244 7 v-6 h4 v6Z" />
        <path d="M1247 1 v-9 l9 4 -9 4" />
        <path d="M1264 78 v-10 h24 v10Z" />
        <path d="M1262 68 c3 -7 9 -11 14 -11 s11 4 14 11Z" />
      </g>
      <path d="M0 136 C240 116 420 128 640 122 S1080 104 1440 116 V160 H0Z" fill="#0d1630" />
      <circle cx="1120" cy="118" r="26" fill="url(#lamp)" />
      <path d="M1112 122 q8 6 16 0 l-3 5 h-10Z" fill="#c99a2e" />
      <path d="M1120 109 q3 5 0 10 q-3 -5 0 -10Z" fill="#ffe7a6" />
    </svg>
  );
}
