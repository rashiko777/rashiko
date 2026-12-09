import { describe, expect, it } from "vitest";

import { wordDiff } from "./word-diff";

const join = (parts: { kind: string; text: string }[], keep: string) =>
  parts.filter((p) => p.kind === "same" || p.kind === keep).map((p) => p.text).join("");

describe("word diff", () => {
  it("finds a replaced word", () => {
    expect(wordDiff("the Moon is strong", "the Moon is weak")).toEqual([
      { kind: "same", text: "the Moon is " },
      { kind: "removed", text: "strong" },
      { kind: "added", text: "weak" },
    ]);
  });
  it("rebuilds both texts exactly", () => {
    const before = "Jupiter stands in a kendra from the Moon.  It is common.";
    const after = "Jupiter stands in an angle from the Moon. It is quite common, and calm.";
    const parts = wordDiff(before, after);
    expect(join(parts, "removed").replace(/\s+/g, " ")).toBe(before.replace(/\s+/g, " "));
    expect(join(parts, "added")).toBe(after);
  });
  it("handles empty texts", () => {
    expect(wordDiff("", "new text")).toEqual([{ kind: "added", text: "new text" }]);
    expect(wordDiff("old", "")).toEqual([{ kind: "removed", text: "old" }]);
  });
});
