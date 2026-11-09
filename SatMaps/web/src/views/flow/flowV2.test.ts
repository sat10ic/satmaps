import { describe, expect, it } from "vitest";
import { buildCoil } from "@/lib/conceptCoil";
import { FLOW_V2_EXPLAIN, groupRows, heatFill, stackCounts, swarm, tx, dotKind, AXIS_MAX, specialFlag } from "./flowV2";
import type { Up20 } from "@/lib/up20";

/* Fixture: Pharma has 5 names (ranked), Autos 2 (small, folded). */
const setups = {
  flowCohortAsOf: "2026-11-08",
  flowCohort: [
    { s: "AAA", ind: "Pharma", rmvTrue: 8, rsPct: 97 },
    { s: "BBB", ind: "Pharma", rmvTrue: 12, rsPct: 60 },
    { s: "CCC", ind: "Pharma", rmvTrue: 20, rsPct: 90 },
    { s: "DDD", ind: "Pharma", rmvTrue: 40, rsPct: 50 },
    { s: "EEE", ind: "Pharma", rmvTrue: 55, rsPct: 80 },
    { s: "FFF", ind: "Autos", rmvTrue: 14, rsPct: 76 },
    { s: "GGG", ind: "Autos", rmvTrue: 30, rsPct: 20 },
  ],
};

describe("FLOW v2 face data", () => {
  const m = buildCoil(setups);
  it("stacked bar counts sum to the list and match the model", () => {
    const s = stackCounts(m);
    expect(s.loose + s.near + s.tight + s.ultra + s.none).toBe(s.total);
    expect(s).toMatchObject({ total: 7, ultra: 1, tight: 2, near: 1, loose: 3, edges: 2, prime: 1, coiling: 4, tightAll: 3 });
  });
  it("ranks only groups with 5+ names and folds the rest into one unranked row that keeps every name", () => {
    const up: Up20 = [["2026-11-06", 40, 5], ["2026-11-08", 80, 5]];
    const g = groupRows(m, new Map([["Pharma", up]]));
    expect(g.ranked.map((r) => r.name)).toEqual(["Pharma"]);
    expect(g.ranked[0]!.up).toEqual([40, 80]);
    expect(g.small?.small).toBe(true);
    expect(g.small?.n).toBe(2);
    expect(g.smallNames).toEqual(["Autos"]);
    expect(g.ranked[0]!.arr.length + g.small!.arr.length).toBe(7);
  });
  it("ranked rows are ordered by share coiling", () => {
    const more = buildCoil({ flowCohort: [
      ...Array.from({ length: 5 }, (_, i) => ({ s: `L${i}`, ind: "Loose", rmvTrue: 40, rsPct: 50 })),
      ...Array.from({ length: 5 }, (_, i) => ({ s: `T${i}`, ind: "Tight", rmvTrue: 12, rsPct: 50 })),
    ] });
    expect(groupRows(more, new Map()).ranked.map((r) => r.name)).toEqual(["Tight", "Loose"]);
  });
  it("tighter sits further right and values beyond the axis pin to the edge", () => {
    expect(tx(0, 100)).toBe(100);
    expect(tx(AXIS_MAX, 100)).toBe(0);
    expect(tx(99, 100)).toBe(0);
    expect(tx(30, 100)).toBe(50);
  });
  it("rust (edge) only for tight and strong; strong fill for 75+", () => {
    const k = Object.fromEntries(m.rows.map((r) => [r.s, dotKind(r)]));
    expect(k).toMatchObject({ AAA: "edge", BBB: "weak", CCC: "strong", FFF: "edge", GGG: "weak" });
  });
  it("swarm never stacks two dots that overlap in one lane and is deterministic", () => {
    const a = swarm([10, 10, 10, 50], 2.4, 5);
    expect(new Set(a.slice(0, 3)).size).toBe(3);
    expect(swarm([10, 10, 10, 50], 2.4, 5)).toEqual(a);
  });
  it("heat cells: green above half, rust below, faint when missing", () => {
    expect(heatFill(80)).toMatch(/^rgba\(47,125,79/);
    expect(heatFill(20)).toMatch(/^rgba\(179,65,43/);
    expect(heatFill(null)).toBe("rgba(18,17,16,0.05)");
  });
  it("explainer is one line with three terms", () => {
    expect(FLOW_V2_EXPLAIN.split(" · ")).toHaveLength(3);
    expect(FLOW_V2_EXPLAIN).not.toMatch(/\n/);
  });
  it("8 Nov volume is marked from the shared special-session list; other days are not", () => {
    expect(specialFlag("2026-11-08")).toContain("short special session");
    expect(specialFlag("2026-11-06")).toBe("");
  });
});
