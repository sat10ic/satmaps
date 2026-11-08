/* Test fixtures: a small presence file, a decision-record row, positions and a freshness doc, shaped like the real files in web/public/data. */
import type { DecisionRow, DecisionsLoad, Decisions } from "@/lib/decisions";
import type { Freshness } from "@/components/freshness/Freshness";
import type { Presence, PresRow } from "@/lib/presence";
import type { PosFile, TonightData } from "@/views/tonight/TonightView";

const ALL10 = ["dvz", "tz", "ls", "dcr", "volumeZ", "pocketPivot", "retAdr", "rs21", "compression", "coil"];
export function presRow(i: number, over: Partial<PresRow> = {}): PresRow {
  const n = i % 2 === 0 ? 7 : 5;
  return {
    s: `STOCK${i}`, tier: i % 3 === 0 ? "IGNITED" : "PRESENT", presentSet: true, score: 0.9 - i * 0.02, rank: i + 1,
    parts: { dvz: 2.26, tz: 2.31, ls: 0.62, dcr: 0.87, persist: 2, catalystWindow: "results in 3 sessions", stack: ["pocketPivot"] },
    exceptions: ALL10.slice(0, n), exceptionCount: n, chips: ["ACCUMULATION", "delivery z 2.26", "tickets z 2.31", "late lift 0.62", "closed 87% of range", "pocket pivot", "up 7.79%", "RS21 92"],
    footprintClass: "ACCUMULATION", retPct: 7.79 + i, adrPct: 4.8, stackCount: 3, direction: "confirmed", catalystKey: "results_in_3", meetingDate: "2026-11-02", liqTier: "ge1cr", mdvtCr: 2.2,
    lane: "PRESENCE", evidence: "UNTESTED", cell: "STRIKE|PRESENT|results_in_3|ge1cr", capacityNote: "thin: median daily turnover Rs 2.2 Cr",
    entry: { basis: "next-session buy-stop above today's high", level: 549.05, alt: "next open" }, stop: { basis: "today's low", level: 499.45 }, plain: "Big buyers were here on Wednesday.", ...over,
  };
}
export function presence(nRows = 9, over: Partial<Presence> = {}): Presence {
  return {
    session: "2026-10-28", status: "UNTESTED", regime: { state: "STRIKE", daysSinceFlush: 2 }, rows: Array.from({ length: nRows }, (_, i) => presRow(i)),
    windowRows: [{ s: "TITAGARH", sessionsAhead: 1 }, { s: "HUBTOWN", sessionsAhead: 1 }],
    counts: { PRESENT: nRows - 3, IGNITED: 3, BUILDING: 69, NOISE: 1345, negativeRows: 10, eligible: 1443, universe: 1540 },
    hindcast: { status: "SCORED", listSession: "2026-10-27", scored: 29, counts: { PRESENCE_HIT: 0, PRESENCE_MISS: 21, PRESENCE_FALSE: 4 }, hitRate: 0, movers: 12, moversCaught: 0 }, ...over,
  };
}
export const freshness = (expected = "2026-10-28"): Freshness => ({
  expected, run_id: "t", status: "OK", error: null, generated_at: "2026-10-29T04:59:35+05:30", sessions: [expected], sources: {},
  files: { "presence.json": { as_of: expected, built_at: "2026-10-29T04:59:31+05:30", builder: "x", frozen: null, lag: 0 } }, screens: {},
});
export function drRow(sym: string, over: Partial<DecisionRow> = {}): DecisionRow {
  return {
    row_id: `x|security:${sym}|PRESENCE`, session: "2026-10-30", observed_session: "2026-10-28", subject_kind: "security", subject: sym, lane: "PRESENCE", variant: "PRESENT", strategy_version: "PRESENT@presence-1", source: "presence", cell: null,
    first_detected: "2026-10-28", cycle: 1, attention_rank: 1, attention_role: "ATTENTION_ONLY", lifecycle_state: "ARMED", lifecycle_prev: null, lifecycle_changed: true, lifecycle_reason: "entry and stop are defined",
    maturity: "CONTRADICTED", maturity_basis: "x", interesting: { value: true, reasons: [] }, actionable: { value: false, reasons: [] }, suitable: { value: false, reasons: [] },
    evidence: [], countercase: [], trigger: { type: "ATTENTION_ONLY", price: 549.05, why: "x" }, invalidation: [], exit_policy: null, horizon: { sessions: 3, text: null }, expiry: null,
    plan: { entry: 549.05, stop: 499.45, target: null },
    capacity: { mdvt_cr: 2.2, tier: "ge1cr", floor_cr: 0, meets_floor: true, max_pct_of_mdvt: 10, max_position_rs: null, max_shares: null, note: null },
    missing_inputs: [], sizing: { profile: null, tier: "X", label: "NONE", shares: 0, risk_rs: 0, gap_loss_rs: 0, binding: null, reason: "x", mandates: {} }, stale: true, stale_sources: [], carried: false, auctionClose: null, ...over,
  };
}
export const drLoad = (rows: DecisionRow[]): DecisionsLoad => ({ kind: "degraded", doc: { schema: "satmaps-decisions-1", session: "2026-10-30", run_status: "STALE", rows, lastGoodSession: null } as unknown as Decisions });
export const noPositions: PosFile = { asof: "2026-10-28", guardrails: { asof: "2026-10-28", trade_caps: { today: { count: 0, cap: 3 } } }, positions: [], summary: { n: 0, exitToday: [], message: "No open positions on file." } };

export function tonightData(over: Partial<TonightData> = {}): TonightData {
  return {
    P: presence(), presenceFailed: false, regime: { state: "STRIKE", daysSinceFlush: 2, breadthPct: 23.5 }, brake: { active: true, strikeMultiplier: 0.5, n: 40, meanR: -1 },
    pos: noPositions, dr: drLoad([drRow("STOCK0"), drRow("STOCK1", { lifecycle_state: "FORMING" })]), F: freshness(), pins: ["STOCK0", "STOCK1"], fresh: false, doneDays: ["2026-10-27"], ...over,
  };
}
