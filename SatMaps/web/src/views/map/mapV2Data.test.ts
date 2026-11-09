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

import { leadTail, mapHeroWords, fitBand, TAIL_N, windowPctAt } from "./mapV2Data";
import { mapFlowHero } from "@/lib/plain";
describe("MAP 9 Nov redesign", () => {
  const n = 30; const mk = (f: (i: number) => number) => Array.from({ length: n }, (_, i) => +(100 * (f(i) - 1)).toFixed(6));
  it("rotation tail recomputes both leads at each of the last sessions; the last point equals rel20 / rel5", () => {
    const m = mk((i) => Math.pow(1.01, i)), s = mk((i) => Math.pow(1.02, i) * (i % 3 === 0 ? 1.01 : 1));
    const dates = Array.from({ length: n }, (_, i) => `d${i}`);
    const t = leadTail(s, m, dates);
    expect(t).toHaveLength(TAIL_N + 1);
    expect(t[t.length - 1]!.date).toBe(`d${n - 1}`);
    const rows = sectorStrips({ market: m, sectors: { A: s } }, dates, new Map([["A", 10]]));
    expect(t[t.length - 1]!.x).toBeCloseTo(rows[0]!.rel20!, 9);
    expect(t[t.length - 1]!.y).toBeCloseTo(rows[0]!.rel5!, 9);
    expect(t[0]!.x).toBeCloseTo(windowPctAt(s, 20, n - 1 - TAIL_N)! - windowPctAt(m, 20, n - 1 - TAIL_N)!, 9);
  });
  it("no tail when the history is too short (only the two points of the window, no invented path)", () => {
    const m = mk((i) => 1 + i / 100), s = mk((i) => 1 + i / 50);
    expect(leadTail(s.slice(0, 21), m.slice(0, 21), Array.from({ length: 21 }, (_, i) => `d${i}`))).toEqual([]);
  });
  it("hero keeps mapFlowHero's ranking and never says a flat group lost", () => {
    const B = [{ label: "Banks", ret: -0.24, v: 4000, up: 25, n: 41 }, { label: "IT", ret: -0.09, v: 3000, up: 49, n: 69 }, { label: "Ind", ret: 1.96, v: 900, up: 30, n: 40 }, { label: "Elec", ret: 1.44, v: 800, up: 20, n: 30 }, { label: "Fin", ret: 0.07, v: 4874, up: 40, n: 70 }];
    const h = mapHeroWords(B, "today"), old = mapFlowHero(B, "today");
    expect(old.text).toContain("Ind and Elec today; Banks and IT lost");
    expect(h.ups).toEqual(["Ind", "Elec"]); expect(h.downs).toEqual(["Banks", "IT"]);
    expect(h.text).toBe("Money went to Ind +2.0% and Elec +1.4% today; Banks −0.2% and IT −0.1%, yet most of their stocks rose.");
    expect(h.text).not.toMatch(/lost/);
    expect(h.title).toContain("25 of 41 stocks rose");
    const h2 = mapHeroWords([{ label: "X", ret: -3, v: 10, up: 2, n: 20 }, { label: "Y", ret: 1, v: 10, up: 9, n: 10 }], "today");
    expect(h2.text).toBe("Money went to Y +1.0% today; X −3.0%.");
  });
  it("sector band: the title survives, numbers go first", () => {
    expect(fitBand("FINANCIAL SERVICES", "₹19.4k Cr", "▲ +0.0% today", 400)).toEqual({ title: "FINANCIAL SERVICES", sub: "₹19.4k Cr", value: "▲ +0.0% today" });
    expect(fitBand("INFORMATION TECHNOLOGY", "₹8.1k Cr", "▲ +0.4% today", 215).sub).toBeUndefined();
    const e = fitBand("ENERGY", "₹4.0k Cr", "▲ +0.5% today", 90);
    expect(e.title).toBe("ENERGY"); expect(e.value).toBeUndefined();
    const t = fitBand("TELECOMMUNICATION", "₹2.9k Cr", "▲ +0.3% today", 80);
    expect(t.title.endsWith("…")).toBe(true); expect(t.title.length).toBeGreaterThanOrEqual(4);
  });
});
