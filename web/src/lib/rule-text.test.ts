import { describe, expect, it } from "vitest";

import { blockSentence } from "./rule-text";

describe("rule conditions in plain words", () => {
  it("describes placements", () => {
    expect(blockSentence("planet_in_house", { planet: "Jupiter", from: "Moon", houses: [1, 4, 7, 10] }, ""))
      .toBe("Jupiter is in house 1, 4, 7 or 10, counted from the Moon");
    expect(blockSentence("point_in_sign", { point: "Lagna", signs: ["Aries"] }, "")).toBe("The Lagna is in Aries");
  });
  it("describes occupancy with ignored planets", () => {
    expect(blockSentence("house_occupants", { house: 2, from: "Moon", ignore: ["Sun", "Rahu", "Ketu"], at_least: 0, at_most: 0 }, ""))
      .toBe("house 2 counted from the Moon has no planets (not counting Sun, Rahu and Ketu)");
  });
  it("describes lord relationships", () => {
    expect(blockSentence("house_lords_related", { houses_a: [2, 11], houses_b: [1, 5, 9], from: "Lagna", relations: ["conjunct", "exchange"] }, ""))
      .toBe("a lord of house 2 or 11 and a lord of house 1, 5 or 9 (from the Lagna) are together or in exchange");
  });
  it("falls back to the block's description", () => {
    expect(blockSentence("something_new", {}, "A new kind of condition.")).toBe("A new kind of condition.");
  });
});
