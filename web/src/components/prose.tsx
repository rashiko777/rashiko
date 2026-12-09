/** Long-form text pages (legal, credits): one readable column. */
export function Prose({ title, updated, children }: { title: string; updated?: string; children: React.ReactNode }) {
  return (
    <article className="mx-auto w-full max-w-6xl px-6 pt-8 pb-10">
      <h1 className="font-display text-4xl font-extrabold tracking-tight">{title}</h1>
      {updated && <p className="mt-3 text-sm text-slate">Last updated {updated}</p>}
      <div className="prose-rashiko mt-8 max-w-[68ch] space-y-5 text-[17px] leading-relaxed">{children}</div>
    </article>
  );
}
