import { describe, expect, it } from "vitest";
import { dailyPct, edgeCounts, industrySlopes, phaseShift, sectorStrips, windowPct } from "./mapV2Data";

describe("MAP v2 data", () => {
  it("turns cumulative levels into session and window returns", () => {
    const s = [0, 10, 21];
    const d = dailyPct(s);
    expect(d[0]).toBeNull();
    expect(d[1]).toBeCloseTo(10, 6);
    expect(d[2]).toBeCloseTo(10, 6);
    expect(windowPct(s, 2)).toBeCloseTo(21, 6);
    expect(windowPct(s, 5)).toBeNull();
  });
  it("sector strip: cells are vs the market, ranked by 20-session lead, small sectors last", () => {
    const n = 25; const mk = (step: number) => Array.from({ length: n }, (_, i) => +(100 * (Math.pow(1 + step, i) - 1)).toFixed(6));
    const idx = { market: mk(0.01), sectors: { A: mk(0.02), B: mk(0.005), C: mk(0.03), "(unmapped)": mk(0.05) } };
    const dates = Array.from({ length: n }, (_, i) => `d${i}`);
    const rows = sectorStrips(idx, dates, new Map([["A", 10], ["B", 8], ["C", 3]]));
    expect(rows.map((r) => r.sector)).toEqual(["A", "B", "C"]);
    expect(rows[0]!.cells).toHaveLength(20);
    expect(rows[0]!.cells[19]).toBeCloseTo(1, 4);
    expect(rows[0]!.cum).toHaveLength(20);
    expect(rows[0]!.cum[19]).toBeCloseTo(rows[0]!.rel20!, 6);
    expect(rows[1]!.cum[19]!).toBeLessThan(0);
    expect(rows[0]!.word).toBe("still leading");
    expect(rows[1]!.word).toBe("still lagging");
    expect(rows[2]!.small).toBe(true);
    expect(rows[2]!.word).toBe("n too small");
  });
  it("industry slopes read 20 and 5 sessions back, not the start of the series", () => {
    const rank = Array.from({ length: 61 }, () => 40);
    rank[60 - 20] = 30; rank[60 - 5] = 28; rank[60] = 10; rank[0] = 50;
    const { rows, N } = industrySlopes({ X: { rank, verdict: ["WATCH", ""] }, Y: { rank: Array.from({ length: 61 }, () => 5) } }, () => true, 8);
    expect(rows[0]).toMatchObject({ name: "X", from: 30, mid: 28, now: 10, climb: 20, recent: 18, isNew: true, verdict: "WATCH" });
    expect(N).toBe(30);
  });
  it("phase shift counts the same industries a week ago and now, moves sectors first", () => {
    const P = { a: { ph: "COOLING OFF", phWk: "POWERING UP", rk5: -4 }, b: { ph: "POWERING UP", phWk: "POWERING UP", rk5: 1 }, c: { ph: null, phWk: "TURNING UP", rk5: 0 }, d: { ph: "TURNING UP", phWk: "FALLING BACK", rk5: 6, few: false } };
    const r = phaseShift({ S: { ph: "TURNING UP", phWk: "POWERING UP", rk5: -1 } }, P);
    expect(r.total).toBe(3);
    expect(r.wk["POWERING UP"]).toBe(2);
    expect(r.now["COOLING OFF"]).toBe(1);
    expect(r.moves.map((m) => m.name)).toEqual(["S", "d", "a"]);
    expect(r.ups).toBe(1);
    expect(r.downs).toBe(2);
  });
  it("edge counts keep EDGE and WATCH apart", () => {
    expect(edgeCounts({ a: { verdict: ["EDGE"] }, b: { verdict: ["WATCH"] }, c: { verdict: ["NO EDGE"] } })).toEqual({ likes: 1, watch: 1 });
    expect(edgeCounts(null)).toEqual({ likes: null, watch: null });
  });
});
