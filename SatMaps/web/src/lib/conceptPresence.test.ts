import { describe, expect, it } from "vitest";
import { buildWheel, callOf, isAvoid, wheelState } from "./conceptPresence";
import type { Presence, PresRow } from "./presence";

const row = (s: string, tier: string, over: Partial<PresRow> = {}) =>
  ({
    s, tier, score: 0.6, rank: 1, exceptions: [], exceptionCount: 3, chips: [], retPct: 2.5, adrPct: 4, mdvtCr: 3.1, plain: `${s} plain`,
    footprintClass: "ACCUMULATION", direction: "confirmed", parts: { catalystWindow: "results in 3 sessions" },
    dimensions: { V: 1, A: 0.5, G: 0.2, C: 0, F: 0.8, P: 0.4 }, entry: { level: 101.5 }, stop: { level: 98 }, ...over,
  }) as unknown as PresRow;

const P = {
  session: "2026-10-30",
  rows: [
    row("ALPHA", "IGNITED"),
    row("BETA", "PRESENT"),
    row("GAMMA", "BUILDING"),
    row("DELTA", "NOISE", { footprintClass: "DISTRIBUTION", retPct: -4 }),
    row("NOIND", "PRESENT"),
  ],
  counts: { BUILDING: 1 },
} as unknown as Presence;

const IND = new Map<string, string | null>([["ALPHA", "Pharma"], ["BETA", "Pharma"], ["GAMMA", "Power"], ["DELTA", "Banks"], ["NOIND", null]]);
const DR = {
  ALPHA: { actionable: { value: false }, maturity: "CONTRADICTED", lifecycle_state: "ARMED" },
  BETA: { actionable: { value: true }, maturity: "UNTESTED", lifecycle_state: "WATCH" },
} as Record<string, { actionable: { value: boolean }; maturity: string; lifecycle_state: string }>;
const dr = (s: string) => DR[s] as never;

describe("concept 4 adapter: the call word", () => {
  it("Ready to buy only when actionable and not contradicted", () => {
    expect(callOf(true, "UNTESTED", false)).toBe("WATCH");
    expect(callOf(true, "CONTRADICTED", false)).toBe("WATCH");
    expect(callOf(false, "UNTESTED", true)).toBe("AVOID");
    expect(callOf(false, null, false)).toBe("WATCH");
  });

  it("distribution footprint or noise tier is avoid", () => {
    expect(isAvoid("PRESENT", "DISTRIBUTION")).toBe(true);
    expect(isAvoid("NOISE", "ACCUMULATION")).toBe(true);
    expect(isAvoid("IGNITED", "ACCUMULATION")).toBe(false);
  });
});

describe("concept 4 adapter: wheel items", () => {
  it("hides building names until the Building toggle is on, and says so", () => {
    const off = buildWheel(P, dr, IND, false);
    expect(off.items.map((i) => i.s)).not.toContain("GAMMA");
    expect(off.missing.some((m) => m.includes("1 building names hidden"))).toBe(true);
    const on = buildWheel(P, dr, IND, true);
    expect(on.items.map((i) => i.s)).toContain("GAMMA");
  });

  it("names without an industry are left off the wheel and counted in the calm line", () => {
    const m = buildWheel(P, dr, IND, true);
    expect(m.items.map((i) => i.s)).not.toContain("NOIND");
    expect(m.noIndustry).toBe(1);
    expect(m.missing.some((x) => x.startsWith("industry missing for 1 names"))).toBe(true);
  });

  it("reads the decision record for the call word, lifecycle and the next-session levels", () => {
    const m = buildWheel(P, dr, IND, true);
    const alpha = m.all.find((i) => i.s === "ALPHA")!;
    const beta = m.all.find((i) => i.s === "BETA")!;
    expect(alpha.call).toBe("WATCH");
    expect(alpha.life).toBe("ARMED");
    expect(beta.call).toBe("WATCH");
    expect(m.ready).toBe(0);
    expect(alpha.entry).toBe(101.5);
    expect(alpha.stop).toBe(98);
    expect(alpha.dims?.V).toBe(1);
  });

  it("counts the selling names and the tiers for the centre of the wheel", () => {
    const m = buildWheel(P, dr, IND, true);
    expect(m.selling).toBe(1);
    expect(m.ignited).toBe(1);
    expect(m.present).toBe(2);
  });

  it("a missing decision record is named, not invented", () => {
    const m = buildWheel(P, () => undefined, IND, true);
    expect(m.ready).toBe(0);
    expect(m.missing.some((x) => x.startsWith("decision records: missing"))).toBe(true);
  });
});

describe("wheel states: a failed fetch is an error, a pending one is loading, a loaded file is ready", () => {
  it("a fetch failure yields the error state, never an endless loading", () => {
    expect(wheelState({ P: null, failed: true, err: null, model: null })).toBe("error");
    expect(wheelState({ P: null, failed: false, err: "HTTP 500", model: null })).toBe("error");
  });

  it("a pending fetch is loading, and a loaded fixture resolves to ready with rows", () => {
    expect(wheelState({ P: null, failed: false, err: null, model: null })).toBe("loading");
    const model = buildWheel(P, dr, IND, true);
    expect(wheelState({ P, failed: false, err: null, model })).toBe("ready");
    expect(model.all.length).toBe(5);
  });
});
