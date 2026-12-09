import { describe, expect, it } from "vitest";

import { parseStatusFragment, statusUrl } from "./order-link";

const ID = "021a2f69-70a6-45e4-8ba5-731b13fbb26b";
const TOKEN = "ZrMUqB_abcdefghijklmnopqrstuvwxyz012345";

describe("order status link", () => {
  it("round-trips through the fragment", () => {
    const url = statusUrl(ID, TOKEN);
    expect(url).toBe(`/order/status#${ID}.${TOKEN}`);
    expect(parseStatusFragment(url.slice(url.indexOf("#")))).toEqual({ orderId: ID, token: TOKEN });
  });
  it("rejects anything else", () => {
    expect(parseStatusFragment("")).toBeNull();
    expect(parseStatusFragment("#not-an-order")).toBeNull();
    expect(parseStatusFragment(`#${ID}.short`)).toBeNull();
  });
});
