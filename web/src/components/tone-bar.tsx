export const TONE_COLOUR: Record<string, string> = { favourable: "#5fc985", mixed: "#ee9237", careful: "#f0507a" };
const TONE_WORD: Record<string, string> = { favourable: "Favourable", mixed: "Mixed", careful: "Go gently" };

/** One area's tone as a bar from the middle: left for "go gently", right for "favourable". */
export function ToneBar({ score, tone, label, dark = false, compact = false }: { score: number; tone: string; label: string; dark?: boolean; compact?: boolean }) {
  const width = Math.max(Math.abs(score) * 50, 2);
  return (
    <div className={`grid items-center gap-3 text-[13px] ${compact ? "grid-cols-[6.5rem_1fr] text-left" : "grid-cols-[5.5rem_1fr] sm:grid-cols-[7rem_1fr_5.5rem]"}`}>
      <span className={dark ? "text-ivory/75" : "text-slate"}>{label}</span>
      <span aria-hidden className={`relative h-2 rounded-full ${dark ? "bg-surface/10" : "bg-rule"}`}>
        <span className={`absolute inset-y-[-3px] left-1/2 w-px ${dark ? "bg-paper/40" : "bg-slate/40"}`} />
        <span
          className="tone-bar absolute inset-y-0 rounded-full"
          style={{
            background: TONE_COLOUR[tone],
            width: `${width}%`,
            ...(score >= 0 ? { left: "50%", transformOrigin: "left" } : { right: "50%", transformOrigin: "right" }),
          }}
        />
      </span>
      {!compact && <span className={`hidden font-semibold sm:block ${dark ? "text-ivory" : "text-ink"}`}>{TONE_WORD[tone]}</span>}
      <span className="sr-only">{TONE_WORD[tone]}</span>
    </div>
  );
}
