import { describe, expect, it } from "vitest";
import { EDGE_RS, buildCoil, isEdge } from "./conceptCoil";

const row = (s: string, ind: string, tightState: string | null, rmvTrue: number | null, rsPct: number | null, primeCoil = false) =>
  ({ s, ind, theme: "T", tightState, rmvTrue, rsPct, primeCoil, rvol20: 1.1, distToPivotPct: -0.5, tier: "FORMING_WATCH" });

const SETUPS = {
  flowCohortAsOf: "2026-10-30",
  flowCohort: [
    row("MANOMAY", "Textiles", "ULTRA", 5.0, 91, true),
    row("TCS", "IT", "TIGHT", 13.3, 79),
    row("NAZARA", "Entertainment", "TIGHT", 14.3, 95, true),
    row("WEAK", "IT", "TIGHT", 12.0, 40),
    row("NEARCO", "IT", "NEAR", 20.0, 60),
    row("LOOSEY", "Banks", "LOOSE", 40.0, 30),
    row("NODATA", "Banks", null, null, null),
  ],
};

describe("concept 2 adapter: flow cohort from setups.json", () => {
  const m = buildCoil(SETUPS);

  it("uses rmvTrue, tightState and primeCoil as written in setups.json", () => {
    const manomay = m.rows.find((r) => r.s === "MANOMAY")!;
    expect(manomay.rmvTrue).toBe(5.0);
    expect(manomay.tight).toBe("ULTRA");
    expect(manomay.prime).toBe(true);
    expect(m.counts.prime).toBe(2);
  });

  it("edge case is tight or ultra AND RS at or above the edge threshold", () => {
    expect(EDGE_RS).toBe(75);
    expect(m.edges.map((e) => e.s)).toEqual(["MANOMAY", "TCS", "NAZARA"]);
    expect(isEdge({ tight: "TIGHT", rs: 74.9 })).toBe(false);
    expect(isEdge({ tight: "NEAR", rs: 99 })).toBe(false);
    expect(m.counts.edges).toBe(3);
    expect(m.counts.tight).toBe(4);
  });

  it("coiling is anything not LOOSE with a known state, per industry", () => {
    const it = m.inds.find((i) => i.name === "IT")!;
    expect(it.n).toBe(3);
    expect(it.coiling).toBe(3);
    expect(it.tight).toBe(2);
    const banks = m.inds.find((i) => i.name === "Banks")!;
    expect(banks.coiling).toBe(0);
    expect(banks.share).toBe(0);
  });

  it("cut points are the shared fixed bands, independent of sample extremes", () => {
    expect(m.bnd).not.toBeNull();
    const [a, b, c] = m.bnd!;
    expect(a).toBeCloseTo(10, 6);
    expect(b).toBeCloseTo(15, 6);
    expect(c).toBeCloseTo(25, 6);
  });

  it("names missing tightness and the cohort-only scope rather than inventing them", () => {
    expect(m.missing.some((x) => x.includes("tightness (rmvTrue) missing for 1 names"))).toBe(true);
    expect(m.missing.some((x) => x.includes("outside the flow cohort"))).toBe(true);
    expect(m.asOf).toBe("2026-10-30");
  });
});
