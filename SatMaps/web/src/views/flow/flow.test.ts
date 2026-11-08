import { describe, expect, it } from "vitest";
import { buildCoil, coilSentence, isEdge } from "@/lib/conceptCoil";

/* Fixture: four names. Two are tight, one of them strong (edge case); one near; one loose. */
const setups = {
  session: "2026-11-06",
  flowCohortAsOf: "2026-11-06",
  flowCohort: [
    { s: "AAA", ind: "Pharma", tightState: "ULTRA", rmvTrue: 8, primeCoil: true, rsPct: 97, tier: "STRICT_READY" },
    { s: "BBB", ind: "Pharma", tightState: "TIGHT", rmvTrue: 12, primeCoil: false, rsPct: 60, tier: "FORMING_WATCH" },
    { s: "CCC", ind: "Autos", tightState: "NEAR", rmvTrue: 20, primeCoil: false, rsPct: 90, tier: "NEAR_MISS_READY" },
    { s: "DDD", ind: "Autos", tightState: "LOOSE", rmvTrue: 40, primeCoil: false, rsPct: 50, tier: "VETOED" },
  ],
};

describe("FLOW hero sentence", () => {
  const model = buildCoil(setups);
  it("states the list size, coiling count and tight-and-strong count from the model", () => {
    expect(model.counts).toEqual({ total: 4, coiling: 3, tight: 2, prime: 1, edges: 1 });
    expect(coilSentence(model)).toBe("Of 4 names on the list, 3 are coiling and 1 are both tight and strong.");
  });
  it("edge case needs tight or ultra AND strength 75 or more", () => {
    expect(isEdge({ tight: "TIGHT", rs: 75 })).toBe(true);
    expect(isEdge({ tight: "NEAR", rs: 99 })).toBe(false);
    expect(isEdge({ tight: "ULTRA", rs: 74 })).toBe(false);
  });
  it("loading state reads as a plain sentence", () => {
    expect(coilSentence(null)).toBe("Flow list: loading.");
  });
  it("missing tightness is listed for the hover on the count", () => {
    const m = buildCoil({ flowCohort: [{ s: "EEE", ind: null, rsPct: 80 }] });
    expect(m.missing.join(" ")).toContain("tightness (rmvTrue) missing for 1 names");
    expect(m.inds[0]!.name).toBe("No industry");
  });
});
