/** The simple "Add a reading" form: its text boxes become one reading in the usual shape. */

export interface QuickParts {
  opening: string;
  work: string;
  relationships: string;
  wellbeing: string;
  wellbeingLabel: "Health and energy" | "Mind and mood";
}

export const TONES = [
  { value: "positive", label: "Favourable" },
  { value: "mixed", label: "Mixed" },
  { value: "negative", label: "Challenging" },
] as const;

const tidy = (text: string): string => text.trim().replace(/\s*\n\s*/g, " ");

/** The opening, then each filled box as "Label: text", separated by blank lines. */
export function composeReading(parts: QuickParts): string {
  const labelled: [string, string][] = [
    ["Work and money", parts.work],
    ["Relationships", parts.relationships],
    [parts.wellbeingLabel, parts.wellbeing],
  ];
  return [tidy(parts.opening), ...labelled.filter(([, body]) => tidy(body)).map(([label, body]) => `${label}: ${tidy(body)}`)]
    .filter(Boolean)
    .join("\n\n");
}
