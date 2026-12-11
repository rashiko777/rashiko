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

/** Hills and a temple on the horizon at the foot of the hero, with a lamp's glow. */
export function Horizon({ className }: { className?: string }) {
  // The edge of the Earth seen from orbit, lit by a thin line of saffron-to-kumkum light.
  return (
    <svg viewBox="0 0 1440 160" preserveAspectRatio="xMidYMax slice" className={className} aria-hidden="true">
      <defs>
        <linearGradient id="limb" x1="0" x2="1" y1="0" y2="0">
          <stop offset="0" stopColor="#e8356d" stopOpacity="0" />
          <stop offset="0.3" stopColor="#e8356d" />
          <stop offset="0.6" stopColor="#ff9a3c" />
          <stop offset="0.8" stopColor="#ffd2a6" />
          <stop offset="1" stopColor="#ff9a3c" stopOpacity="0" />
        </linearGradient>
        <linearGradient id="limb-air" x1="0" x2="0" y1="0" y2="1">
          <stop offset="0" stopColor="#ff9a3c" stopOpacity="0" />
          <stop offset="1" stopColor="#e8356d" stopOpacity="0.22" />
        </linearGradient>
        <filter id="limb-blur" x="-10%" y="-200%" width="120%" height="500%">
          <feGaussianBlur stdDeviation="7" />
        </filter>
      </defs>
      <path d="M-200 160 Q720 40 1640 160Z" fill="url(#limb-air)" />
      <path d="M-200 168 Q720 72 1640 168Z" fill="#0c0b0d" />
      <path d="M-200 168 Q720 72 1640 168" fill="none" stroke="url(#limb)" strokeWidth="6" filter="url(#limb-blur)" />
      <path d="M-200 168 Q720 72 1640 168" fill="none" stroke="url(#limb)" strokeWidth="1.4" />
    </svg>
  );
}
