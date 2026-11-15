/* Tolerance of the wave-3 pieces (16 Nov 2026, attr-satmaps-cloud-screens-wave3-20261116-099): the MBI-EM card, the activity-surges card,
   the sizing table, the row chips with the tool readings, the backdrop line and the weekly-base label. Same harness as fresh.test.tsx:
   React's useState returns the injected file state wherever the initial state is undefined (the loading slot of each loader). */
import { beforeEach, describe, expect, it, vi } from "vitest";
import { renderToStaticMarkup } from "react-dom/server";
import type { ReactElement } from "react";

let injected: unknown = undefined;
vi.mock("react", async (orig) => {
  const R = await orig<typeof import("react")>();
  const useState = ((init?: unknown) => { const v = typeof init === "function" ? (init as () => unknown)() : init; return [v === undefined ? injected : v, () => {}]; }) as unknown as typeof R.useState;
  return { ...R, default: { ...R, useState }, useState };
});
const F = await import("./FreshCards");
const W = await import("./WeeklyBase");
const render = (el: ReactElement, state: unknown) => { injected = state; return renderToStaticMarkup(el); };

const CARDS: [string, () => ReactElement][] = [
  ["mbi", () => <F.MbiCard />], ["surges", () => <F.SurgesCard />], ["sizing", () => <F.SizingTable sym="ABC" el="X" />],
  ["chips-row", () => <F.AxisChips sym="ABC" />], ["chips-more", () => <F.AxisChips sym="ABC" mode="more" />],
  ["backdrop-line", () => <F.AxisBackdrop sym="ABC" line />], ["backdrop-full", () => <F.AxisBackdrop sym="ABC" line full />],
  ["panel", () => <F.AxesPanel sym="ABC" />], ["axes", () => <F.MarketAxesCard />], ["wbase", () => <W.WeeklyBaseLabel sym="ABC" />],
];
const PARTIAL: unknown[] = [
  { market: {} }, { stocks: {} }, { market: { mbi: {} } }, { market: { mbi: { components: { R20: {}, "4.5R": { value: "x" } } }, mbi_history: [["x"], null, 5, "2026"] } },
  { market: { mbi: { state: "GREEN", score: 3, warning_day: true, components: { R20: { value: 80, colour: "green" }, pct_above_10ema: { value: 5, colour: "orange" } } }, mbi_history: [["2026-11-12", "RED", -3, true], ["2026-11-13", "GREEN", 3, false]] } },
  { stocks: { ABC: { reactor_surge: true, reactor: "x" }, B: null } }, { stocks: { ABC: { vs_market: 1, vs_market_chg20: -1, reactor_surge: true, reactor: 6.2, reactor_dir: "A" }, D: { reactor_surge: true, reactor: 5.5, reactor_dir: "D" }, E: { reactor_surge: true, reactor: 5.1 } } },
  { rows: { ABC: {} } }, { rows: { ABC: { base: { label: "UP_BASE" }, backdrop: { sentence: "A sentence." }, sizing: { profiles: { P: [1, 2, 3, "risk"] } } } }, _meta: { session: "2026-11-13" } },
  { rows: { ABC: { base: { label: null } } } }, { history: { date: "x" } }, { rows: [] },
];
describe("wave-3 pieces tolerate missing and older-shaped payloads", () => {
  beforeEach(() => { injected = undefined; });
  for (const [name, mk] of CARDS) it(`${name}: loading, missing, empty and every partial shape render without throwing`, () => {
    expect(() => render(mk(), undefined)).not.toThrow(); expect(() => render(mk(), null)).not.toThrow(); expect(() => render(mk(), {})).not.toThrow();
    for (const s of PARTIAL) expect(() => render(mk(), s), JSON.stringify(s)).not.toThrow();
  });
  it("a missing tool-signals file says 'Not built yet' with the file name", () => {
    expect(render(<F.MbiCard />, null)).toContain("Not built yet (tool_signals_daily.json");
    expect(render(<F.SurgesCard />, null)).toContain("Not built yet (tool_signals_daily.json)");
  });
  it("MBI card: state word, warning flag and seven gauges; no verdict word", () => {
    const h = render(<F.MbiCard />, PARTIAL[4]);
    expect(h).toContain("Green"); expect(h).toContain("Warning day: 3 or more red readings"); expect((h.match(/class="fz-mg"/g) ?? []).length).toBe(7);
    expect(h).not.toMatch(/\bedge\b|\bproven\b|\bworks\b/i);
  });
  it("surges card: split by direction, sorted by score", () => {
    const h = render(<F.SurgesCard />, PARTIAL[6]);
    expect(h).toContain("3 stocks, 1 closed above"); expect(h).toContain("direction not read");
  });
  it("sizing table: a stock outside stock_axes says so instead of a blank table", () => {
    expect(render(<F.SizingTable sym="ZZZ" el="X" />, { rows: {} })).toContain("ZZZ is not in stock_axes.json");
  });
  it("weekly base label: up-base with its date; no pair says so", () => {
    expect(render(<W.WeeklyBaseLabel sym="ABC" />, PARTIAL[8])).toContain("up-base"); expect(render(<W.WeeklyBaseLabel sym="ABC" />, PARTIAL[8])).toContain("13 Nov");
    expect(render(<W.WeeklyBaseLabel sym="ABC" />, PARTIAL[9])).toContain("no base pair");
  });
});

describe("pure helpers", () => {
  it("toolChips: pace chip from vs_market with the 20-session arrow, surge chip only on a surge", () => {
    expect(F.toolChips(undefined)).toEqual([]); expect(F.toolChips({})).toEqual([]);
    const c = F.toolChips({ vs_market: 0.5, vs_market_chg20: 0.4, reactor: 3, reactor_surge: false });
    expect(c.map((x) => x.axis)).toEqual(["mswing"]); expect(c[0]!.text).toBe("moves faster than the market ▲");
    const d = F.toolChips({ vs_market: -0.2, vs_market_chg20: -0.1, reactor: 6.04, reactor_surge: true, reactor_dir: "D" });
    expect(d.map((x) => x.text)).toEqual(["moves slower than the market ▼", "activity surge 6.0 · distribution"]);
    for (const x of [...c, ...d]) expect(`${x.text} ${x.title}`).not.toMatch(/\bedge\b|\bproven\b|\bworks\b/i);
  });
  it("rowChips: at most six visible in the fixed order; volatility and cost go to the hover", () => {
    const all = F.axisChips({ rs_velocity: { word: "rising" }, base: { label: "UP_BASE" }, garch: { status: "ok", word: "normal" }, stop_trust: { word: "coin-flip", hit_within_3_pct: 50 }, dvwap120: { close_vs_pct: -2 }, backdrop: { layers: { L4: "X leading" } } },
      { vs_market: 1, reactor: 7, reactor_surge: true, reactor_dir: "A" });
    const { shown, hidden } = F.rowChips(all);
    expect(shown.map((c) => c.axis)).toEqual(["rs", "base", "stop", "group", "mswing", "reactor"]);
    expect(hidden.map((c) => c.axis)).toEqual(["vol", "cost"]);
    expect(F.rowChips([]).shown).toEqual([]);
  });
  it("zoneAt: the manual's edges", () => {
    const z = F.MBI_PARTS.find((p) => p.k === "pct_above_10ema")!.zones;
    expect(F.zoneAt(z, 5)).toBe("orange"); expect(F.zoneAt(z, 12)).toBe("green"); expect(F.zoneAt(z, 70)).toBe("white");
    const r = F.MBI_PARTS.find((p) => p.k === "4.5R")!.zones;
    expect(F.zoneAt(r, 20)).toBe("red"); expect(F.zoneAt(r, 125)).toBe("white"); expect(F.zoneAt(r, 250)).toBe("green"); expect(F.zoneAt(r, 900)).toBe("orange");
  });
  it("zoneAt: an edge market.py tests with '>' belongs to the zone below (R20 75, R50 85, 4.5R 400; 10 / 15 for the 10-day oversold zones)", () => {
    const z = (k: string) => F.MBI_PARTS.find((p) => p.k === k)!.zones;
    expect(F.zoneAt(z("R20"), 75)).toBe("white"); expect(F.zoneAt(z("R20"), 75.01)).toBe("green"); expect(F.zoneAt(z("R20"), 50)).toBe("white"); expect(F.zoneAt(z("R20"), 49.99)).toBe("red");
    expect(F.zoneAt(z("R50"), 85)).toBe("white"); expect(F.zoneAt(z("R50"), 60)).toBe("white"); expect(F.zoneAt(z("4.5R"), 400)).toBe("green"); expect(F.zoneAt(z("4.5R"), 200)).toBe("green");
    expect(F.zoneAt(z("pct_above_10ema"), 10)).toBe("green"); expect(F.zoneAt(z("pct_above_10ema"), 15)).toBe("white");
  });
  it("backdrop face: the group part only, at most 90 characters; market and older readings split off", () => {
    const s = "Market choppy (5 sessions); its group Cables - Electricals lagging (91 of 97, -9.3% in 20 sessions). Older readings (8 Nov): yields falling, nerves high.";
    const P = F.splitBackdrop(s);
    expect(P.market).toBe("Market choppy (5 sessions)"); expect(P.older).toBe("Older readings (8 Nov): yields falling, nerves high.");
    expect(F.groupFace(P.group)).toBe("Group Cables - Electricals lagging: 91st of 97, −9.3% in 20 sessions");
    expect(F.splitBackdrop("Market choppy (5 sessions). Older readings (8 Nov): x.")).toEqual({ market: "Market choppy (5 sessions)", group: null, older: "Older readings (8 Nov): x." });
    const long = F.groupFace("its group Other Electrical Equipment And Very Long Sub-Industry Name For Testing Purposes leading (12 of 97, +0.0% in 20 sessions)")!;
    expect(long.length).toBeLessThanOrEqual(F.FACE_MAX); expect(long).toMatch(/… leading: 12th of 97, 0\.0% in 20 sessions$/);
    expect(F.groupFace("its group X middle (2 of 3, +1.25% in 20 sessions)")).toBe("Group X middle: 2nd of 3, +1.3% in 20 sessions"); expect(F.groupFace(null)).toBeNull();
  });
  it("holdSentence: the diagonal of the next-session table for the current state", () => {
    expect(F.holdSentence(undefined)).toBeNull(); expect(F.holdSentence({ state: "choppy" })).toBeNull();
    expect(F.holdSentence({ current_run: { state: "choppy", sessions: 5 }, next_session: { choppy: { from_count: 146, to: { choppy: { count: 120, p: 0.8219 } } } } }))
      .toBe("Choppy has held 5 sessions; stayed the same next session 82 of 100 times.");
  });
});
