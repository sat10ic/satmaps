import { describe, expect, it } from "vitest";
import { moodVerdictWord, TONIGHT_V2_EXPLAIN } from "./plain";
import { actionLine, capBars, laneV2, lanesV2, ledgerIdOf, liftX, paperView, sizeStop } from "./tonightV2";

describe("moodVerdictWord (plain.ts, TONIGHT v2)", () => {
  it("carries the mood in every verdict", () => {
    expect(moodVerdictWord("PROMISING-IN-STATE", "bumpy", 159)).toBe("Works in bumpy markets");
    expect(moodVerdictWord("PROVEN", "sunny", 300)).toBe("Works in sunny markets");
    expect(moodVerdictWord("UNTESTED", "bumpy", 56)).toBe("Being tested in bumpy markets");
    expect(moodVerdictWord("CONTRADICTED", "stormy", 40)).toBe("Not working in stormy markets");
    expect(moodVerdictWord("ATTENTION-ONLY", "bumpy", 25)).toBe("Watch only in bumpy markets");
  });
  it("says Not enough proof yet when n < 20, whatever the study word", () => {
    expect(moodVerdictWord("PROMISING-IN-STATE", "bumpy", 19)).toBe("Not enough proof yet in bumpy markets");
    expect(moodVerdictWord("UNTESTED", "stormy", 0)).toBe("Not enough proof yet in stormy markets");
  });
  it("never says UNPROVEN is proven; unknown words and moods stay honest", () => {
    expect(moodVerdictWord("UNPROVEN", "bumpy", 30)).toBe("Not enough proof yet in bumpy markets");
    expect(moodVerdictWord(null, null, null)).toBe("Not enough proof yet");
    expect(moodVerdictWord("PROVEN", "CHOPPY", 400)).toBe("Works");
  });
  it("explainer line is one line with three terms", () => {
    expect(TONIGHT_V2_EXPLAIN.split(" · ")).toHaveLength(3);
    expect(TONIGHT_V2_EXPLAIN).not.toMatch(/\n/);
  });
});

describe("tonightV2 data", () => {
  it("size meter stops", () => {
    expect(sizeStop(0.5)).toBe(2);
    expect(sizeStop(1)).toBe(3);
    expect(sizeStop(0)).toBe(0);
    expect(sizeStop(0.375)).toBeCloseTo(1.5);
    expect(sizeStop(null)).toBeNull();
  });
  it("cap bars read decision_strip.state", () => {
    expect(capBars({ nifty_1m_pct: 10.74, smallcap_1m_pct: -2.97 })).toEqual([{ key: "large", label: "Large caps", pct: 10.74 }, { key: "small", label: "Small caps", pct: -2.97 }]);
    expect(capBars(null)).toEqual([]);
  });
  it("paper waffle shares 20 dots by count and never invents wins", () => {
    const v = paperView({ n_frozen: 208, n_open: 134, n_unresolvable: 74, net_r: { n: 0, winPct: null } })!;
    expect(v.dots).toHaveLength(20);
    expect(v.dots.filter((d) => d === "won" || d === "lost")).toHaveLength(0);
    expect(v.dots.filter((d) => d === "open")).toHaveLength(13);
    expect(v.dots.filter((d) => d === "void")).toHaveLength(7);
    expect(paperView({ n_frozen: 0 })).toBeNull();
    const w = paperView({ n_frozen: 20, n_unresolvable: 0, net_r: { n: 10, winPct: 0.6 } })!;
    expect(w.won).toBe(6); expect(w.lost).toBe(4); expect(w.open).toBe(10);
  });
  it("maps lanes to their ledgers", () => {
    expect(ledgerIdOf({ id: "A1_PULLBACK_RECLAIM", evidence_number: "" })).toBe("F17_LEADER_N10");
    expect(ledgerIdOf({ id: "X", evidence_number: "insufficient: n 0, lane FOO_BAR resolved fills 0" })).toBe("FOO_BAR");
    expect(ledgerIdOf({ id: "PRESENCE", evidence_number: "lane PRESENCE has no lane ledger block yet" })).toBe("PRESENCE");
  });
  const ipo = { id: "IPO_SHALLOW_NARROW", label: "IPO shallow-narrow base", tonight_count: 1, examples: ["SYMBIOTEC"], evidence_word: "PROMISING-IN-STATE",
    by_mood: { bumpy: { word: "PROMISING-IN-STATE", number: "ADR lift vs random at D20 +0.62 (n 159, CI +0.16 to +1.11, asof 2026-11-03, mood bumpy)", n: 159, insufficient: false, asof: "2026-11-03" } } };
  const wash = { id: "WASHOUT", label: "Washout dip", tonight_count: 5, examples: ["DEEPINDS"], evidence_word: "UNTESTED",
    by_mood: { bumpy: { word: "UNTESTED", number: "insufficient: n 0 (need 20)", n: 0, insufficient: true } } };
  it("a lane with 20+ cases draws a bar with its likely range; below 20 it does not", () => {
    const r = laneV2(ipo, "bumpy", {});
    expect(r).toMatchObject({ name: "New listings resting in a tight base", verdict: "Works in bumpy markets", works: true, proof: true, mean: 0.62, lo: 0.16, hi: 1.11, n: 159 });
    const g = laneV2(wash, "bumpy", { WASHOUT: { n_frozen: 24, n_open: 15, n_unresolvable: 9 } });
    expect(g).toMatchObject({ proof: false, mean: null, verdict: "Not enough proof yet in bumpy markets" });
    expect(g.paper?.dots).toHaveLength(20);
    const split = lanesV2([wash, ipo], "bumpy", {});
    expect(split.proof.map((x) => x.id)).toEqual(["IPO_SHALLOW_NARROW"]);
    expect(split.thin.map((x) => x.id)).toEqual(["WASHOUT"]);
  });
  it("reads the second lift phrasing (EP, bumpy) with its likely range", () => {
    const ep = { id: "EP_8_12_GAP", label: "EP gap 8-12%", tonight_count: 3, examples: ["VEDPOWER"], evidence_word: "UNTESTED",
      by_mood: { bumpy: { word: "UNTESTED", number: "lift +1.38 (n 56, CI +0.39 to +2.35) - not past the multiple-testing check (q=0.16); asof 2026-11-03, mood bumpy", n: 56, insufficient: false } } };
    expect(laneV2(ep, "bumpy", {})).toMatchObject({ proof: true, mean: 1.38, lo: 0.39, hi: 2.35, works: false, verdict: "Being tested in bumpy markets", paper: null });
    expect(lanesV2([ep, ipo], "bumpy", {}).proof.map((x) => x.id)).toEqual(["IPO_SHALLOW_NARROW", "EP_8_12_GAP"]);
  });
  it("lift axis and action line", () => {
    expect(liftX(-1)).toBe(0); expect(liftX(2.5)).toBe(100); expect(liftX(9)).toBe(100);
    expect(actionLine("favour liquid pullback reclaims; skip small-cap breakouts")).toBe("Favour liquid pullback reclaims; skip small-cap breakouts.");
    expect(actionLine(null)).toBe("No market read tonight: no new buys.");
  });
});
