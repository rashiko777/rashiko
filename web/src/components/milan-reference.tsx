import reference from "@/lib/reference.json";

/** The eight kootas with their points and what each looks at (the same words as the tool). */
export function KootaTable() {
  return (
    <div className="overflow-x-auto rounded-xl border border-border bg-card">
      <table className="w-full min-w-[30rem] text-left text-[14px]">
        <thead className="border-b border-border text-[13px] text-slate">
          <tr>
            <th scope="col" className="px-3 py-2.5 font-medium">Koota</th>
            <th scope="col" className="px-3 py-2.5 font-medium">Points</th>
            <th scope="col" className="px-3 py-2.5 font-medium">What it looks at</th>
          </tr>
        </thead>
        <tbody>
          {reference.kootas.map((k) => (
            <tr key={k.name} className="border-b border-border/60 last:border-0">
              <th scope="row" className="px-3 py-2 font-semibold whitespace-nowrap">{k.name}</th>
              <td className="px-3 py-2 tabular-nums">{k.maximum}</td>
              <td className="px-3 py-2">{k.about}</td>
            </tr>
          ))}
          <tr>
            <th scope="row" className="px-3 py-2 font-semibold">Total</th>
            <td className="px-3 py-2 font-semibold tabular-nums">{reference.kootas.reduce((n, k) => n + k.maximum, 0)}</td>
            <td />
          </tr>
        </tbody>
      </table>
    </div>
  );
}

/** How a score out of 36 is read. */
export function BandList() {
  const bands = reference.milan_bands;
  return (
    <dl className="grid gap-x-8 gap-y-3 sm:grid-cols-2">
      {bands.map((b, i) => (
        <div key={b.label} className="border-b border-border pb-3">
          <dt className="font-semibold">
            {b.from}
            {i < bands.length - 1 ? ` to ${bands[i + 1].from - 1}` : " to 36"}: {b.label}
          </dt>
          <dd className="text-slate">{b.text}</dd>
        </div>
      ))}
    </dl>
  );
}

/** The 27 nakshatras by nadi. */
export function NadiGroups() {
  const groups = ["Adi", "Madhya", "Antya"] as const;
  const dosha = { Adi: "Vata", Madhya: "Pitta", Antya: "Kapha" } as const;
  return (
    <dl className="grid gap-4 md:grid-cols-3">
      {groups.map((g) => (
        <div key={g} className="rounded-xl border border-border bg-card p-4">
          <dt className="font-display text-xl font-bold">{g} nadi <span className="font-sans text-sm font-normal text-slate">({dosha[g]})</span></dt>
          <dd className="mt-2 text-[14px] leading-relaxed">{reference.nakshatras.filter((n) => n.nadi === g).map((n) => n.name).join(", ")}</dd>
        </div>
      ))}
    </dl>
  );
}
