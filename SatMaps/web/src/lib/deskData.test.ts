import { describe, expect, it } from "vitest";
import { barTone, buildRibbon, candidates, displayLabel, exitLine, laneRow, orderText, parseMeanCi, sizeParts, snipeRow, tierHeadline } from "./deskData";

describe("desk: mood words", () => {
  it("prints both tiers from the state fields", () => {
    expect(tierHeadline("CHOPPY", "small")).toBe("Mood: bumpy for small and mid caps (choppy)");
    expect(tierHeadline("EXPANDING", "large")).toBe("large caps sunny (expanding)");
    expect(tierHeadline(null, "small")).toBe("Mood: not read for small and mid caps (not read)");
  });
});

describe("desk: ribbon", () => {
  const sessions = {
    "2026-11-02": { mood: "bumpy", router: "CHOPPY", phase: "BOUNCE" },
    "2026-11-03": { mood: "bumpy", router: "CHOPPY", phase: "BOUNCE" },
    "2026-11-04": { mood: "sunny", router: "EXPANDING", phase: "TREND" },
    "2026-11-05": { mood: null, router: null, phase: "UNKNOWN" },
    "2026-11-06": { mood: null, router: null, phase: "BOUNCE" },
  };
  it("takes the last sessions with a mood, tonight at the right edge, outlined", () => {
    const cells = buildRibbon(sessions, "2026-11-06", 3, { mood: "sunny", router: "EXPANDING", phase: "BOUNCE" });
    expect(cells.map((c) => c.date)).toEqual(["2026-11-03", "2026-11-04", "2026-11-06"]);
    expect(cells[cells.length - 1]!.today).toBe(true);
  });
  it("marks a transition tick where the router state changes", () => {
    const cells = buildRibbon(sessions, "2026-11-06", 3, { mood: "sunny", router: "EXPANDING", phase: "BOUNCE" });
    expect(cells[1]!.tick).toBe(true);
    expect(cells[0]!.tick).toBe(false);
  });
});

describe("desk: lanes by mood", () => {
  it("reads n and the mean from fields and text; CI parsed from the text", () => {
    const p = parseMeanCi("ADR lift vs random at D20 +0.62 (n 159, CI +0.16 to +1.11, asof 2026-11-03, mood bumpy)");
    expect(p).toEqual({ mean: 0.62, lo: 0.16, hi: 1.11 });
    expect(parseMeanCi("ADR lift vs random at D20 −0.35 (n 9, CI −0.35 to +0.1)").lo).toBe(-0.35);
  });
  it("is grey below n 20 and never green or rust", () => {
    const r = laneRow({ id: "X", label: "X", tonight_count: 0, by_mood: { bumpy: { n: 7, insufficient: true, number: "insufficient: n 7 (need 20), asof 2026-11-03" } } }, "bumpy");
    expect(r!.state).toBe("grey");
    expect(r!.mean).toBeNull();
  });
  it("green only when CI low > 0, rust only when CI high < 0", () => {
    const up = laneRow({ id: "U", label: "U", tonight_count: 1, by_mood: { bumpy: { n: 40, number: "x D20 +0.5 (n 40, CI +0.1 to +0.9)" } } }, "bumpy")!;
    const dn = laneRow({ id: "D", label: "D", tonight_count: 1, by_mood: { bumpy: { n: 40, number: "x D20 -0.5 (n 40, CI -0.9 to -0.1)" } } }, "bumpy")!;
    const mid = laneRow({ id: "M", label: "M", tonight_count: 1, by_mood: { bumpy: { n: 40, number: "x D20 +0.5 (n 40, CI -0.1 to +0.9)" } } }, "bumpy")!;
    expect(barTone(up)).toBe("up");
    expect(barTone(dn)).toBe("down");
    expect(barTone(mid)).toBe("ink");
  });
  it("returns null when by_mood is absent for the mood (the block then shows one grey line)", () => {
    expect(laneRow({ id: "X", label: "X", tonight_count: 0 }, "bumpy")).toBeNull();
  });
  it("snipe ledger row uses meanR and ci95 fields", () => {
    const r = snipeRow({ bumpy: { last40: { n: 40, meanR: -0.2, ci95: [-0.5, 0.1], insufficient: false } } }, "bumpy")!;
    expect(r.state).toBe("proof");
    expect(r.unit).toBe("R");
    expect([r.mean, r.lo, r.hi]).toEqual([-0.2, -0.5, 0.1]);
  });
  it("displayLabel renames the presence lane in plain words", () => {
    expect(displayLabel("Presence / unusual buying")).toBe("Unusual buying");
  });
});

describe("desk: candidates and size", () => {
  it("ranks graded names and flags big buyers", () => {
    const c = candidates({ A: { th: "T1", graded: { score_0_100: 40 } }, B: { th: "T2", graded: { score_0_100: 70 } }, C: { graded: null } }, new Set(["A"]));
    expect(c.map((x) => x.s)).toEqual(["B", "A"]);
    expect(c[1]!.bigBuyer).toBe(true);
  });
  it("size is base x mood x pilot x brake; pilot cut for an unproven lane", () => {
    const p = sizeParts(0.5, "EXPERIMENTAL", { active: false, strikeMultiplier: 1 });
    expect(p.size).toBeCloseTo(0.25, 10);
    expect(sizeParts(1, "PROVEN", { active: true, strikeMultiplier: 0.5 }).size).toBeCloseTo(1, 10);
  });
  it("order text names the top candidate and the size", () => {
    expect(orderText({ s: "PTCIL", setupType: "MA_PULLBACK", pivot: 24480, stop: 23455, rr: 1.57 }, 0.25)).toContain("Buy PTCIL above 24480, stop 23455, 0.25% of capital");
    expect(orderText(undefined, 0.25)).toBe("No candidate on the desk board tonight.");
  });
});

describe("desk: exit lines", () => {
  it("washout reads the exit from lanes.py; others say not in any payload", () => {
    expect(exitLine({ id: "WASHOUT", label: "Washout dip", tonight_count: 5 })).toContain("exit X5, trailing (web/tools/lanes.py:124)");
    expect(exitLine({ id: "EP_8_12_GAP", label: "EP gap 8-12%", tonight_count: 3 })).toContain("exit rule: not in any payload");
  });
});
