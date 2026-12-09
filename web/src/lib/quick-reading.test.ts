import { describe, expect, it } from "vitest";

import { composeReading } from "./quick-reading";

describe("composeReading", () => {
  it("puts the opening first and labels each filled box", () => {
    expect(
      composeReading({
        opening: " Jupiter exalted brings\nbroad optimism. ",
        work: "Teaching suits you.",
        relationships: "",
        wellbeing: "Calm mind.",
        wellbeingLabel: "Mind and mood",
      }),
    ).toBe("Jupiter exalted brings broad optimism.\n\nWork and money: Teaching suits you.\n\nMind and mood: Calm mind.");
  });

  it("is just the opening when nothing else is written", () => {
    expect(composeReading({ opening: "Only this.", work: " ", relationships: "", wellbeing: "", wellbeingLabel: "Health and energy" })).toBe("Only this.");
  });
});
