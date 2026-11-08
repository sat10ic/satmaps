import { describe, expect, it } from "vitest";
import { shareWords, isSmallShare, heroSentence, netWords, riverModel, reasonLabel, shortName, windowPhrase, EXPLAINER_TODAY } from "./todayWords";

describe("TODAY share words (coherence rule 3: n under 5 is neutral)", () => {
  it("names the window and the count", () => {
    expect(shareWords(4, 7, "1D")).toBe("4 of 7 up today");
    expect(shareWords(3, 9, "1M")).toBe("3 of 9 up over 1 month");
  });
  it("says n too small under 5 stocks", () => {
    expect(isSmallShare(4)).toBe(true);
    expect(isSmallShare(5)).toBe(false);
    expect(shareWords(1, 3, "1D")).toBe("1 of 3 up today · n too small");
    expect(shareWords(0, 0, "1D")).toBe("no stocks measured");
  });
});

describe("TODAY hero sentence", () => {
  it("counts the emerging themes and names the leader with its window", () => {
    const h = heroSentence(13, { name: "Telecom - Cellular & Fixed line services", tw: 3.6, up: 4, n: 7 }, "1D");
    expect(h.text).toBe("13 themes are busier than usual and climbing the ranks. Telecom led today (+3.6%, 4 of 7 up).");
    expect(h.text.split(/\s+/).length).toBeLessThanOrEqual(18);
  });
  it("uses the no-theme sentence when nothing is emerging", () => {
    const h = heroSentence(0, { name: "Private Sector Bank", tw: 2.16, up: 13, n: 20 }, "1D");
    expect(h.text.startsWith("No theme is both busier than usual and climbing today.")).toBe(true);
    expect(h.text).toContain("Private Sector Bank led today");
  });
  it("flags a leader with under 5 stocks as n too small", () => {
    const h = heroSentence(1, { name: "Tiny Group", tw: 1.1, up: 1, n: 3 }, "1D");
    expect(h.text).toContain("n too small");
  });
  it("takes the short name before the first dash", () => {
    expect(shortName("Telecom - Cellular & Fixed line services")).toBe("Telecom");
    expect(shortName("Ceramics")).toBe("Ceramics");
  });
});

describe("TODAY facts, window and explainer", () => {
  it("states the breadth fact in words", () => {
    expect(netWords(-806)).toBe("806 more fell than rose");
    expect(netWords(12)).toBe("12 more rose than fell");
    expect(netWords(0)).toBe("rises and falls level");
  });
  it("names the window in words", () => {
    expect(windowPhrase("1D")).toBe("today");
    expect(windowPhrase("1M")).toBe("over 1 month");
  });
  it("defines the three terms in one line", () => {
    expect(EXPLAINER_TODAY).toContain("Money-weighted");
    expect(EXPLAINER_TODAY).toContain("Busier");
    expect(EXPLAINER_TODAY).toContain("Climbing");
  });
});

describe("TODAY theme river model", () => {
  it("stacks rises above and falls below the line, one band per theme", () => {
    const seq = (last: number) => Array.from({ length: 20 }, (_, i) => (i === 19 ? last : 0));
    const m = riverModel([{ name: "A", seq: seq(2) }, { name: "B", seq: seq(-1) }, { name: "C", seq: seq(3) }], 20);
    expect(m.bands).toHaveLength(3);
    expect(m.bands[0]!.up[19]).toBe(2);
    expect(m.bands[1]!.upBase[19]).toBe(2); // B has no rise, so its (empty) band sits on top of A
    expect(m.bands[2]!.upBase[19]).toBe(2);
    expect(m.bands[2]!.up[19]).toBe(5);
    expect(m.bands[1]!.dn[19]).toBe(1);
    expect(m.maxUp).toBe(5);
    expect(m.maxDn).toBe(1);
    expect(m.risen).toBe(2);
    expect(m.of).toBe(3);
  });
  it("treats missing sessions as zero", () => {
    const m = riverModel([{ name: "A", seq: [null, null] }], 20);
    expect(m.maxUp).toBe(0);
    expect(m.risen).toBe(0);
  });
});

describe("TODAY weak top-5 reason label (coherence rule 5)", () => {
  it("labels a top-5 row whose share is under half", () => {
    expect(reasonLabel(2, 7, 3)).toBe("ranked by return today; only 2 of 7 up today");
  });
  it("is silent for strong rows, rows below 5, and rows outside the top 5", () => {
    expect(reasonLabel(5, 7, 2)).toBeNull();
    expect(reasonLabel(1, 3, 2)).toBeNull();
    expect(reasonLabel(1, 7, 6)).toBeNull();
  });
});
