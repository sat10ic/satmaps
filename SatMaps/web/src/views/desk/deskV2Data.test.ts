import { describe, expect, it } from "vitest";
import { cellX, laneCell, oddsView, readyRanked, roomView, score1, setupName, sizeSteps, smRows, snipeCell, swarm, worksSentence } from "./deskV2Data";
import { sizeParts } from "@/lib/deskData";

const IPO = { id: "IPO_SHALLOW_NARROW", label: "IPO shallow-narrow base", tonight_count: 0, by_mood: {
  sunny: { word: "PROMISING-IN-STATE", number: "ADR lift vs random at D20 +1.12 (n 93, CI +0.38 to +1.95)", n: 93 },
  bumpy: { word: "PROMISING-IN-STATE", number: "ADR lift vs random at D20 +0.62 (n 159, CI +0.16 to +1.11)", n: 159 },
  stormy: { word: "UNTESTED", number: "ADR lift vs random at D20 +1.08 (n 24, CI -0.15 to +2.16)", n: 24 } } };
const EP = { id: "EP_8_12_GAP", label: "EP gap 8-12%", tonight_count: 4, by_mood: {
  bumpy: { word: "UNTESTED", number: "lift +1.38 (n 56, CI +0.39 to +2.35) - not past the multiple-testing check (q=0.16)", n: 56 },
  stormy: { word: "UNTESTED", number: "insufficient: n 7 (need 20)", n: 7, insufficient: true } } };
const WASH = { id: "WASHOUT", label: "Washout dip", tonight_count: null as unknown as number, by_mood: { bumpy: { word: "UNTESTED", number: "insufficient: n 0", n: 0, insufficient: true } } };
const SNIPE = { bumpy: { last40: { n: 40, sessions: 5, meanR: -0.35, ci95: [-0.525, -0.092] as [number, number], from: "2026-10-16", to: "2026-11-03" } } };

describe("desk v2: lane x mood cells", () => {
  it("draws EP bumpy (n 56, 'lift +x' phrasing) in ink with the 'Being tested' verdict (review F2)", () => {
    const c = laneCell(EP, "bumpy");
    expect(c.drawn).toBe(true);
    expect([c.mean, c.lo, c.hi]).toEqual([1.38, 0.39, 2.35]);
    expect(c.verdict).toBe("Being tested in bumpy markets");
    expect(c.tone).toBe("ink");
  });
  it("green only with the Works verdict; below 20 never drawn", () => {
    expect(laneCell(IPO, "bumpy").tone).toBe("up");
    expect(laneCell(IPO, "stormy").tone).toBe("ink");
    const few = laneCell(EP, "stormy");
    expect(few.drawn).toBe(false);
    expect(few.verdict).toBe("Not enough proof yet in stormy markets");
  });
  it("dip-buy cell: last 40 trades, rust when the range is wholly below 0, hover names trades and sessions (review F8)", () => {
    const c = snipeCell(SNIPE, "bumpy");
    expect(c.tone).toBe("down");
    expect(c.verdict).toBe("Not working in bumpy markets");
    expect(c.hover).toContain("last 40 trades in bumpy markets (5 sessions, 16 Oct–3 Nov)");
    expect(snipeCell(SNIPE, "sunny").drawn).toBe(false);
  });
  it("rows: drawn when tonight's n >= 20, works first, losing last; the rest fold into the thin list", () => {
    const { drawn, thin } = smRows([EP, IPO, WASH], SNIPE, "bumpy");
    expect(drawn.map((r) => r.id)).toEqual(["IPO_SHALLOW_NARROW", "EP_8_12_GAP", "LEADER_PULLBACK"]);
    expect(thin.map((r) => r.id)).toEqual(["WASHOUT"]);
    expect(thin[0]!.tonight).toBeNull();
    expect(worksSentence(drawn, thin)).toBe("New listings work; leaders bought on a dip lose; the other 2 are unproven.");
  });
  it("zero sits in the middle of every cell; values clip at the span", () => {
    expect(cellX(0, "lift")).toBe(50);
    expect(cellX(5, "lift")).toBe(100);
    expect(cellX(-1, "R")).toBe(0);
  });
});

describe("desk v2: ready names", () => {
  const stocks = { A: { th: "T", graded: { score_0_100: 58.84 } }, B: { graded: { score_0_100: 63.4 } }, C: { graded: { score_0_100: 90 } }, D: { graded: null } };
  it("ranks only readyAll names by report card (review F1)", () => {
    const r = readyRanked(["A", "B", "D"], stocks, new Set(["A"]));
    expect(r.map((x) => [x.s, x.rank, x.bigBuyer])).toEqual([["B", 1, false], ["A", 2, true]]);
  });
  it("one decimal, never rounded up (review F11)", () => {
    expect(score1(58.84)).toBe("58.8");
    expect(score1(58.89)).toBe("58.8");
  });
  it("swarm fits the box: no dot above the box height (review F5)", () => {
    const all = Array.from({ length: 40 }, (_, i) => ({ s: `S${i}`, score: 50.5, big: false }));
    const { dots, maxBin } = swarm(all, new Set(["S3"]), 48);
    expect(maxBin).toBe(40);
    expect(Math.max(...dots.map((d) => d.y + d.size))).toBeLessThanOrEqual(48);
    expect(dots.find((d) => d.s === "S3")!.y).toBe(0);
  });
});

describe("desk v2: size, odds, room", () => {
  it("waterfall labels are the running size (review F14)", () => {
    const st = sizeSteps(sizeParts(0.5, "EXPERIMENTAL", { active: false, strikeMultiplier: 1 }), "EXPERIMENTAL", null, "bumpy");
    expect(st.map((s) => s.run)).toEqual([2, 1, 0.25, 0.25]);
    expect(st[2]!.word).toBe("being tested ¼");
  });
  it("odds: all null -> any false (one grey line, review F4)", () => {
    expect(oddsView({ median_run_sessions: null, p_holds: null }).any).toBe(false);
    expect(oddsView({ median_run_sessions: 4, p_holds: { "5": 0.5 } }).dots[0]!.p).toBe(0.5);
  });
  it("room: caps and four limits from positions_copilot", () => {
    const r = roomView({ guardrails: { trade_caps: { today: { count: 1, cap: 4 } } }, limits: { pnl: { day: { pct: -1, limit_pct: -4, used_fraction: -0.25 }, account: { drawdown_pct: 0, limit_pct: -25, used_fraction: 0 } } } });
    expect(r.today).toEqual({ count: 1, cap: 4 });
    expect(r.limits.map((l) => [l.label, l.used])).toEqual([["day", 0.25], ["from peak", 0]]);
  });
  it("setup code -> plain name from setupTypeEdge", () => {
    expect(setupName("MA_PULLBACK", [{ setupType: "MA_PULLBACK", name: "Pullback to the 10/20-day line" }])).toBe("pullback to the 10/20-day line");
    expect(setupName("X", [])).toBe("setup");
  });
});
