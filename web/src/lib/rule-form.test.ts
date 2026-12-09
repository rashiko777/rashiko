import { describe, expect, it } from "vitest";

import { type BlockSpec, newBlock, type RuleData, ruleDifferences } from "./rule-form";

const spec: BlockSpec = {
  name: "planet_in_house",
  description: "A planet is in one of the given houses, counted from a point.",
  fields: [
    { name: "planet", label: "Planet", kind: "choice", options: ["Sun", "Moon"], minimum: null, maximum: null, min_items: 0, default: null, required: true },
    { name: "from", label: "Counted from", kind: "choice", options: ["Lagna", "Moon"], minimum: null, maximum: null, min_items: 0, default: "Lagna", required: false },
    { name: "houses", label: "Houses", kind: "multi", options: [1, 2, 3], minimum: null, maximum: null, min_items: 1, default: null, required: true },
  ],
};

const rule: RuleData = {
  id: "gajakesari", version: 1, name: "Gajakesari Yoga", kind: "yoga",
  source: { text: "BPHS", chapter: "Lunar yogas" }, school: "parashara",
  when: { block: "planet_in_house", planet: "Jupiter", from: "Moon", houses: [1, 4, 7, 10] },
  effect: { domains: ["wealth"], polarity: "positive", strength: "medium" },
  text: "gajakesari", examples: { fires_on: ["a"], not_on: ["b"] },
};

describe("rule form", () => {
  it("starts a new condition with defaults and first options", () => {
    expect(newBlock(spec)).toEqual({ block: "planet_in_house", planet: "Sun", from: "Lagna", houses: [1] });
  });
  it("lists what changed", () => {
    const changed = { ...rule, name: "Gajakesari", effect: { ...rule.effect, domains: ["wealth", "career"] } };
    expect(ruleDifferences(rule, changed)).toEqual([
      { label: "Name", before: "Gajakesari Yoga", after: "Gajakesari" },
      { label: "Life areas", before: "wealth", after: "wealth, career" },
    ]);
    expect(ruleDifferences(rule, rule)).toEqual([]);
  });
});
