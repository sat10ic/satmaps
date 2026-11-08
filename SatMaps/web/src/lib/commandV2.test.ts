import { describe, expect, it } from "vitest";
import { costWord, dipVerdict, fpRows, industryStacks, readyLink, swarm, unit, weakReasonOf, zWord, COST_NEAR, Z_NORMAL } from "./commandV2";
import { COMMAND_V2_EXPLAIN, COMMAND_V2_WATCH, commandV2Hero } from "./plain";
import type { PresRow } from "./presence";

const row = (s: string, rank: number, extra: Record<string, unknown> = {}): PresRow => ({ s, tier: "PRESENT", score: 0.6, rank, exceptions: [], exceptionCount: 5, chips: [], plain: `${s} plain`, ...extra } as PresRow);

describe("commandV2 footprint rows", () => {
  it("keeps only big-buyer tiers, in rank order, with three strips each", () => {
    const rows = fpRows([row("B", 2, { deliv_z_20d: 3, ticket_z_20d: 0.1, close_vs_dvwap120_pct: -20 }), row("A", 1), row("N", 3, { tier: "NOISE" }), row("G", 4, { tier: "BUILDING" })], { A: { graded: { score_0_100: 61 } } }, ["A"]);
    expect(rows.map((r) => r.s)).toEqual(["A", "B"]);
    expect(rows[0]!.graded).toBe(61); expect(rows[0]!.ready).toBe(true);
    expect(rows[1]!.strips.map((s) => s.key)).toEqual(["deliv", "tickets", "cost"]);
    expect(rows[1]!.weakReason).toBe("order size normal · below their cost");
    expect(rows[0]!.strips[0]!.x).toBeNull();
  });
  it("band strips map onto the axis and flag clipping", () => {
    expect(unit(3, [-2, 8])).toBeCloseTo(0.5);
    const r = fpRows([row("X", 1, { deliv_z_20d: 12, ticket_z_20d: 2, close_vs_dvwap120_pct: 0 })], {}, [])[0]!;
    expect(r.strips[0]!.x).toBe(1); expect(r.strips[0]!.clipped).toBe(true);
    expect(r.strips[2]!.band[0]).toBeLessThan(r.strips[2]!.x!); expect(r.strips[2]!.band[1]).toBeGreaterThan(r.strips[2]!.x!);
  });
  it("weak reason only when a drawn strip sits inside or below normal", () => {
    expect(weakReasonOf(row("Y", 1, { deliv_z_20d: Z_NORMAL[1] + 0.1, ticket_z_20d: 2, close_vs_dvwap120_pct: COST_NEAR[0] + 1 }) as never)).toBeNull();
    expect(weakReasonOf(row("Y", 1, { deliv_z_20d: 0.2 }) as never)).toBe("delivery normal");
  });
  it("words vs normal", () => {
    expect(zWord(4, "delivery")).toBe("delivery far above its normal");
    expect(zWord(0, "order size")).toBe("order size about normal");
    expect(costWord(-20)).toMatch(/^20% below/);
    expect(costWord(2)).toBe("near the big buyers' six-month cost");
  });
});

describe("commandV2 ready link, swarm, industries", () => {
  it("counts scored and ready names", () => {
    const rows = fpRows([row("A", 1), row("B", 2)], { A: { graded: { score_0_100: 50 } } }, ["B"]);
    expect(readyLink(rows)).toEqual({ total: 2, scored: 1, onReady: 1 });
  });
  it("swarm stacks dots in 2-point bins", () => {
    const d = swarm({ A: { graded: { score_0_100: 50.2 } }, B: { graded: { score_0_100: 51 } }, C: { graded: null } }, new Set(["B"]), new Set());
    expect(d.length).toBe(2); expect(d.map((x) => x.k)).toEqual([0, 1]); expect(d.find((x) => x.s === "B")!.big).toBe(true);
  });
  it("industry stacks need two names; singles and unmapped are counted, not drawn", () => {
    const r = industryStacks([{ s: "A", ind: "Banks", exc: 7 }, { s: "B", ind: "Banks", exc: 5 }, { s: "C", ind: "Auto", exc: 8 }, { s: "D", ind: null, exc: 4 }]);
    expect(r.stacks).toEqual([{ ind: "Banks", names: [{ s: "A", signs: 7 }, { s: "B", signs: 5 }], signs: 12 }]);
    expect(r.singles).toBe(1); expect(r.noIndustry).toBe(1);
  });
});

describe("commandV2 dip verdict carries the mood", () => {
  it("a losing ledger reads Not working in the mood, with its window", () => {
    const v = dipVerdict({ bumpy: { last40: { n: 40, sessions: 5, meanR: -0.35, ci95: [-0.525, -0.092] } } }, "bumpy");
    expect(v.word).toBe("Not working in bumpy markets"); expect(v.window).toBe("in this state · last 40 trades (5 sessions)");
  });
  it("below 20 trades reads Not enough proof yet", () => {
    expect(dipVerdict({ sunny: { last40: { n: 12, ci95: [-1, -0.5] } } }, "sunny").word).toBe("Not enough proof yet in sunny markets");
  });
  it("no row for the mood says all states", () => {
    expect(dipVerdict(undefined, "bumpy").window).toBe("all states (no per-mood data yet)");
  });
});

describe("plain.ts COMMAND v2 words", () => {
  it("hero sentence", () => {
    expect(commandV2Hero(29, 3, 0)).toBe("29 names had big buyers today; 3 have a report card, none is on the ready list.");
    expect(commandV2Hero(1, 1, 1)).toBe("1 name had big buyers today; 1 has a report card, 1 is on the ready list.");
    expect(commandV2Hero(0, 0, 0)).toBe("No stock had big buyers today.");
    expect(commandV2Hero(29, 3, 0).split(/\s+/).length).toBeLessThanOrEqual(18);
  });
  it("explainer is one line of three terms; the watch rule names no evidence code", () => {
    expect(COMMAND_V2_EXPLAIN.split(" · ").length).toBe(3);
    expect(COMMAND_V2_WATCH).toMatch(/never an entry on their own/);
    expect(COMMAND_V2_WATCH + COMMAND_V2_EXPLAIN).not.toMatch(/UNTESTED|presence|footprint|VWAP/);
  });
});
