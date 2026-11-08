import { describe, it, expect } from "vitest";
import { edgeLine, brakeLine, fmtR, labelW3Reason } from "./regimeSay";

/* One number, one source (round 2). The strike-window ledger, the size brake and the LAB washout lane must all print the
   same value. Read from fixtures (__fixtures__/*.fixture.json): the live snipe_ledger_summary.json is rewritten by every nightly, and the live
   lab_provenance.json is a snapshot that the nightly does not regenerate, so the two live files can disagree without any code being wrong. */

import ledger from "./__fixtures__/snipe_ledger_summary.fixture.json";
import prov from "./__fixtures__/lab_provenance.fixture.json";

describe("one number, one source: strike-window ledger, size brake and LAB lane", () => {
  const strike40 = ledger.byState.STRIKE.last40;
  const washLane = prov.lanes.find((l: { id: string }) => l.id === "WASHOUT")!;

  it("the LAB washout lane reads the same mean as the ledger's strike last-40 cut", () => {
    expect(washLane.mean_r).toBe(Number(strike40.meanR.toFixed(4)));
    expect(washLane.paper_n).toBe(strike40.n);
  });

  it("TODAY's edge line prints the same strike-window value, named by its phase", () => {
    const line = edgeLine("STRIKE", ledger) ?? "";
    expect(line).toContain(`${fmtR(strike40.meanR)} average`);
    expect(line).toContain("bounce window buys");
    expect(line).toContain("Legacy dip-buy model");
    expect(fmtR(washLane.mean_r)).toBe(fmtR(strike40.meanR));
  });

  it("labels the stock card's W3 state without changing unrelated reasons", () => {
    expect(labelW3Reason("RECOVERY: day 4 after the flush")).toBe("Legacy W3 dip-buy state — RECOVERY: day 4 after the flush");
    expect(labelW3Reason("close above a rising 50-day average")).toBe("close above a rising 50-day average");
  });

  it("the size brake carries the ledger's own meanR, not a second computation", () => {
    expect(ledger.brake.meanR).toBe(strike40.meanR);
    expect(typeof ledger.brake.active).toBe("boolean");
  });

  it("an off brake with too few sessions says it cannot judge yet; it does not say 'holding up'", () => {
    const b = ledger.brake;
    const line = brakeLine(b) ?? "";
    if (!b.active && b.sessions != null && b.minSessions != null && b.sessions < b.minSessions) {
      expect(line).toContain("Not enough sessions");
      expect(line).not.toContain("holding up");
    } else {
      expect(line.length).toBeGreaterThan(0);
    }
  });
});

/* Decision record: a file that exists is never "not built" (round 2 defect 1). */
describe("decision record: BUILD_DEGRADED is read, not 'not built'", () => {
  it("a BUILD_DEGRADED file parses and classifies as degraded, with its session", async () => {
    const { parseDecisions, classify } = await import("./decisions");
    const doc = { schema: "satmaps-decisions-1", session: "2026-10-30", generated: "x", run_status: "BUILD_DEGRADED", run_status_reasons: [], error: null, rows: [] };
    const parsed = parseDecisions(doc);
    expect(parsed).not.toBeNull();
    const load = classify(parsed!);
    expect(load.kind).toBe("degraded");
    const { honestyModel } = await import("./honesty");
    expect(typeof honestyModel).toBe("function");
  });
});
