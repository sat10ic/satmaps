// SETUPS v2 data layer (9 Nov 2026): each face number pinned to its payload field.
import { describe, expect, it } from "vitest";
import { actionFace, coachRows, funnelSteps, ledgerView, ruler, swarm, triggerDots, weakFace, TRIG_MAX } from "./setupsV2Data";

describe("funnel", () => {
  it("keeps the five payload counts in order and shares of all names", () => {
    const f = funnelSteps({ names: 1118, cohorts: 128, atTrigger: 29, ready: 17, desk: 8, almost: 20, nearMiss: 0 });
    expect(f.map((s) => s.n)).toEqual([1118, 128, 29, 17, 8]);
    expect(f[0]!.share).toBe(1);
    expect(f[4]!.share).toBeCloseTo(8 / 1118);
    expect(f[2]!.hover).toContain("20 more are almost there");
  });
  it("prints a missing step as null, never zero", () => {
    expect(funnelSteps({ names: 10, cohorts: null, atTrigger: 3, ready: undefined, desk: 0 })[1]!.n).toBeNull();
  });
});

describe("report card", () => {
  it("bins every graded stock once and marks the desk", () => {
    const st = { A: { graded: { score_0_100: 63.4 } }, B: { graded: { score_0_100: 62.9 } }, C: { graded: null }, D: { graded: { score_0_100: 100 } } };
    const sw = swarm(st, new Set(["A"]));
    expect(sw.n).toBe(3);
    const all = [...sw.bins.values()].flat();
    expect(all.filter((d) => d.desk).map((d) => d.s)).toEqual(["A"]);
    expect(sw.bins.get(62)!.length).toBe(2);
    expect(sw.bins.get(98)!.map((d) => d.s)).toEqual(["D"]);
  });
  it("names the weakest sub-score in face words, only when weak", () => {
    expect(weakFace({ base: 0.76, nature: 1, readiness: 0.65, presence: 0, presence_state: "absent_from_presence_list" })).toBe("big buyers: not tracked");
    expect(weakFace({ base: 0, nature: 1, readiness: 0.5, presence: 0.3 })).toBe("base: weak");
    expect(weakFace({ base: 0.9, nature: 0.9, readiness: 0.9, presence: 0.9 })).toBeNull();
    expect(weakFace(null)).toBeNull();
  });
  it("places the ruler marks on the row's own scale with buy between stop and sell", () => {
    const r = ruler({ stop: 14.61, px: 15.84, buy: 16.02, mother: 20.1, sell: 20.1 })!;
    expect(r.x(14.61)).toBeLessThan(r.x(16.02));
    expect(r.x(16.02)).toBeLessThan(r.x(20.1));
    expect(r.marks.map((m) => m.k)).toEqual(["stop", "px", "buy", "mother", "sell"]);
    expect(ruler({ stop: null, px: 1, buy: 2, mother: null, sell: null })).toBeNull();
  });
  it("shortens the style words without changing them", () => {
    expect(actionFace("wait for the price to come back to the trigger and buy there with a limit order (valid 3 sessions)")).toBe("Buy only at the trigger, limit order, 3 sessions");
    expect(actionFace(null)).toMatch(/No buy style/);
  });
});

describe("coaches in this mood", () => {
  const lanes = [
    { id: "IPO_SHALLOW_NARROW", label: "IPO shallow-narrow base", by_mood: { bumpy: { word: "PROMISING-IN-STATE", number: "ADR lift vs random at D20 +0.62 (n 159, CI +0.16 to +1.11, asof 2026-11-03, mood bumpy), FDR q=0.08", n: 159, asof: "2026-11-03", insufficient: false } } },
    { id: "EP_8_12_GAP", label: "EP gap 8-12%", by_mood: { bumpy: { word: "UNTESTED", number: "lift +1.38 (n 56, CI +0.39 to +2.35) - not past the multiple-testing check (q=0.16); asof 2026-11-03, mood bumpy", n: 56, insufficient: false } } },
    { id: "A1_PULLBACK_RECLAIM", label: "Pullback reclaim (21/50 MA)", by_mood: { bumpy: { word: "UNTESTED", number: "insufficient: n 0 (need 20)", n: 0, insufficient: true } } },
  ];
  const teach = { setups: [{ setup_id: "MANAS_MA_PULLBACK", teacher: "MANAS" }, { setup_id: "MANAS_SVRO", teacher: "MANAS" }, { setup_id: "UMANG_RECURSION", teacher: "UMANG" }], diagnostics: { MANAS_MA_PULLBACK: { fired: 93 }, MANAS_SVRO: { fired: 0 }, UMANG_RECURSION: { fired: 188 } } };
  const rows = coachRows(lanes, "bumpy", [{ s: "PTCIL", setupType: "MA_PULLBACK" }, { s: "NYKAA", setupType: "HVC_RECLAIM" }], teach, (k) => k.toLowerCase());
  it("gives each coach its lane's verdict with the mood, a bar only at 20+ cases", () => {
    const by = Object.fromEntries(rows.map((r) => [r.id, r]));
    expect(by.CHHIRAG!.verdict).toBe("Works in bumpy markets");
    expect(by.CHHIRAG!.cur!.mean).toBeCloseTo(0.62);
    expect(by.UMANG!.verdict).toBe("Being tested in bumpy markets");
    expect(by.UMANG!.cur!.mean).toBeCloseTo(1.38);
    expect(by.MANAS!.proof).toBe(false);
    expect(by.MANAS!.verdict).toBe("Not enough proof yet in bumpy markets");
    expect(by.SAKATA!.proof).toBe(false);
  });
  it("orders proof first, Works first, and counts the desk and fired checks per coach", () => {
    expect(rows.map((r) => r.id).slice(0, 2)).toEqual(["CHHIRAG", "UMANG"]);
    const m = rows.find((r) => r.id === "MANAS")!;
    expect(m.onDesk).toEqual(["PTCIL", "NYKAA"]);
    expect(m.firedTotal).toBe(93);
    expect(m.fired[0]!.name).toBe("ma_pullback");
    expect(m.checks).toBe(2);
  });
});

describe("past triggers and the paper ledger", () => {
  it("stacks triggers by result, counts stops and the +1 risk-unit share", () => {
    const t = triggerDots([{ s: "A", now: -1, stopped: true }, { s: "B", now: -1, stopped: true }, { s: "C", now: 1.2, stopped: false }, { s: "D", now: 8.4, stopped: false }, { s: "E", now: 0.1, stopped: false }]);
    expect(t.dots).toHaveLength(5);
    expect(t.stopped).toBe(2);
    expect(t.up1).toBe(2);
    expect(t.over).toBe(1);
    expect(t.median).toBe(0.1);
    expect(t.dots.find((d) => d.s === "D")!.col).toBe(t.cols - 1);
    expect(TRIG_MAX).toBe(4);
  });
  it("reads this mood from byMood last40 and all states from the lane total", () => {
    const ls = { byMood: { bumpy: { last40: { n: 40, sessions: 5, meanR: -0.35, ci95: [-0.525, -0.092] as [number, number], winPct: 25 } } }, byLane: { LEADER_PULLBACK: { all: { n: 3709, sessions: 265, meanR: -0.072, ci95: [-0.147, -0.003] as [number, number], winPct: 35.6 } } } };
    const m = ledgerView(ls, "bumpy", "mood")!;
    expect(m.n).toBe(40); expect(m.mean).toBe(-0.35); expect(m.label).toBe("in this state · last 5 sessions (40 trades)"); expect(m.proof).toBe(true);
    const a = ledgerView(ls, "bumpy", "all")!;
    expect(a.n).toBe(3709); expect(a.label).toContain("all states");
    expect(ledgerView(ls, "stormy", "mood")).toBeNull();
  });
});
