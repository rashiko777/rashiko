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

/** The Rashiko mark: a lotus on water under a star. Takes the text colour. */
export function LotusMark({ size = 40, ...rest }: IconProps) {
  return (
    <svg viewBox="0 4 132 114" width={size} height={Math.round((size * 114) / 132)} fill="currentColor" aria-hidden="true" {...rest}>
      <path transform="translate(66 22) scale(1.2) translate(-66 -26)" d="M66 15Q67.5 23 78 26Q67.5 29 66 36.5Q64.5 29 55 26Q64.5 23 66 15Z"/>
      <path d="M66 37.5C52 50 48 62 48.5 72C49 84 55 90 61.8 95C56 85 53.8 78 53.8 72C54 62 58 54 66 47C74 54 78 62 78 72C78 78 76 85 69.5 95C77 90 83 84 83.5 72C84 62 80 50 66 37.5Z"/>
      <path d="M14.5 116Q64.5 98 114.5 116Q64.5 106 14.5 116Z"/>
      <path d="M4.8 83.3C12 77 28 76 47 85L62.5 98.5L58.8 99.8C40 104.5 24 100 15 91C11 87 8 84.5 4.8 83.3Z"/>
      <path transform="translate(132 0) scale(-1 1)" d="M4.8 83.3C12 77 28 76 47 85L62.5 98.5L58.8 99.8C40 104.5 24 100 15 91C11 87 8 84.5 4.8 83.3Z"/>
    </svg>
  );
}

/** A marigold garland (toran) hung across the full width, under a gold rail. */
export function Toran({ className = "" }: { className?: string }) {
  return <div aria-hidden className={`toran ${className}`} />;
}

/** The lotus mandala behind a section; place and size it with utility classes. */
export function Mandala({ className = "" }: { className?: string }) {
  return <div aria-hidden className={`mandala pointer-events-none absolute ${className}`} />;
}

/** The small saffron diamond that marks the start of a dark section. */
export function Diamond({ className = "" }: { className?: string }) {
  return <span aria-hidden className={`absolute left-1/2 size-3.5 -translate-x-1/2 rotate-45 bg-gold ${className}`} />;
}

/** A panel's four corner ornaments (the panel must be positioned). */
export function Corners() {
  return (
    <>
      {["top-2 left-2", "top-2 right-2 -scale-x-100", "bottom-2 left-2 -scale-y-100", "right-2 bottom-2 -scale-100"].map((at) => (
        <svg key={at} viewBox="0 0 30 30" width="30" height="30" aria-hidden="true" className={`pointer-events-none absolute ${at}`}>
          <path d="M3 28V3H28" fill="none" stroke="#E8B44A" strokeWidth="2" />
          <circle cx="3" cy="3" r="3.2" fill="#E8B44A" />
          <path d="M10 10l4 4-4 4-4-4z" fill="#F68B1F" />
        </svg>
      ))}
    </>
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
