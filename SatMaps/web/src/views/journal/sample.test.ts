/* The synthetic sample (sample/journal_sample.json, invented trades laid against real closes in public/data/bars) reads as the three states
   the verifier and the captures use: leaking, past your exit, on plan. */
import { describe, expect, it } from "vitest";
import { analyse, emptyJournal, readWindow, type Journal, type Prices } from "./model";
import { sampleJournal, SAMPLE_FIXTURES } from "./sample";

const nodeFs = "node:fs", nodeUrl = "node:url";
const { readFileSync, existsSync } = (await import(/* @vite-ignore */ nodeFs)) as { readFileSync: (p: string, enc: "utf8") => string; existsSync: (p: string) => boolean };
const { fileURLToPath } = (await import(/* @vite-ignore */ nodeUrl)) as { fileURLToPath: (u: URL) => string };
const prices = (j: Journal): Prices => {
  const out: Prices = {};
  for (const s of new Set(j.fills.map((f) => f.symbol))) {
    const p = fileURLToPath(new URL(`../../../public/data/bars/${s}.json`, import.meta.url)); if (!existsSync(p)) continue;
    const b = JSON.parse(readFileSync(p, "utf8")) as { d: string[]; o: number[]; h: number[]; l: number[]; c: number[] };
    out[s] = b.d.map((t, i) => ({ t, o: b.o[i]!, h: b.h[i]!, l: b.l[i]!, c: b.c[i]! }));
  }
  return out;
};

describe("the synthetic sample", () => {
  it("is marked synthetic and has the three fixtures", () => { expect(SAMPLE_FIXTURES).toEqual(["leaking", "late", "onplan"]); });
  it("leaking: selling late cost the most; every plan matched or not taken; one orphan sell and one No plan trade in the tray", () => {
    const j = sampleJournal("leaking"), a = analyse(j, prices(j)), w = readWindow(a, "4w");
    expect(w.word).toBe("Leaking"); expect(w.hero[0]!.kind).toBe("exit"); expect(w.past).toHaveLength(0);
    expect(a.tray.map((t) => [t.kind, t.fill.symbol])).toEqual([["orphan", "CUPID"], ["noplan", "SUNTV"]]);
    expect(a.trades.filter((t) => t.exit?.gap)).toHaveLength(1); expect(a.trades.some((t) => t.entry?.aboveMax)).toBe(true); expect(a.trades.some((t) => t.size?.micro)).toBe(true);
    expect(a.plans.find((p) => p.plan.symbol === "WIPRO")!.status).toBe("not taken");
    expect(readWindow(a, "all").trades.length).toBeGreaterThan(w.trades.length);
  });
  it("late: an open trade past its exit price sets the word", () => { const j = sampleJournal("late"), w = readWindow(analyse(j, prices(j)), "4w"); expect(w.word).toBe("Past your exit"); expect(w.say).toMatch(/^PNGJL is \d+ sessions past the exit price you wrote/); });
  it("on plan", () => { const j = sampleJournal("onplan"), w = readWindow(analyse(j, prices(j)), "4w"); expect(w.word).toBe("On plan"); expect(w.say).toBe("All 3 trades in the last 4 weeks kept to their plans."); });
  it("an empty store", () => expect(readWindow(analyse(emptyJournal(), {}, "2026-11-23"), "4w").word).toBe("No trades"));
});
