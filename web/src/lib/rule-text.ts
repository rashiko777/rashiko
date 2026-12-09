/** Rule conditions as plain sentences for the Rule Studio (mirrors the server's building blocks). */

export type ConditionNode =
  | { op: "all" | "any"; parts: ConditionNode[] }
  | { op: "not"; part: ConditionNode }
  | { op: "block"; block: string; description: string; params: Record<string, unknown> };

function list(values: unknown, joiner = "or"): string {
  const items = (Array.isArray(values) ? values : [values]).map(String);
  if (items.length <= 1) return items.join("");
  return `${items.slice(0, -1).join(", ")} ${joiner} ${items[items.length - 1]}`;
}

function from(params: Record<string, unknown>): string {
  const point = String(params.from ?? "Lagna");
  return point === "Lagna" ? "the Lagna" : `the ${point}`;
}

/** One building block as a sentence. Unknown blocks fall back to their description. */
export function blockSentence(block: string, p: Record<string, unknown>, description: string): string {
  switch (block) {
    case "planet_in_house":
      return `${p.planet} is in house ${list(p.houses)}, counted from ${from(p)}`;
    case "planet_in_sign":
      return `${p.planet} is in ${list(p.signs)}`;
    case "point_in_sign":
      return `${p.point === "Lagna" ? "The Lagna" : p.point} is in ${list(p.signs)}`;
    case "point_in_nakshatra":
      return `${p.point === "Lagna" ? "The Lagna" : p.point} is in ${list(p.nakshatras)} nakshatra`;
    case "planet_dignity":
      return `${p.planet} is ${list(p.dignities)}`;
    case "planets_conjunct":
      return `${list(p.planets, "and")} are in the same sign`;
    case "planet_aspected_by":
      return `${p.planet} is aspected by ${list(p.by)}`;
    case "planet_combust":
      return `${p.planet} is combust`;
    case "planet_retrograde":
      return `${p.planet} is retrograde`;
    case "house_occupants": {
      const ignore = Array.isArray(p.ignore) && p.ignore.length ? ` (not counting ${list(p.ignore, "and")})` : "";
      const atMost = Number(p.at_most ?? 9);
      const atLeast = Number(p.at_least ?? 0);
      const amount = atMost === 0 ? "no planets" : atLeast > 0 && atMost >= 9 ? `at least ${atLeast} planet${atLeast > 1 ? "s" : ""}` : `${atLeast} to ${atMost} planets`;
      return `house ${p.house} counted from ${from(p)} has ${amount}${ignore}`;
    }
    case "planets_between_nodes":
      return "all seven planets lie on one side of the Rahu-Ketu axis";
    case "house_lord_in_house":
      return `the lord of house ${p.house} is in house ${list(p.houses)} (both counted from ${from(p)})`;
    case "house_lords_related":
      return `a lord of house ${list(p.houses_a)} and a lord of house ${list(p.houses_b)} (from ${from(p)}) are ${list(
        (p.relations as string[]).map((r) => ({ conjunct: "together", mutual_aspect: "in mutual aspect", exchange: "in exchange" })[r] ?? r),
      )}`;
    case "planet_rules_houses":
      return `${p.planet} rules houses from each of ${(p.groups as number[][]).map((g) => list(g)).join(" and ")} (from ${from(p)})`;
    case "planet_lord_in_house": {
      const which = { occupied: "the sign it occupies", exaltation: "its exaltation sign", debilitation: "its debilitation sign" }[String(p.sign_of ?? "occupied")];
      return `the lord of ${which} for ${p.planet} is in house ${list(p.houses)}, counted from ${from(p)}`;
    }
    case "planet_varga_sign":
      return `${p.planet} is in ${list(p.signs)} in D${p.division}`;
    default:
      return description;
  }
}
