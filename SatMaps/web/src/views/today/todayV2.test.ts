import { describe, expect, it } from "vitest";
import { TODAY_V2_EXPLAIN, TODAY_V2_STATE_TAG, todayV2Headline } from "@/lib/plain";
import { dayType, groupRet, groupsRose, quadrant, quadrantCounts, scatterDots, moveDays, memberCells, climbRows, rankY, missingEnrichment, climbScale, rankYIn } from "./todayV2Data";
import type { Group, Row, Flow } from "@/lib/todaySlice";

const win = (tw: number | null, up: number, n: number) => ({ median: tw, legacyMedian: tw, up, n, tw });
const G = (name: string, count: number, tw: number | null, up: number, extra: Partial<Group> = {}): Group => ({
  name, sector: null, ind: null, count, state: null, turnoverCr: null, volumeX: null, vsMarket1M: null, rel: {}, legacyRank3M: null, legacyRank1M: null, concentration: null,
  win: { "1D": win(tw, up, count), "3D": win(tw, up, count), "5D": win(tw, up, count), "7D": win(tw, up, count), "14D": win(tw, up, count), "1M": win(tw, up, count), "3M": win(tw, up, count), "6M": win(tw, up, count) },
  members: [], ...extra,
});

describe("todayV2Headline", () => {
  it("carries the mood word and the window", () => {
    expect(todayV2Headline("Broad rise", "bumpy", 110, 117, "today", "Telecom")).toBe("Broad rise in a bumpy market: 110 of 117 themes rose today. Telecom led.");
  });
  it("drops an unknown mood instead of printing it", () => {
    expect(todayV2Headline("Mixed day", "CHOPPY", 5, 10, "over 1 week", null)).toBe("Mixed day: 5 of 10 themes rose over 1 week.");
  });
  it("stays at 18 words or fewer for the longest form", () => {
    expect(todayV2Headline("Broad fall", "stormy", 100, 117, "over 2 weeks", "Telecom").split(/\s+/).length).toBeLessThanOrEqual(18);
  });
  it("explainer is one line with three terms; state tag says no per-mood data", () => {
    expect(TODAY_V2_EXPLAIN.split(" · ")).toHaveLength(3);
    expect(TODAY_V2_STATE_TAG).toMatch(/^all states/);
  });
});

describe("todayV2Data", () => {
  it("groupRet falls back to the median when tw is absent", () => {
    const g = G("A", 6, null, 3); g.win["1D"] = { median: 1.5, legacyMedian: 1.5, up: 3, n: 6 };
    expect(groupRet(g, "1D")).toBe(1.5);
  });
  it("groupsRose counts ranked groups only (5+ stocks, not unmapped)", () => {
    const L = [G("A", 6, 1, 4), G("B", 6, -1, 1), G("C", 3, 2, 3), G("(unmapped)", 20, 3, 10)];
    expect(groupsRose(L, "1D")).toEqual({ rose: 1, of: 2 });
  });
  it("dayType thresholds", () => {
    /* thresholds unchanged (60% / 40%); words changed 9 Nov so "broad" means only the scatter's within-theme breadth */
    expect(dayType(6, 10)).toBe("Rising day"); expect(dayType(4, 10)).toBe("Falling day"); expect(dayType(5, 10)).toBe("Mixed day"); expect(dayType(0, 0)).toBeNull();
  });
  it("quadrants: broad = most stocks moved with the group", () => {
    expect(quadrant(1, 80)).toBe("broad rise"); expect(quadrant(1, 20)).toBe("narrow rise"); expect(quadrant(-1, 20)).toBe("broad fall"); expect(quadrant(-1, 70)).toBe("narrow fall");
    const d = scatterDots([G("A", 6, 1, 5), G("B", 6, -1, 1), G("C", 2, 1, 2)], "1D");
    expect(d).toHaveLength(2);
    expect(quadrantCounts(d)).toEqual({ "broad rise": 1, "narrow rise": 0, "narrow fall": 0, "broad fall": 1 });
  });
  it("moveDays keeps the last 20, oldest first, nulls kept", () => {
    const seq = Array.from({ length: 25 }, (_, i) => [`d${i}`, i === 24 ? null : i] as [string, number | null]);
    const d = moveDays(G("A", 6, 1, 4, { seq20tw: seq }));
    expect(d).toHaveLength(20); expect(d[0]!.d).toBe("d5"); expect(d[19]!.v).toBeNull();
  });
  it("memberCells sorts risers first and marks big buyers", () => {
    const rows = new Map<string, Row>([["X", { ret: { "1D": -1 } } as unknown as Row], ["Y", { ret: { "1D": 2 } } as unknown as Row]]);
    const c = memberCells(G("A", 2, 1, 1, { members: ["X", "Y", "Z"] }), rows, "1D", new Set(["Y"]));
    expect(c.map((x) => x.s)).toEqual(["Y", "X", "Z"]); expect(c[0]!.big).toBe(true);
  });
  it("climbRows marks groups under 5 as small and keeps four ranks", () => {
    const f = new Map<string, Flow>([["A", { r3M: 50, r1M: 30, r5D: 3, r1D: 2, climb: 47, rising: true }]]);
    const r = climbRows([G("A", 3, 1, 1)], f);
    expect(r[0]!.small).toBe(true); expect(r[0]!.ranks).toEqual([50, 30, 3, 2]); expect(r[0]!.climb).toBe(47);
  });
  it("rankY puts rank 1 at the top", () => {
    expect(rankY(1, 100, 30)).toBe(3); expect(rankY(100, 100, 30)).toBe(27);
  });
  it("missingEnrichment reads the half-written payload from the fields themselves", () => {
    const full = [G("A", 6, 1, 4, { seq20tw: [], surgeShare: 10, up20: [] as never, reactorTop: ["X", 5] as never }), G("B", 6, 2, 4)];
    full[0]!.win["1D"].lead = 1;
    expect(missingEnrichment(full)).toEqual([]);
    const half = [G("A", 6, null, 4), G("B", 6, null, 4)];
    for (const g of half) for (const w of Object.values(g.win)) { delete (w as { tw?: number | null }).tw; }
    expect(missingEnrichment(half)).toEqual(["tw", "lead", "seq20tw", "surgeShare", "up20", "reactorTop"]);
    expect(missingEnrichment([])).toEqual([]);
  });
  it("climbRows flags a theme whose rank today is worse than 3 months ago (E-Learning 158 → 153 → 160)", () => {
    const f = new Map<string, Flow>([["E", { r3M: 158, r1M: 172, r5D: 153, r1D: 160, climb: 5, rising: false }], ["I", { r3M: 140, r1M: 123, r5D: 42, r1D: 104, climb: 98, rising: true }]]);
    const r = climbRows([G("E", 5, 1, 3), G("I", 10, 1, 6)], f);
    expect(r[0]!.fellBack).toBe(true); expect(r[1]!.fellBack).toBe(false);
  });
  it("climbScale spans the block's ranks so a 60-place move is a visible share of the line", () => {
    const f = new Map<string, Flow>([["I", { r3M: 140, r1M: 123, r5D: 42, r1D: 104, climb: 98, rising: true }], ["P", { r3M: 135, r1M: 75, r5D: 67, r1D: 115, climb: 68, rising: true }]]);
    const sc = climbScale(climbRows([G("I", 10, 1, 6), G("P", 8, 1, 6)], f));
    expect(sc).toEqual([38, 144]);
    expect(rankYIn(42, sc, 36)).toBeLessThan(rankYIn(140, sc, 36)); /* better rank drawn higher */
    expect(Math.abs(rankYIn(102, sc, 36) - rankYIn(42, sc, 36))).toBeGreaterThan(10); /* 60 places > 10 px on a 36 px line */
  });
});
