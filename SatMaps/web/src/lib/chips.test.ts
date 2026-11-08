import { describe, it, expect } from "vitest";
import { flowFired, k3For, exitWordsFor, k1For, k6Family, flowSuffix, exitSuffix, type StructureDoc, type ProvStudy } from "./chips";
import type { DecisionRow } from "./decisions";

const st: StructureDoc = {
  session: "2026-10-30", fireRates: {}, tooLoose: [],
  stocks: {
    AAA: { fired: { choch_down: {}, mtf_ladder: {} }, flow: { fund_footprint: { fired: true, score: 1.05, quarter: "2026-09-30" }, promoter_conviction: { fired: false } } },
    BBB: { fired: { flag: {} } },
    CCC: { fired: { ema50_overhead_ceiling: {} }, flow: { promoter_conviction: { fired: true, score: 0.4 } } },
  },
};

describe("K3 flow: from structure.json, never invented", () => {
  it("a fired fund footprint reads as funds added, with the public-at quarter in the hover", () => {
    const k = k3For(st, "AAA");
    expect(k?.face).toBe("funds added ■");
    expect(k?.hover).toContain("2026-09-30");
    expect(flowFired(st, "AAA")).toBe(true);
  });
  it("a stock with no flow block has no chip and no flow reading", () => {
    expect(k3For(st, "BBB")).toBeNull();
    expect(flowFired(st, "BBB")).toBeNull();
    expect(flowSuffix(st, "BBB")).toBe("");
  });
  it("structure.json not served (null) gives no per-row chip", () => {
    expect(k3For(null, "AAA")).toBeNull();
    expect(flowSuffix(null, "AAA")).toBe("");
  });
  it("a promoter buy reads as promoter bought, disclosed", () => {
    expect(k3For(st, "CCC")?.face).toBe("promoter bought ■");
  });
});

describe("K4 exit words", () => {
  it("only named exit detectors become words; untested others stay out", () => {
    expect(exitWordsFor(st, "AAA")).toEqual(["trend turned down"]);
    expect(exitWordsFor(st, "BBB")).toEqual([]);
    expect(exitSuffix(st, "CCC")).toBe(" · under the 50-EMA ceiling");
  });
});

describe("K1 lifecycle chip from decision rows", () => {
  const row = (over: Partial<DecisionRow>): DecisionRow => ({
    subject: "AAA", lane: "EARNINGS_REACTION", lifecycle_state: "ARMED", maturity: "HISTORICALLY_STUDIED", strategy_version: "dEP@1",
    first_detected: "2026-10-26", cycle: 1, lifecycle_reason: "trigger set", evidence: [], ...over,
  } as unknown as DecisionRow);
  it("reads the lane row first and prints lifecycle and maturity words", () => {
    const rows = [row({ lane: "PRESENCE", lifecycle_state: "FORMING" }), row({})];
    const k = k1For(rows, "AAA", "EARNINGS_REACTION");
    expect(k?.chip.face).toBe("Watch · trigger set · Studied, not live");
    expect(k?.row.lane).toBe("EARNINGS_REACTION");
  });
  it("no row for the subject: no chip", () => {
    expect(k1For([row({})], "ZZZ")).toBeNull();
  });
  it("a lane-bound reader does not borrow another lane's lifecycle (IPO H4: EXPIRED from PRESENCE)", () => {
    const rows = [row({ subject: "SHIPROCKET", lane: "PRESENCE", lifecycle_state: "EXPIRED" })];
    expect(k1For(rows, "SHIPROCKET", "IPO_WINDOW")).toBeNull();
    expect(k1For(rows, "SHIPROCKET")?.row.lane).toBe("PRESENCE");   // only an unbound lookup may use it
  });
});

describe("K6 study stamp: the study label is never the face", () => {
  const studies: ProvStudy[] = [{
    id: "BATCH1_CATALOGUE", name: "b1", verdict_label: "NO EDGE SEEN", verdict: "x",
    families: [{ family: "F11", cell_id: "F11_INSIDER_E2_X6", n: 215, mean_net_r: 0.05, net_r_ci95: [-0.24, 0.35], verdict: "PROMISING" }],
  }];
  it("a PROMISING family with positive net R still prints Not yet proven (not a proof)", () => {
    expect(k6Family(studies, "F11")?.face).toBe("Not yet proven");
    expect(k6Family(studies, "F11")?.hover).toContain("PROMISING");
  });
  it("an unknown family has no stamp", () => {
    expect(k6Family(studies, "F99")).toBeNull();
  });
});
