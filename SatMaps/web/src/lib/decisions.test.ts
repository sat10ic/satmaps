import { describe, expect, it } from "vitest";
import { actionableRows, classify, isGenuinelyEmpty, liveRows, parseDecisions, rowsFor, type DecisionRow, type Decisions } from "./decisions";

const verdict = (value: boolean) => ({ value, reasons: [] });
const row = (subject: string, over: Partial<DecisionRow> = {}): DecisionRow => ({
  row_id: `2026-10-27|security:${subject}|LEADER_PULLBACK`, session: "2026-10-27", observed_session: "2026-10-27", subject_kind: "security", subject, lane: "LEADER_PULLBACK",
  variant: null, strategy_version: "LEADER_PULLBACK@snipes-w3", source: "setups", cell: null, first_detected: "2026-10-27", cycle: 1, attention_rank: 1, attention_role: "ENTRY_LANE",
  lifecycle_state: "ARMED", lifecycle_prev: null, lifecycle_changed: true, lifecycle_reason: "x", maturity: "HISTORICALLY_STUDIED", maturity_basis: "x",
  interesting: verdict(true), actionable: verdict(true), suitable: verdict(true), evidence: [], countercase: [], trigger: null, invalidation: [], exit_policy: null,
  horizon: { sessions: 5, text: null }, expiry: null, plan: { entry: 100, stop: 95, target: null },
  capacity: { mdvt_cr: 50, tier: "ge20cr", floor_cr: 5, meets_floor: true, max_pct_of_mdvt: 10, max_position_rs: 1, max_shares: 1, note: null },
  missing_inputs: [], sizing: { profile: "HIGH", tier: "HISTORICALLY_STUDIED", label: "PILOT", shares: 75, risk_rs: 375, gap_loss_rs: 0, binding: "risk", reason: "", mandates: {} },
  stale: false, stale_sources: [], carried: false, auctionClose: null, ...over,
});
const doc = (rows: DecisionRow[], run_status: Decisions["run_status"] = "OK"): Decisions => ({
  schema: "satmaps-decisions-1", session: "2026-10-27", generated: "t", run_status, run_status_reasons: [], error: null, lastGoodSession: null, priorSession: null, sources: {},
  profile: null, regime: "STRIKE", counts: {} as Decisions["counts"], rules: { lifecycle: [], rank: "", decay_min_n: 20, lanes: [] }, rows, bySubject: {}, notes: [],
});

describe("decision record loader helpers", () => {
  it("parses a record and rejects anything else", () => {
    const d = doc([row("AAA")]);
    expect(parseDecisions(JSON.parse(JSON.stringify(d)))?.rows).toHaveLength(1);
    for (const bad of [null, 3, {}, { ...d, schema: "x" }, { ...d, run_status: "GREEN" }, { ...d, rows: "no" }, { ...d, rows: [{ subject: "A", lifecycle_state: "LIVE", actionable: { value: true } }] }])
      expect(parseDecisions(bad)).toBeNull();
  });
  it("a STALE or FAILED record is never read as an empty list", () => {
    expect(isGenuinelyEmpty(classify(doc([])))).toBe(true);
    expect(isGenuinelyEmpty(classify(doc([], "STALE")))).toBe(false);
    expect(isGenuinelyEmpty(classify(doc([], "FAILED")))).toBe(false);
    expect(isGenuinelyEmpty({ kind: "unavailable" })).toBe(false);
    expect(classify(doc([], "STALE")).kind).toBe("degraded");
    expect(classify(doc([], "FAILED")).kind).toBe("failed");
  });
  it("live rows are ranked, terminal rows carry no rank, actionable is a subset", () => {
    const d = doc([row("B", { attention_rank: 2, actionable: verdict(false) }), row("A", { attention_rank: 1 }), row("Z", { attention_rank: null, lifecycle_state: "EXPIRED" })]);
    expect(liveRows(d).map((r) => r.subject)).toEqual(["A", "B"]);
    expect(actionableRows(d).map((r) => r.subject)).toEqual(["A"]);
    expect(rowsFor(d, "Z")).toHaveLength(1);
  });
});
